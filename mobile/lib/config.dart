import 'dart:io' show Platform;

/// Build-time settings, passed with `--dart-define-from-file=env/dev.json`
/// (copy env/dev.example.json). Nothing environment-specific lives in source.
class AppConfig {
  /// The emulator reaches the laptop's localhost as 10.0.2.2.
  static const apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000/api/v1',
  );

  /// The web portal, for the few pages that stay web-only.
  static const portalUrl = String.fromEnvironment(
    'PORTAL_URL',
    defaultValue: 'https://erp.premnathrailtools.cloud',
  );

  /// Same Azure app registration the portal and the Teams app use.
  static const azureClientId = String.fromEnvironment('AZURE_CLIENT_ID');

  /// `api://<host>/<client id>/access_as_user` — the backend's /auth/teams-token
  /// accepts only a delegated token for this exact audience and the access_as_user
  /// scope, from a client app on its allow-list (Teams clients, AZURE_CLIENT_ID and
  /// AZURE_SSO_CLIENT_IDS on the server). This app uses the portal's registration, so
  /// it is already covered; a separate registration must be added to AZURE_SSO_CLIENT_IDS.
  static const apiScope = String.fromEnvironment('API_SCOPE');

  /// `msauth://<package name>/<url-encoded signature hash>`, registered in Azure
  /// under Authentication → Android.
  static const androidRedirectUri = String.fromEnvironment('ANDROID_REDIRECT_URI');

  /// Azure tenant for the Windows app's browser sign-in (AZURE_TENANT_ID in
  /// backend/.env). Default "organizations" = any work account; the backend
  /// still accepts only our own tenant.
  static const azureTenantId = String.fromEnvironment('AZURE_TENANT_ID', defaultValue: 'organizations');

  static List<String> get missingSettings => [
        if (azureClientId.isEmpty) 'AZURE_CLIENT_ID',
        if (apiScope.isEmpty) 'API_SCOPE',
        // Only the phone's Microsoft login (MSAL) needs this; Windows signs in
        // through the browser (lib/auth/windows_auth.dart).
        if (Platform.isAndroid && androidRedirectUri.isEmpty) 'ANDROID_REDIRECT_URI',
      ];
}
