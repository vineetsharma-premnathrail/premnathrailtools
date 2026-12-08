// The 0.5.x-style window_manager / tray_manager API (legacy.dart) is used on
// purpose: it is complete and stable; versions are pinned in pubspec.yaml.
// ignore_for_file: deprecated_member_use

import 'dart:async';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:local_notifier/local_notifier.dart';
import 'package:tray_manager/legacy.dart';
import 'package:window_manager/legacy.dart';
import 'package:windows_single_instance/windows_single_instance.dart';

import '../api/api.dart' show ApiPage;
import '../api/api_client.dart';
import '../auth/app_lock.dart';
import '../auth/auth_service.dart';
import '../update/windows_updater.dart';

/// Everything that makes the Windows build behave like a Windows app (the
/// phone build never calls this):
///
/// * one copy only - starting it again brings the open window forward;
/// * window X (or Alt+F4) hides to the tray, the bell keeps being watched;
///   tray click opens, tray menu: Open, Start with Windows, Quit;
/// * Start with Windows (on by default once; the person's untick is kept),
///   starting hidden in the tray (`--hidden`);
/// * new bells while the window is hidden or in the background show as
///   Windows notifications; while the portal's app lock is on only the count
///   is readable, so the popup says "unlock to see them";
/// * the unread count shows in the window title and the tray tooltip.
class WindowsShell with WindowListener, TrayListener {
  WindowsShell._();
  static final WindowsShell instance = WindowsShell._();

  static const _appName = 'Premnath ERP';
  static const _storage = FlutterSecureStorage();
  static const _startupSetKey = 'win_startup_set';
  static const _trayTipKey = 'win_tray_tip_shown';
  static const _pollEvery = Duration(seconds: 30);

  bool _quitting = false;
  bool _startWithWindows = false;
  Timer? _poll;
  int? _lastCount;
  final Set<String> _shownIds = {};

  /// Called from main() before runApp. When another copy is already open,
  /// that copy is brought forward and this process ends here.
  Future<void> init(List<String> args) async {
    await WindowsSingleInstance.ensureSingleInstance(
      args,
      'premnath_erp_single_instance',
      onSecondWindow: (_) => show(),
    );
    await windowManager.ensureInitialized();
    final hidden = args.contains('--hidden');
    const options = WindowOptions(
      title: _appName,
      size: Size(1366, 820),
      minimumSize: Size(1000, 640),
      center: true,
    );
    unawaited(windowManager.waitUntilReadyToShow(options, () async {
      if (hidden) {
        await windowManager.hide();
      } else {
        await windowManager.show();
        await windowManager.focus();
      }
    }));
    await windowManager.setPreventClose(true);
    windowManager.addListener(this);

    await localNotifier.setup(appName: _appName, shortcutPolicy: ShortcutPolicy.requireCreate);
    await _setupStartup();
    await _setupTray();

    await WindowsUpdater.instance.attach();
    WindowsUpdater.instance.addListener(_onUpdater);

    AuthService.instance.addListener(_syncPolling);
    AppLock.instance.addListener(_syncPolling);
    _syncPolling();
  }

  // ── Window ────────────────────────────────────────────────────────────────

  Future<void> show() async {
    if (await windowManager.isMinimized()) await windowManager.restore();
    await windowManager.show();
    await windowManager.focus();
  }

  /// Quit; a ready update installs silently on the way out.
  Future<void> quit() async {
    _quitting = true;
    _poll?.cancel();
    if (WindowsUpdater.instance.updateReady) await WindowsUpdater.instance.install(relaunch: false);
    await trayManager.destroy();
    await windowManager.setPreventClose(false);
    await windowManager.destroy();
  }

  @override
  void onWindowClose() async {
    if (_quitting) return;
    await windowManager.hide();
    // Once: say where the app went, so nobody thinks it closed.
    if (await _storage.read(key: _trayTipKey) == null) {
      await _storage.write(key: _trayTipKey, value: '1');
      await _notify(
        'Premnath ERP is still running',
        'It keeps watching your alerts in the tray (bottom-right, near the clock). '
            'Right-click the tray icon and choose Quit to close it completely.',
      );
    }
  }

  /// "Restart to update": install the ready update and open the app again.
  Future<void> restartToUpdate() async {
    if (!await WindowsUpdater.instance.install(relaunch: true)) {
      await _notify('The update was not installed', WindowsUpdater.instance.error ?? 'Try again later.');
      return;
    }
    _quitting = true;
    _poll?.cancel();
    await trayManager.destroy();
    await windowManager.setPreventClose(false);
    await windowManager.destroy();
  }

  bool _readyAnnounced = false;

  void _onUpdater() {
    final ready = WindowsUpdater.instance.updateReady;
    if (ready && !_readyAnnounced) {
      _readyAnnounced = true;
      unawaited(_setTrayMenu());
      final n = LocalNotification(
        title: 'Premnath ERP update ready',
        body: 'Version ${WindowsUpdater.instance.latestVersion} is downloaded. Click to restart and update now - '
            'or it installs by itself the next time you quit the app.',
      );
      n.onClick = restartToUpdate;
      unawaited(n.show());
    } else if (!ready && _readyAnnounced) {
      _readyAnnounced = false;
      unawaited(_setTrayMenu());
    }
  }

  // ── Tray ──────────────────────────────────────────────────────────────────

  Future<void> _setupTray() async {
    await trayManager.setIcon(_trayIconPath());
    await trayManager.setToolTip(_appName);
    await _setTrayMenu();
    trayManager.addListener(this);
  }

  /// The .ico that ships next to the exe (flutter_assets), as tray_manager
  /// needs a real file path on Windows.
  static String _trayIconPath() {
    final exeDir = File(Platform.resolvedExecutable).parent.path;
    return '$exeDir\\data\\flutter_assets\\assets\\tray_icon.ico';
  }

  Future<void> _setTrayMenu() => trayManager.setContextMenu(Menu(items: [
        MenuItem(key: 'open', label: 'Open Premnath ERP'),
        if (WindowsUpdater.instance.updateReady)
          MenuItem(key: 'update', label: 'Restart to update (${WindowsUpdater.instance.latestVersion})'),
        MenuItem(key: 'check', label: 'Check for updates'),
        MenuItem.separator(),
        MenuItem.checkbox(key: 'startup', label: 'Start with Windows', checked: _startWithWindows),
        MenuItem.separator(),
        MenuItem(key: 'quit', label: 'Quit'),
      ]));

  @override
  void onTrayIconMouseDown() => show();

  @override
  void onTrayIconRightMouseDown() => trayManager.popUpContextMenu();

  @override
  void onTrayMenuItemClick(MenuItem menuItem) async {
    switch (menuItem.key) {
      case 'open':
        await show();
      case 'update':
        await restartToUpdate();
      case 'check':
        await WindowsUpdater.instance.check(manual: true);
        final up = WindowsUpdater.instance;
        if (up.state == WinUpdateState.upToDate) {
          await _notify('Premnath ERP is up to date', 'You have version ${up.currentVersion}.');
        } else if (up.state == WinUpdateState.error) {
          await _notify('Update check failed', up.error ?? 'Try again later.');
        }
      case 'startup':
        await _setStartWithWindows(!_startWithWindows);
      case 'quit':
        await quit();
    }
  }

  // ── Start with Windows ────────────────────────────────────────────────────

  // HKCU\...\Run entry (per person, no admin needed), set with reg.exe.
  static const _runKey = r'HKCU\Software\Microsoft\Windows\CurrentVersion\Run';

  Future<bool> _startupEnabled() async {
    final r = await Process.run('reg', ['query', _runKey, '/v', _appName]);
    return r.exitCode == 0;
  }

  Future<void> _writeStartup(bool on) async {
    final r = on
        ? await Process.run('reg', ['add', _runKey, '/v', _appName, '/t', 'REG_SZ', '/d', '"${Platform.resolvedExecutable}" --hidden', '/f'])
        : await Process.run('reg', ['delete', _runKey, '/v', _appName, '/f']);
    if (r.exitCode != 0) throw '${r.stderr}'.trim();
  }

  Future<void> _setupStartup() async {
    try {
      // On by default, set once on the first run of an installed (release)
      // build; later the person's own choice stays.
      if (await _storage.read(key: _startupSetKey) == null && kReleaseMode) {
        await _storage.write(key: _startupSetKey, value: '1');
        await _writeStartup(true);
      }
      _startWithWindows = await _startupEnabled();
    } catch (e) {
      debugPrint('Start with Windows: $e');
    }
  }

  Future<void> _setStartWithWindows(bool on) async {
    try {
      await _writeStartup(on);
      _startWithWindows = await _startupEnabled();
    } catch (e) {
      await _notify('Start with Windows could not be changed', 'Windows did not allow the change. Try again; if it keeps failing, turn it on in Windows Settings › Apps › Startup.');
    }
    await _setTrayMenu();
  }

  // ── Alerts → Windows notifications ────────────────────────────────────────

  void _syncPolling() {
    if (AuthService.instance.isSignedIn) {
      _poll ??= Timer.periodic(_pollEvery, (_) => _checkAlerts());
      unawaited(_checkAlerts());
    } else {
      _poll?.cancel();
      _poll = null;
      _lastCount = null;
      _shownIds.clear();
      unawaited(_showCount(0));
    }
  }

  Future<void> _checkAlerts() async {
    if (!AuthService.instance.isSignedIn) return;
    int count;
    try {
      final res = await ApiClient.dio.get('/notifications/unread-count');
      final c = res.data is Map ? res.data['count'] : null;
      if (c is! int) return;
      count = c;
    } catch (_) {
      return; // Offline or server busy: try again at the next round.
    }
    final previous = _lastCount;
    _lastCount = count;
    await _showCount(count);
    // First round after start/login only sets the baseline: old bells are
    // not popped again.
    if (previous == null) {
      await _rememberCurrent();
      return;
    }
    if (count <= previous) return;
    if (await windowManager.isVisible() && await windowManager.isFocused()) {
      await _rememberCurrent();
      return; // The person is looking at the app; the bell badge is enough.
    }
    final added = count - previous;
    if (AppLock.instance.mustShow) {
      await _notify(
        added == 1 ? '1 new notification' : '$added new notifications',
        'Premnath ERP is locked - unlock it to see them.',
      );
      return;
    }
    try {
      final res = await ApiClient.dio.get('/notifications');
      // The list may come as a plain list or a page object (same as Alerts).
      final rows = ApiPage.from(res.data).rows
          .where((n) => n['is_read'] != true && !_shownIds.contains('${n['id']}'))
          .take(added)
          .toList();
      if (rows.length > 3) {
        await _notify('${rows.length} new notifications', '${rows.first['title'] ?? ''} and ${rows.length - 1} more.');
      } else {
        for (final n in rows.reversed) {
          await _notify('${n['title'] ?? 'New notification'}', '${n['message'] ?? ''}');
        }
      }
      _shownIds.addAll(rows.map((n) => '${n['id']}'));
    } catch (_) {
      await _notify(added == 1 ? '1 new notification' : '$added new notifications', 'Open Premnath ERP to see them.');
    }
  }

  Future<void> _rememberCurrent() async {
    try {
      final res = await ApiClient.dio.get('/notifications');
      _shownIds.addAll(ApiPage.from(res.data).rows.map((n) => '${n['id']}'));
    } catch (_) {}
  }

  Future<void> _showCount(int count) async {
    // The title stays plain (owner, 2026-12-07); the count shows on the bell
    // and in the tray icon's tooltip only.
    try {
      await windowManager.setTitle(_appName);
      await trayManager.setToolTip(count > 0 ? '$_appName - $count unread alert${count == 1 ? '' : 's'}' : _appName);
    } catch (_) {}
  }

  Future<void> _notify(String title, String body) async {
    final n = LocalNotification(title: title, body: body.isEmpty ? null : body);
    n.onClick = show;
    await n.show();
  }
}
