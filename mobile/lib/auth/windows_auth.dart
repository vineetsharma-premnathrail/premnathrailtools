import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:crypto/crypto.dart';
import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:url_launcher/url_launcher.dart';

import '../config.dart';

/// Microsoft sign-in for the Windows app.
///
/// The phone uses MSAL (msal_auth), which has no Windows version. Windows uses
/// the standard sign-in for desktop apps instead: the person signs in once in
/// their own browser (authorization code + PKCE, redirect to a one-time
/// localhost port that only this app listens on); the app keeps the Microsoft
/// refresh token in Windows' protected storage and renews the access token
/// silently from then on, so later starts need no sign-in.
///
/// Azure setup (once): the portal's app registration › Authentication ›
/// "Mobile and desktop applications" › redirect URI `http://localhost`.
class WindowsAuth {
  WindowsAuth._();
  static final WindowsAuth instance = WindowsAuth._();

  static const _storage = FlutterSecureStorage();
  static const _refreshKey = 'ms_refresh_token';

  /// How long the browser sign-in may take before the app gives up.
  static const _signInTimeout = Duration(minutes: 5);

  static String get _authority =>
      'https://login.microsoftonline.com/${AppConfig.azureTenantId}/oauth2/v2.0';

  static String get _scopes => '${AppConfig.apiScope} offline_access openid profile';

  final Dio _http = Dio(BaseOptions(
    connectTimeout: const Duration(seconds: 20),
    receiveTimeout: const Duration(seconds: 30),
  ));

  HttpServer? _server;

  /// Silent sign-in from the saved refresh token. Throws [WindowsLoginEnded]
  /// when there is none or Microsoft refuses it (sign in again); network
  /// errors come through as [DioException] (keep the login, retry later).
  Future<String> acquireTokenSilent() async {
    final refresh = await _storage.read(key: _refreshKey);
    if (refresh == null || refresh.isEmpty) throw const WindowsLoginEnded('No saved Microsoft sign-in.');
    try {
      return await _token({'grant_type': 'refresh_token', 'refresh_token': refresh});
    } on DioException catch (e) {
      // 400 invalid_grant = refresh token expired, revoked or password changed.
      if (e.response?.statusCode == 400 || e.response?.statusCode == 401) {
        await _storage.delete(key: _refreshKey);
        throw WindowsLoginEnded(_describe(e));
      }
      rethrow;
    }
  }

  /// Sign in through the browser. Returns the access token for the portal API.
  Future<String> acquireTokenInteractive() async {
    await _server?.close(force: true);
    final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    _server = server;
    try {
      final redirectUri = 'http://localhost:${server.port}';
      final verifier = _randomString(64);
      final challenge = base64Url.encode(sha256.convert(ascii.encode(verifier)).bytes).replaceAll('=', '');
      final state = _randomString(32);

      final url = Uri.parse('$_authority/authorize').replace(queryParameters: {
        'client_id': AppConfig.azureClientId,
        'response_type': 'code',
        'redirect_uri': redirectUri,
        'response_mode': 'query',
        'scope': _scopes,
        'state': state,
        'code_challenge': challenge,
        'code_challenge_method': 'S256',
        'prompt': 'select_account',
      });
      if (!await launchUrl(url, mode: LaunchMode.externalApplication)) {
        throw const WindowsSignInError(
            'Windows could not open your web browser for the Microsoft sign-in. '
            'Set a default browser in Windows Settings › Apps › Default apps, then try again.');
      }

      final code = await _waitForCode(server, state).timeout(_signInTimeout, onTimeout: () {
        throw const WindowsSignInError(
            'The Microsoft sign-in in the browser was not finished within 5 minutes. Press Login to try again.');
      });
      try {
        return await _token({
          'grant_type': 'authorization_code',
          'code': code,
          'redirect_uri': redirectUri,
          'code_verifier': verifier,
        });
      } on DioException catch (e) {
        if (e.response != null) throw WindowsSignInError(_describe(e));
        rethrow;
      }
    } finally {
      await server.close(force: true);
      if (identical(_server, server)) _server = null;
    }
  }

  Future<void> signOut() => _storage.delete(key: _refreshKey);

  /// Waits for the browser to come back to the localhost port; answers it
  /// with a small page telling the person to return to the app.
  Future<String> _waitForCode(HttpServer server, String state) async {
    await for (final req in server) {
      final q = req.uri.queryParameters;
      if (!q.containsKey('code') && !q.containsKey('error')) {
        // Browser extras such as /favicon.ico.
        req.response.statusCode = HttpStatus.notFound;
        await req.response.close();
        continue;
      }
      final ok = q['state'] == state && (q['code'] ?? '').isNotEmpty;
      req.response
        ..statusCode = HttpStatus.ok
        ..headers.contentType = ContentType.html
        ..write(_resultPage(ok
            ? 'You are signed in. You can close this tab and go back to Premnath ERP.'
            : 'Sign-in did not finish. Close this tab and press Login again in Premnath ERP.'));
      await req.response.close();
      if (q['state'] != state) {
        throw const WindowsSignInError('The sign-in reply did not match this app. Press Login to try again.');
      }
      if (q.containsKey('error')) {
        final desc = (q['error_description'] ?? q['error'] ?? '').split('\n').first;
        if (q['error'] == 'access_denied') throw const WindowsSignInCancelled();
        throw WindowsSignInError('Microsoft refused the sign-in: $desc');
      }
      return q['code']!;
    }
    throw const WindowsSignInCancelled();
  }

  Future<String> _token(Map<String, String> grant) async {
    final res = await _http.post<Map<String, dynamic>>(
      '$_authority/token',
      data: {'client_id': AppConfig.azureClientId, 'scope': _scopes, ...grant},
      options: Options(contentType: Headers.formUrlEncodedContentType),
    );
    final data = res.data ?? const {};
    final access = data['access_token'] as String?;
    if (access == null || access.isEmpty) {
      throw const WindowsSignInError('Microsoft did not return a sign-in token. Press Login to try again.');
    }
    final refresh = data['refresh_token'] as String?;
    if (refresh != null && refresh.isNotEmpty) await _storage.write(key: _refreshKey, value: refresh);
    return access;
  }

  /// Microsoft's own reason (AADSTS…) without the trace/correlation lines.
  static String _describe(DioException e) {
    final body = e.response?.data;
    if (body is Map && body['error_description'] is String) {
      final text = (body['error_description'] as String).split(RegExp(r'\r?\n')).first.trim();
      if (text.contains('AADSTS50011') || text.contains('AADSTS500113')) {
        return 'Microsoft sign-in is not set up for the Windows app yet: the admin must add the redirect '
            'address http://localhost under the portal app registration › Authentication › '
            '"Mobile and desktop applications" in Azure. ($text)';
      }
      if (text.contains('AADSTS7000218') || text.contains('AADSTS700025')) {
        return 'Microsoft sign-in for the Windows app is set up under the wrong platform: in Azure, the '
            'redirect address http://localhost must be under the portal app registration › Authentication › '
            '"Mobile and desktop applications", not under "Web". ($text)';
      }
      return 'Microsoft refused the sign-in: $text';
    }
    return 'Microsoft sign-in failed (HTTP ${e.response?.statusCode ?? '-'}). Press Login to try again.';
  }

  static String _randomString(int length) {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~';
    final rnd = Random.secure();
    return List.generate(length, (_) => chars[rnd.nextInt(chars.length)]).join();
  }

  static String _resultPage(String message) => '''<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Premnath ERP</title></head>
<body style="font-family:Segoe UI,Arial,sans-serif;display:flex;align-items:center;justify-content:center;height:90vh;color:#1f2937">
<div style="text-align:center"><h2 style="margin:0 0 8px">Premnath ERP</h2><p>${const HtmlEscape().convert(message)}</p></div>
</body></html>''';
}

/// The saved sign-in is over: the person must press Login again.
class WindowsLoginEnded implements Exception {
  const WindowsLoginEnded(this.message);
  final String message;
  @override
  String toString() => message;
}

/// The browser sign-in failed; [message] is shown to the person as is.
class WindowsSignInError implements Exception {
  const WindowsSignInError(this.message);
  final String message;
  @override
  String toString() => message;
}

/// The person cancelled the sign-in in the browser (not an error).
class WindowsSignInCancelled implements Exception {
  const WindowsSignInCancelled();
}
