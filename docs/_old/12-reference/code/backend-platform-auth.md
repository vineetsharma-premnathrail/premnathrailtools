# Code reference (backend): platform-auth

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Regenerate with `python docs/_tools/refresh.py` (weekly, Friday). Change the code, not this file.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/auth/jwt_handler.py`

- `create_refresh_token()`: Returns (raw_token, hash). The raw value goes in the cookie and is
- `hash_refresh_token(raw: str)`: 
- `create_access_token(data: dict, minutes: int \| None=None)`: Create a JWT access token (lifetime: `minutes`, else the config default —
- `verify_access_token(token: str)`: Verify and decode a JWT access token. Returns payload on success, None on failure.
- `create_document_share_token(doc_type: str, doc_id: int, expires_hours: int=168)`: Signs a link to one specific document that needs no portal login and no
- `verify_document_share_token(token: str, doc_type: str, doc_id: int)`: 
- `create_upload_token(claims: dict, expires_hours: int=24)`: Signs what a direct-to-SharePoint upload was opened for (folder, file
- `verify_upload_token(token: str)`: 

### `app/auth/microsoft.py`

- `get_msal_app()`: Get MSAL app instance for Azure AD authentication.
- `get_auth_url(state: str, redirect_uri: str, pick_account: bool=False)`: Get Microsoft login authorization URL.
- `async exchange_code_for_token(code: str, redirect_uri: str)`: Exchange authorization code for access token.
- `async get_microsoft_user_profile(access_token: str)`: Fetch user profile from Microsoft Graph API.
- `async get_microsoft_manager_profile(access_token: str)`: Fetch the signed-in user's manager from Microsoft Graph, or None if
- `async get_app_graph_token()`: Get an app-only Graph token via client credentials (no signed-in user needed).
- `async list_azure_org_users()`: Fetch every enabled user in the Azure AD tenant using an app-only Graph token.
- `async get_azure_admin_ids()`: Return the Azure object IDs of tenant Global Administrators.

