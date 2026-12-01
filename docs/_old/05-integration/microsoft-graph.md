---
doc_id: ERP-INT-002
title: Microsoft Graph and Entra ID integration
category: Integration
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Developers, IT administrators, security reviewers
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Microsoft Graph and Entra ID integration

## 1. Purpose
The portal uses Microsoft Entra ID for sign-in and Microsoft Graph for files (SharePoint), mail, Teams activity alerts and user directory sync. This document describes the Graph and Entra calls as built. Child documents: [sharepoint.md](sharepoint.md), [email.md](email.md), [teams.md](teams.md). No tenant identifiers, client identifiers, secrets or server names are written here; configuration is referred to by variable name.

## 2. Overview
```mermaid
flowchart LR
  P[Portal backend] -->|app-only token| G[Microsoft Graph v1.0]
  P -->|authorization code, token checks| E[Entra ID]
  G --> SP[SharePoint drive]
  G --> MX[Exchange mail]
  G --> TM[Teams activity feed]
  G --> DR[Directory: users, managers, roles]
  U[User] -->|sign-in| E
```
*Figure 1. What the backend uses Graph for.*

The backend calls Graph directly with `httpx` (no Graph SDK) against `https://graph.microsoft.com/v1.0`. Tokens are obtained with `msal` (`backend/app/auth/microsoft.py`). The frontend never calls Graph for business data and never receives an app-only token or the client secret.

## 3. Identities and tokens
| Identity | Grant | Used for | Code |
|---|---|---|---|
| Application (app-only) | Client credentials, scope `https://graph.microsoft.com/.default` | SharePoint files, sending mail, Teams activity alerts, user directory sync, Global Administrator lookup | `get_app_graph_token()` |
| Signed-in user (delegated) | Authorization code, scope `User.Read` | Read own profile and manager at sign-in | `get_auth_url`, `exchange_code_for_token`, `get_microsoft_user_profile`, `get_microsoft_manager_profile` |
| Signed-in user via Teams or the Android app | Teams or app token exchanged On-Behalf-Of for `User.Read`, `Directory.Read.All`, `User.Read.All` (best effort) | Delegated Graph reads when available | `modules/main/routes/auth.py` `teams_token_login` |

Behaviour to know:
- If the server cannot reach Microsoft sign-in, `get_app_graph_token` answers **HTTP 503** with the reason ("The server could not reach Microsoft sign-in ... Check the server's internet/DNS connection and try again in a minute"). SharePoint, mail and Teams all depend on this token.
- An OBO failure never blocks the sign-in; only features that need a delegated Graph token are affected.
- The portal's own session is separate from Microsoft tokens: 15-minute access cookie, 30-day sliding refresh (see [LLD](../01-architecture/lld.md)).

## 4. Calls the backend makes
| Purpose | Graph call | Token | Source |
|---|---|---|---|
| Own profile | `GET /me` (selected fields) | delegated | `auth/microsoft.py` |
| Own manager | `GET /me/manager` (404 means no manager) | delegated | `auth/microsoft.py` |
| All enabled users (sync) | `GET /users` with `accountEnabled eq true`, page size 999, follows next links | app-only | `list_azure_org_users` |
| Manager of each user (sync) | `GET /users/{id}/manager`, all started at once | app-only | `list_azure_org_users` |
| Global Administrator members | `GET /directoryRoles/roleTemplateId=.../members` | app-only | `get_azure_admin_ids` |
| Upload, download, delete, preview, thumbnails, versions, share for editing | `/sites/{site}/drive/...` | app-only | `utils/sharepoint.py`, see [sharepoint.md](sharepoint.md) |
| Send mail | `POST /users/{sender}/sendMail` | app-only | `utils/email.py`, see [email.md](email.md) |
| Teams activity alert | `POST /users/{azure id}/teamwork/sendActivityNotification` | app-only | `utils/notifications.py`, see [teams.md](teams.md) |

Failure handling: a Graph error is raised with the status and the first 500 characters of Graph's reply, so a missing permission can be told apart from a revoked consent. The Global Administrator lookup raises instead of returning an empty list, so a failed call cannot strip everyone's admin flag.

## 5. Directory sync
- A scheduled job (`azure_user_sync`, 02:00 IST, in `main.py`) runs `modules/main/services/azure_sync.py` so that people who left the company lose access without an admin pressing "Sync Azure Users". An admin can also run it from the portal (`POST /users/sync-azure`, 120 s time-out in the client).
- Rule recorded by the owner (2026-11-04): being an Azure Global Administrator is not the same as being the portal admin. The one portal admin is set by `PORTAL_ADMIN_EMAIL`. Admins never approve by virtue of being admin.
- The company e-mail domain check uses `DOMAIN_EMAIL`; an empty value allows all domains.

## 6. Permissions required in Entra ID
The portal's code needs the following; the actual consent state is only visible in the Entra admin centre.

| Permission type | Permission | Needed for | Source of the requirement |
|---|---|---|---|
| Application | `Sites.Selected` (granted to the one SharePoint site) | Files | Earlier document; verify in Entra |
| Application | `Mail.Send` | Sending mail from the sender mailbox | Implied by `sendMail`; verify in Entra |
| Application | `TeamsActivity.Send` | Teams activity alerts | Comment in `utils/notifications.py` |
| Application | `User.Read.All` and `Directory.Read.All` | User sync and Global Administrator lookup (`RoleManagement.Read.Directory` is an alternative) | Comments in `auth/microsoft.py` |
| Delegated | `User.Read` | Sign-in profile | `get_auth_url` |
| Delegated (OBO) | `User.Read`, `Directory.Read.All`, `User.Read.All` | Teams and Android sign-in | `teams_token_login` |
| Exposed API | scope `access_as_user`, Teams clients pre-authorized | Silent Teams and Android sign-in | [teams.md](teams.md) |

## 7. Configuration names
`AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_REDIRECT_URI`, `AZURE_API_AUDIENCES`, `DOMAIN_EMAIL`, `PORTAL_ADMIN_EMAIL`, `SHAREPOINT_SITE_ID`, `SHAREPOINT_FOLDER`, `SENDER_EMAIL`. Values are only in the server environment. See [configuration reference](../12-reference/configuration.md).

## 8. Not implemented
The code has no Graph use for calendar, Outlook events, Planner, Copilot or chat messages. Teams has no bot, message extension or adaptive card.

## 9. Change rules
Update this document when a Graph endpoint, a permission, an identity or the sign-in flow changes, and add the change to the [integration catalogue](integration-catalogue.md).

## Open points
- verify: the consented application permissions in Entra (section 6) and whether `Sites.Selected` is still the only SharePoint permission.
- verify: whether the client secret has an expiry date and who renews it (owner: IT administrator).
- The earlier version claimed Teams SSO replay protection through the token `jti`. The current `teams_token_login` has no such check (removed by owner decision 2026-10-27); `backend/app/tests/test_teams_sso.py` may still describe replay tests, verify.

## Related documents
- [Integration catalogue](integration-catalogue.md), [SharePoint](sharepoint.md), [Email](email.md), [Teams](teams.md)
- [ADR 0002 Microsoft SSO](../11-decisions/0002-microsoft-sso.md)
- [Security](../04-security/security.md), [Architecture](../01-architecture/architecture.md)
