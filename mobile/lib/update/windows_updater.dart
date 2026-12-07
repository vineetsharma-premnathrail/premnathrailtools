import 'dart:async';
import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:package_info_plus/package_info_plus.dart';

import '../api/api_client.dart';
import '../auth/app_lock.dart';
import '../auth/auth_service.dart';
import '../theme.dart';
import '../ui/widgets.dart';

enum WinUpdateState { idle, checking, upToDate, downloading, ready, installing, error }

/// Self-update of the Windows app, from the portal's Windows app page
/// (GET /desktop-app: version + size, GET /desktop-app/download-link: a
/// short-lived SharePoint link to the exact file the admin published).
///
/// 2 min after start, then every 3 h, while someone is signed in and the app
/// is unlocked. A newer version is downloaded quietly and checked: the link
/// must be https on *.sharepoint.com, the size must match what the server
/// recorded, the file must start with "MZ"; its SHA-256 is taken after the
/// download and checked again right before it runs. Then "Update ready":
/// the tray or the profile card restarts into it ("/S --force-run"), and
/// Quit installs it silently ("/S").
class WindowsUpdater extends ChangeNotifier {
  WindowsUpdater._();
  static final WindowsUpdater instance = WindowsUpdater._();

  static const _firstCheck = Duration(minutes: 2);
  static const _every = Duration(hours: 3);

  WinUpdateState state = WinUpdateState.idle;
  String currentVersion = '';
  String? latestVersion;
  String? error;
  double? progress;

  File? _file;
  String? _sha256;
  Timer? _timer;
  bool _attached = false;
  bool _busy = false;

  bool get updateReady => state == WinUpdateState.ready && _file != null;

  /// Called once from WindowsShell.init.
  Future<void> attach() async {
    if (_attached) return;
    _attached = true;
    try {
      currentVersion = (await PackageInfo.fromPlatform()).version;
    } catch (_) {}
    AuthService.instance.addListener(_sync);
    AppLock.instance.addListener(_sync);
    _sync();
  }

  void _sync() {
    final ready = AuthService.instance.isSignedIn && !AppLock.instance.mustShow;
    if (ready && _timer == null) {
      _timer = Timer(_firstCheck, () {
        _timer = Timer.periodic(_every, (_) => check());
        check();
      });
    } else if (!AuthService.instance.isSignedIn) {
      _timer?.cancel();
      _timer = null;
    }
  }

  /// Check now; downloads a newer version. Safe to call any time.
  Future<void> check({bool manual = false}) async {
    if (_busy || updateReady) return;
    if (!AuthService.instance.isSignedIn || AppLock.instance.mustShow) return;
    _busy = true;
    _set(WinUpdateState.checking);
    try {
      final info = (await ApiClient.dio.get('/desktop-app')).data;
      final version = info is Map ? '${info['version'] ?? ''}' : '';
      final size = info is Map ? info['file_size'] : null;
      if (info is! Map || info['available'] != true || version.isEmpty || !isNewer(version, currentVersion)) {
        latestVersion = version.isEmpty ? null : version;
        _set(WinUpdateState.upToDate);
        return;
      }
      latestVersion = version;
      final link = (await ApiClient.dio.get('/desktop-app/download-link')).data;
      final url = Uri.tryParse(link is Map ? '${link['url'] ?? ''}' : '');
      if (url == null || url.scheme != 'https' || !url.host.toLowerCase().endsWith('.sharepoint.com')) {
        throw 'The update link is not a SharePoint address, so it was not downloaded. Tell your admin.';
      }
      await _download(url, version, size is int ? size : null);
      _set(WinUpdateState.ready);
    } catch (e) {
      error = e is String ? e : ApiClient.describe(e);
      _set(WinUpdateState.error);
      if (!manual) debugPrint('Windows update: $error');
    } finally {
      _busy = false;
    }
  }

  Future<void> _download(Uri url, String version, int? expectedSize) async {
    final dir = Directory('${Directory.systemTemp.path}${Platform.pathSeparator}PremnathERP-update');
    await dir.create(recursive: true);
    final target = File('${dir.path}${Platform.pathSeparator}PremnathERP-Setup-$version.exe');
    _set(WinUpdateState.downloading);
    progress = 0;
    // The SharePoint link carries its own short-lived access; no session
    // token is sent to it (plain Dio, not ApiClient).
    await Dio().downloadUri(url, target.path, onReceiveProgress: (got, total) {
      progress = total > 0 ? got / total : null;
      notifyListeners();
    });
    final length = await target.length();
    if (expectedSize != null && expectedSize > 0 && length != expectedSize) {
      await target.delete();
      throw 'The update download was incomplete or changed (size differs), so it was not installed. It will be tried again later.';
    }
    final head = await target.openRead(0, 2).first;
    if (head.length < 2 || head[0] != 0x4D || head[1] != 0x5A) {
      await target.delete();
      throw 'The update download is not a Windows program, so it was not installed. Tell your admin.';
    }
    _sha256 = await _hash(target);
    _file = target;
  }

  static Future<String> _hash(File f) async => (await sha256.bind(f.openRead()).first).toString();

  /// Runs the verified installer. [relaunch]: open the app again afterwards.
  /// Returns false (with [error] set) when the file failed the last check.
  Future<bool> install({required bool relaunch}) async {
    final f = _file;
    if (f == null || _sha256 == null) return false;
    try {
      if (!await f.exists() || await _hash(f) != _sha256) {
        _file = null;
        error = 'The downloaded update changed on disk, so it was not installed. It will be downloaded again.';
        _set(WinUpdateState.error);
        return false;
      }
      _set(WinUpdateState.installing);
      await Process.start(f.path, ['/S', if (relaunch) '--force-run'], mode: ProcessStartMode.detached);
      return true;
    } catch (e) {
      error = 'The update could not be started: $e';
      _set(WinUpdateState.error);
      return false;
    }
  }

  void _set(WinUpdateState s) {
    state = s;
    if (s != WinUpdateState.error) error = null;
    notifyListeners();
  }

  /// "2.1.0" newer than "2.0.9"? Numbers compared part by part.
  static bool isNewer(String candidate, String current) {
    List<int> parts(String v) =>
        v.split(RegExp(r'[.\-+]')).map((p) => int.tryParse(p) ?? 0).toList();
    final a = parts(candidate), b = parts(current);
    for (var i = 0; i < 3; i++) {
      final x = i < a.length ? a[i] : 0, y = i < b.length ? b[i] : 0;
      if (x != y) return x > y;
    }
    return false;
  }
}

/// "App update" row of the profile card in the Windows app.
class WindowsUpdateRow extends StatelessWidget {
  const WindowsUpdateRow({super.key, required this.onRestart});

  /// Installs the ready update and closes the app (WindowsShell).
  final Future<void> Function() onRestart;

  @override
  Widget build(BuildContext context) {
    final up = WindowsUpdater.instance;
    return ListenableBuilder(
      listenable: up,
      builder: (context, _) {
        final current = up.currentVersion.isEmpty ? '' : 'Version ${up.currentVersion}';
        final String value;
        switch (up.state) {
          case WinUpdateState.checking:
            value = 'Checking for updates…';
          case WinUpdateState.downloading:
            value = 'Downloading ${up.latestVersion ?? ''}'
                '${up.progress == null ? '' : ' (${(up.progress! * 100).round()}%)'}';
          case WinUpdateState.ready:
            value = 'Version ${up.latestVersion} ready - restart to update';
          case WinUpdateState.installing:
            value = 'Installing the update…';
          case WinUpdateState.upToDate:
            value = '$current - up to date';
          case WinUpdateState.error:
            value = up.error ?? 'The update check failed.';
          case WinUpdateState.idle:
            value = current.isEmpty ? 'Check for updates' : '$current - check for updates';
        }
        return InkWell(
          onTap: () async {
            if (up.updateReady) {
              await onRestart();
            } else {
              await up.check(manual: true);
            }
          },
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
            child: Row(
              children: [
                Badge(
                  isLabelVisible: up.updateReady,
                  smallSize: 8,
                  backgroundColor: Brand.primary,
                  child: const Icon(Icons.system_update_rounded, size: 18, color: Color(0xFF334155)),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Caps('App update'),
                      const SizedBox(height: 2),
                      Text(
                        value,
                        maxLines: 3,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontWeight: FontWeight.w600,
                          color: up.state == WinUpdateState.error
                              ? Brand.danger
                              : up.updateReady
                                  ? Brand.primaryActive
                                  : Brand.heading,
                        ),
                      ),
                    ],
                  ),
                ),
                Icon(up.updateReady ? Icons.restart_alt_rounded : Icons.refresh_rounded, color: Brand.muted),
              ],
            ),
          ),
        );
      },
    );
  }
}
