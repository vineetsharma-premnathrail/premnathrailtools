# Configuration reference (environment variables)

> **GENERATED FILE. Do not edit by hand.** Source: `app/core/config.py` `Settings`. Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Names, types and public defaults only. **Values are never written here.** Anything marked secret must come from the server environment (Dokploy), never from a file in git.

| Variable | Type | Default | Secret |
|---|---|---|---|
| `app_name` | str | Premnathrail Portal | no |
| `environment` | str | development | no |
| `database_url` | str | (secret, not shown) | yes |
| `FRONTEND_URL` | str | http://localhost:3000 | no |
| `ALLOWED_ORIGINS` | str | http://localhost:3000,http://localhost:5173,http://127.0.0.… | no |
| `ALLOWED_HOSTS` | str | localhost,127.0.0.1,testserver | no |
| `TRUSTED_PROXIES` | str |  | no |
| `TRUSTED_LOCAL_DEV` | bool | False | no |
| `DEFAULT_DATA_SCOPE` | str | assigned | no |
| `AZURE_CLIENT_ID` | str |  | no |
| `AZURE_CLIENT_SECRET` | str | (secret, not shown) | yes |
| `AZURE_TENANT_ID` | str |  | no |
| `AZURE_REDIRECT_URI` | str | http://localhost:8000/auth/callback | no |
| `AZURE_API_AUDIENCES` | str |  | no |
| `AZURE_SSO_CLIENT_IDS` | str |  | no |
| `DOMAIN_EMAIL` | str |  | no |
| `PORTAL_ADMIN_EMAIL` | str |  | no |
| `SECURE_COOKIES` | bool | False | no |
| `SECRET_KEY` | str | (secret, not shown) | yes |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | int | 15 | no |
| `REFRESH_TOKEN_EXPIRE_DAYS` | int | 30 | no |
| `SHAREPOINT_SITE_ID` | str |  | no |
| `SHAREPOINT_FOLDER` | str | ERP-media | no |
| `SENDER_EMAIL` | str |  | no |
| `TEAM_EMAIL` | str |  | no |
| `PURCHASE_EMAIL` | str |  | no |
| `RND_EMAIL` | str |  | no |
| `APP_BASE_URL` | str | http://localhost:8000 | no |
| `GSTINAPI_KEY` | str | (secret, not shown) | yes |
| `GSTINAPI_BASE_URL` | str | https://www.gstinapi.in | no |
| `AI_SERVICE_URL` | str |  | no |
| `AI_SERVICE_TOKEN` | str | (secret, not shown) | yes |
