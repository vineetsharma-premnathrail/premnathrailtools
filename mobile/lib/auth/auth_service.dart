import 'dart:convert';
import 'dart:io' show Platform;

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:msal_auth/msal_auth.dart';

import '../api/api_client.dart';
import '../config.dart';
import 'app_lock.dart';
import 'windows_auth.dart';

/// Microsoft sign-in (MSAL on the phone, browser sign-in on Windows - see
/// windows_auth.dart) → portal session.
///
/// MSAL gives a token for the portal's Azure app; the backend's
/// /auth/teams-token checks it (signature, our tenant, company domain, user
/// active / not exited in HR) and returns the portal session token, exactly
/// like Teams single sign-on. The phone keeps the Microsoft account, so later
/// app starts sign in silently.
class AuthService extends ChangeNotifier {
  AuthService._();
  static final AuthService instance = AuthService._();

  static const _storage = FlutterSecureStorage();
  static const _sessionKey = 'session_token';
  // Last /auth/me (name, role, apps, permissions) so a start without network
  // keeps the person logged in instead of sending them back to Login.
  static const _userKey = 'me_cache';

  SingleAccountPca? _pca;
  String? _sessionToken;
  Map<String, dynamic>? _user;
  Future<bool>? _renewing;

  String? get sessionToken => _sessionToken;
  Map<String, dynamic>? get user => _user;
  bool get isSignedIn => _user != null;

  Future<SingleAccountPca> _client() async {
    return _pca ??= await SingleAccountPca.create(
      clientId: AppConfig.azureClientId,
      androidConfig: AndroidConfig(
        configFilePath: 'assets/msal_config.json',
        redirectUri: AppConfig.androidRedirectUri,
      ),
    );
  }

  /// Windows has no MSAL; it signs in through the browser (windows_auth.dart).
  static bool get _windows => Platform.isWindows;

  /// Microsoft token without asking the person (saved account).
  Future<String> _silentToken() async {
    if (_windows) return WindowsAuth.instance.acquireTokenSilent();
    final result = await (await _client()).acquireTokenSilent(scopes: [AppConfig.apiScope]);
    return result.accessToken;
  }

  /// App start: reuse the account already signed in on this phone, no prompt.
  /// No network / server unreachable keeps the person logged in (last saved
  /// profile; screens show "Could not reach the server" with Retry). Only a
  /// real end of the login (Microsoft asks to log in again, or the server
  /// rejects it) logs out.
  Future<void> restore() async {
    if (AppConfig.missingSettings.isNotEmpty) return;
    _sessionToken = await _storage.read(key: _sessionKey);
    try {
      await _startSession(await _silentToken());
    } catch (e) {
      if (_loginEnded(e) || !await _useSavedUser()) await _clearLocal();
    }
  }

  /// True when the error means the login itself is over (not just no network).
  static bool _loginEnded(Object e) {
    if (e is MsalUiRequiredException || e is MsalNoCurrentAccountException) return true;
    if (e is WindowsLoginEnded) return true;
    if (e is DioException) {
      final code = e.response?.statusCode;
      return code == 400 || code == 401 || code == 403;
    }
    return false;
  }

  /// Offline start: keep the saved session + profile. False when nothing saved.
  Future<bool> _useSavedUser() async {
    if (_sessionToken == null) return false;
    final raw = await _storage.read(key: _userKey);
    if (raw == null) return false;
    try {
      _user = Map<String, dynamic>.from(jsonDecode(raw) as Map);
    } catch (_) {
      return false;
    }
    notifyListeners();
    return true;
  }

  /// Login button. Reuses the Microsoft account already on this phone when it
  /// still works; otherwise forgets it first - MSAL single-account mode refuses
  /// an interactive login while a different (or stale) account is cached
  /// ("signed in account does not match the provided account").
  Future<void> signIn() async {
    if (_windows) return _signInWindows();
    final pca = await _client();
    try {
      final result = await pca.acquireTokenSilent(scopes: [AppConfig.apiScope]);
      await _startSession(result.accessToken);
      return;
    } on MsalException catch (_) {
      // No usable cached account - fall through to the interactive login.
    }
    try {
      await pca.signOut();
    } on MsalException catch (_) {}
    final result = await pca.acquireToken(
      scopes: [AppConfig.apiScope],
      prompt: Prompt.selectAccount,
    );
    await _startSession(result.accessToken);
  }

  /// Windows Login button: saved sign-in first, else the browser sign-in.
  /// Errors reach the login screen as plain text (ApiClient.describe shows a
  /// String as is); closing the browser page is not an error.
  Future<void> _signInWindows() async {
    final auth = WindowsAuth.instance;
    String token;
    try {
      token = await auth.acquireTokenSilent();
    } on WindowsLoginEnded {
      try {
        token = await auth.acquireTokenInteractive();
      } on WindowsSignInCancelled {
        return;
      } on WindowsSignInError catch (e) {
        throw e.message;
      }
    }
    await _startSession(token);
  }

  /// Called by the API client on a 401. Concurrent callers share one renewal.
  Future<bool> renew() {
    return _renewing ??= () async {
      try {
        await _startSession(await _silentToken());
        return true;
      } catch (e) {
        // No network: keep the login; the failed call shows "could not reach
        // the server". Only a real end of the login logs out.
        if (_loginEnded(e)) await _clearLocal();
        return false;
      } finally {
        _renewing = null;
      }
    }();
  }

  Future<void> signOut() async {
    try {
      await ApiClient.dio.post('/auth/logout');
    } catch (_) {
      // Server session expires on its own; local sign-out must still happen.
    }
    if (_windows) {
      await WindowsAuth.instance.signOut();
    } else {
      try {
        await (await _client()).signOut();
      } on MsalException catch (_) {}
    }
    // Logout forgets the fingerprint-unlock password too (next user may differ).
    await AppLock.instance.reset();
    await _clearLocal();
  }

  Future<void> _startSession(String microsoftToken) async {
    final res = await ApiClient.dio.post('/auth/teams-token', data: {
      'token': microsoftToken,
      // Continue (rotate) the previous session instead of opening a new one.
      'previous_token': _sessionToken ?? '',
    });
    _sessionToken = res.data['access_token'] as String;
    await _storage.write(key: _sessionKey, value: _sessionToken);
    final me = await ApiClient.dio.get('/auth/me');
    _user = Map<String, dynamic>.from(me.data as Map);
    await _storage.write(key: _userKey, value: jsonEncode(_user));
    // A new login starts locked when the portal's app password is on.
    await AppLock.instance.refresh();
    notifyListeners();
  }

  Future<void> _clearLocal() async {
    _sessionToken = null;
    _user = null;
    await _storage.delete(key: _sessionKey);
    await _storage.delete(key: _userKey);
    notifyListeners();
  }
}
