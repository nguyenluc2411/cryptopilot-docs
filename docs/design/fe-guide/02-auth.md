# 02 · Authentication and access

Endpoint details (request, response, errors) are in [modules/auth.md](modules/auth.md). This file is
the model.

## Tokens

| | Access token | Refresh token |
|---|---|---|
| Format | JWT, HS256 (RFC 7519) | Opaque 256-bit random string (URL-safe) |
| Lifetime | 15 minutes | 7 days; 30 days with `rememberMe: true` |
| Sent as | `Authorization: Bearer <token>` (RFC 6750) | **Web:** `HttpOnly` cookie `cp_refresh`, set and read by the backend only (D-174, T-167). **Mobile:** JSON body of `/auth/refresh` and `/auth/logout` |
| Expiry given in | `accessTokenExpiresAt` (ISO 8601 UTC) | `refreshTokenExpiresAt` (ISO 8601 UTC) |
| Rotation | New one on each refresh | **Single use.** Each refresh returns a new one and retires the old |
| Claims you may read | `sub` (user id, UUID), `role` (`TRADER`/`ADMIN`), `sid` (session id), `exp`, `iat`, `iss`, `jti` | — |

Rules the client must follow:

1. Replace **both** tokens with the pair a refresh returns. Presenting a refresh token a second time
   is treated as theft: the whole session (all tokens of that login) is revoked and the call answers
   401 `SESSION_EXPIRED` (MSG44). TD 7.15.
2. "Remember me" survives renewals: a 30-day session keeps 30 days at every refresh (D-26). The
   client does not resend `rememberMe` on refresh.
3. Do not decide expiry from the JWT clock alone; use `accessTokenExpiresAt` and refresh about
   60 s before it. A 401 can still arrive earlier (revoked session), so also refresh on 401.
4. A session revoked elsewhere (password change, password reset, logout of that session) stops the
   access token within at most one minute (`sid` liveness cache, D-33): the next call answers 401
   `AUTHENTICATION_REQUIRED` MSG44.

Source: `backend/src/main/resources/application.yml` (`cryptopilot.auth.token.*`),
`backend/src/main/java/com/cryptopilot/auth/config/TokenProperties.java#L64`,
`backend/src/main/java/com/cryptopilot/auth/service/impl/AccessTokenIssuer.java#L68`.
Spec: SRS 3.2.3, TD 5.3, TD 7.15, D-26, D-33.

## Token storage

| Client | Access token | Refresh token |
|---|---|---|
| Web | Memory only (a module variable or React state), never `localStorage` or `sessionStorage` | **Not stored by the web at all** (D-174, replaces D-109). The backend keeps it in the `HttpOnly` cookie `cp_refresh`; script cannot read it, and the body's `refreshToken` is `null`. See "Web: cookie session" below |
| Mobile | Memory | `flutter_secure_storage` (Keychain / Keystore). T-088 "refresh works after app restart" depends on this. Mobile keeps the JSON-body flow, unchanged |

An XSS bug can still use the access token while the page is open (at most 15 minutes per token), but it can no
longer carry the session away: the refresh token never reaches script. Keep a strict Content-Security-Policy and
avoid `dangerouslySetInnerHTML`.

## Web: cookie session (D-174, backend T-167, web T-168)

**Status:** backend done on `feature/T-167-refresh-cookie` (not merged yet). The web change is T-168.

### The switch: one request header

Send `X-Session-Transport: cookie` on `POST /auth/login`, `/auth/refresh` and `/auth/logout`, and send these three
calls with `credentials: 'include'` (fetch) / `withCredentials: true` (axios). Without the header the endpoints
behave exactly as before (the mobile flow). The header is also the forgery guard: the backend reads the cookie
**only** when the header is there, and a page on another site cannot send a custom header without a CORS preflight
that the backend refuses.

| Call | Web sends | Backend answers |
|---|---|---|
| `POST /auth/login` | header + JSON `{ email, password, rememberMe }` | `200 SessionResponse` with `refreshToken: null`; `Set-Cookie: cp_refresh=…` |
| `POST /auth/refresh` | header only, **no body** (the cookie goes by itself) | `200 SessionResponse` with `refreshToken: null`; new `Set-Cookie` (rotated) |
| `POST /auth/refresh` refused | — | `401 SESSION_EXPIRED` MSG44, and `Set-Cookie` that deletes the cookie (`Max-Age=0`) |
| `POST /auth/logout` | header only, no body | `204`, always; `Set-Cookie` that deletes the cookie |

The cookie: `cp_refresh`, `HttpOnly; Secure; SameSite=Strict; Path=/api/v1/auth`.

- **Remember me ticked:** `Max-Age` = until `refreshTokenExpiresAt` (30 days, renewed at every refresh). The
  session survives closing the browser.
- **Not ticked:** no `Max-Age`, a browser-session cookie. Closing the browser ends it (a reload does not).
- `Path=/api/v1/auth`: the cookie never goes with other API calls or the WebSocket; those keep
  `Authorization: Bearer <access token>`.

### Start-up (page load, new tab, reopened browser)

The web can no longer tell from storage whether a session exists. On start, call `POST /auth/refresh` once (with the
header). `200` → signed in (access token in memory, `role` from the body). `401` → signed out, show the public
pages; **this 401 is normal, do not show MSG44** for it. Show MSG44 only when a session that was running ends.
The landing page (SCR-01) is guest-only like SCR-02…06: a session restored there goes to its home
(Trader SCR-08, Admin SCR-33), otherwise a new tab shows the guest page of a signed-in user.

The signed-in email is not in `SessionResponse` (a sign-in response is not a profile). A Trader reads it from
`GET /me/profile`. An Admin has no profile endpoint; if the header needs the email after a reopen, keep only the
email (not a credential) in `localStorage` when Remember me is ticked, `sessionStorage` otherwise.

### Several tabs: one refresh at a time across tabs

Every tab of the site shares the one cookie. If two tabs refresh at the same moment, both send the same token; the
first rotates it, the second presents a token that is already used, which the backend treats as theft and revokes
the whole session (TD 7.15) — both tabs are signed out. So serialise refreshes across tabs with the Web Locks API
(supported by every current browser). After the lock, the browser already holds the rotated cookie, so the waiting
tab simply refreshes with the new one; no token has to be passed between tabs.

```ts
let inTab: Promise<Session> | null = null;           // one refresh per tab (as today)

export function refreshOnce(): Promise<Session> {
  inTab ??= navigator.locks
    .request('cp-auth-refresh', () =>                 // one refresh across all tabs
      fetch(`${api}/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'X-Session-Transport': 'cookie' },
      }).then(toSessionOr401))
    .finally(() => { inTab = null; });
  return inTab;
}
```

Signing out in one tab: post a message on a `BroadcastChannel('cp-auth')` so the other tabs drop their access token
and go to SCR-01 (their next refresh would answer 401 anyway).

### What the web removes

- `sessionStorage` / `localStorage` of `refreshToken` and `refreshTokenExpiresAt` (D-109's store). Clear the old
  key once on start so a token saved by the previous version does not stay on the device.
- Sending `refreshToken` in any body.

### Local development

The cookie works across `http://localhost:5173` → `http://localhost:8080` because both are the same *site*: use
`localhost` for both, not `localhost` for one and `127.0.0.1` for the other. The dev profile already allows
`http://localhost:*` with credentials. Chrome, Edge and Firefox keep a `Secure` cookie on `http://localhost`. On
staging the web and `/api` share one origin (Caddy), so there is no CORS at all.

## Flows

### Sign in, call, refresh, sign out

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant C as Client
    participant A as Backend /api/v1
    U->>C: email, password, remember me
    C->>A: POST /auth/login
    alt success
        A-->>C: 200 SessionResponse (accessToken, refreshToken, expiries, role)
        C->>C: keep tokens, route TRADER to SCR-08, ADMIN to SCR-33
    else refused
        A-->>C: 401 MSG08, 403 MSG10 or MSG11, 429 MSG09
    end
    C->>A: GET /me/profile with Bearer access token
    A-->>C: 200
    Note over C: about 60 s before accessTokenExpiresAt, or on any 401
    C->>A: POST /auth/refresh (web: cookie + X-Session-Transport, mobile: refreshToken in body)
    alt live session
        A-->>C: 200 new pair, replace both
    else reused, expired or revoked
        A-->>C: 401 SESSION_EXPIRED MSG44
        C->>U: MSG44 dialog, go to SCR-04
    end
    U->>C: Log out
    C->>A: POST /auth/logout (web: cookie + header, mobile: refreshToken and optional fcmToken)
    A-->>C: 204 always
    C->>C: drop tokens, go to SCR-01
```

### Concurrent requests and one refresh

Several requests can fail with 401 at the same moment. Run **one** refresh at a time and queue the
others behind it, then replay them with the new access token. Two parallel refreshes with the same
token make the second one a reuse, which revokes the session. On the web this must hold **across tabs**
too: see "Several tabs" above. Mobile (one app instance):

```ts
let refreshing: Promise<Session> | null = null;
function refreshOnce(): Promise<Session> {
  refreshing ??= api.post('/auth/refresh', { refreshToken: store.refreshToken })
    .then(save)
    .finally(() => { refreshing = null; });
  return refreshing;
}
```

### Register and verify

```mermaid
sequenceDiagram
    autonumber
    participant G as Guest
    participant C as Client
    participant A as Backend
    participant M as Mailbox
    G->>C: SCR-02 form
    C->>A: POST /auth/register
    A-->>C: 201 messageCode MSG05
    A--)M: verification link, valid 24 h (not sent yet, T-057)
    G->>C: opens link, SCR-03 reads token from the URL
    C->>A: POST /auth/verify-email with token
    alt valid
        A-->>C: 200 MSG06
    else invalid, used or expired
        A-->>C: 400 MSG07, offer resend
        C->>A: POST /auth/resend-verification
        A-->>C: 202 MSG05 whatever the address, or 429 MSG46
    end
```

Resend limit (BR-65, T-105, IN REVIEW): per address, 60 s apart and 5 in any rolling 24 h, the same for every
address whether or not it holds an account. Over it: **429** `VERIFICATION_RESEND_LIMITED`, `messageCode` **MSG46**,
body `retryAfter` (seconds, integer; also `messageArgs[0]`) and header `Retry-After` with the same value. Show MSG46
with `{time}` from `retryAfter` and disable the resend button for that long; do not retry automatically.

The link URL format is decided by the mail template (T-057) and is not in code yet. Plan SCR-03 to
read a `token` query parameter and send it in the body; never send the token in a URL to the API.

### Password reset

`POST /auth/forgot-password` always answers 202 MSG12 (no account enumeration). The reset link is
valid 30 minutes, once. `POST /auth/reset-password` answers 200 MSG13 and revokes **every** session
of the account, so send the user to SCR-04 to sign in again. Same mail caveat as above.

## Roles (RBAC)

Role rules are path rules in the security filter chain (D-27). Anything not listed answers 403.

| Path | Guest | TRADER | ADMIN |
|---|---|---|---|
| `POST /auth/register, verify-email, resend-verification, login, refresh, logout, forgot-password, reset-password` | ✔ | ✔ | ✔ |
| `GET /market/**` | ✔ | ✔ | ✔ |
| `/ws` (STOMP handshake) | ✔ | ✔ | ✔ |
| `PUT /me/password` | — | ✔ | ✔ |
| `/me/**` (except password), `/analysis/**`, `/watchlist/**`, `/alerts/**`, `/notifications/**`, `/plans/**`, `/journal/**`, `/strategies`, `/posts/**`, `/comments/**`, `/media/**`, `/news/**`, `/ai/**`, `/billing/packages`, `/billing/orders/**`, `/billing/subscription` | — | ✔ | — (403) |
| `/admin/**` | — | — | ✔ |
| everything else | 403 | 403 | 403 |

- No token or an invalid/expired token on a protected path → 401 `AUTHENTICATION_REQUIRED` MSG44.
- Wrong role → 403 `ACCESS_DENIED` MSG43 (SRS has no "forbidden" message, A-24).
- An ADMIN calling a Trader path (e.g. `/me/profile`) gets 403. Admin screens use only the Security
  tab of SCR-07 (`PUT /me/password`).
- Paths listed for future modules return 403/404 until their controller exists; do not probe them.

Source: `backend/src/main/java/com/cryptopilot/auth/config/SecurityConfig.java#L143` (public auth),
`#L163` (market), `#L177` (ws), `#L188` (password), `#L194` (Trader area), `#L214` (admin).
Spec: SRS 3.1.3, TD 5.3, D-27.

### Route guards (T-030)

- Read `role` from `SessionResponse.role` at sign-in; keep it with the session. After a reload, read
  it from the access token's `role` claim (decode only, do not verify on the client).
- TRADER home = SCR-08, ADMIN home = SCR-33 (SRS 3.2.3).
- A guard is a convenience; the server decides. Always handle 401/403 from any call.

## Plan gating (subscription entitlements)

"Trader (PRO/PREMIUM)" is not a role. Plan features are checked per request by the backend
(`EntitlementApi`), D-54. Plan values (seed `V11`, configurable later by UC-47; `V61` turns
`FUTURES_ANALYSIS` on for FREE, D-131, PR #93):

| Entitlement (`Feature`) | FREE | PRO | PREMIUM | Enforced today in |
|---|---|---|---|---|
| `FUTURES_ANALYSIS` — Futures analysis, Futures plans, Futures alerts | ✔ since V61 (PR #93, D-131); ✗ before | ✔ | ✔ | Plans and alerts (develop); `/analysis/futures`, Futures metrics and the metric blocks of Futures stats on branch `feat/t-107-analysis-gates` (T-107, not merged) |
| `SCORE_COMPONENTS` — setup score components | ✗ | ✔ | ✔ | `componentsLocked` in `GET /analysis`, on branch `feat/t-107-analysis-gates` (T-107, not merged) |
| `ACTIVE_PLAN_MAX` — ACTIVE plans + open positions | 3 | unlimited | unlimited | Plans (develop) |
| `WATCHLIST_MAX` | 5 | 50 | 100 | Watchlist (develop) |
| `ACTIVE_ALERT_MAX` | 3 | 20 | 50 | Alerts (develop) |
| `INDICATOR_ALERT` | ✗ | ✔ | ✔ | Alerts (develop) |
| `EXTERNAL_ALERT_CHANNELS` — email/push for alerts | ✗ | ✔ | ✔ | Alerts (develop) |
| `ADVANCED_PERFORMANCE` | ✗ | ✔ | ✔ | Implemented: `GET /journal/performance/*` (develop, PR #94) |
| `NEWS_AI_INSIGHT` | — | — | — | **Not used** (D-141): news summary and sentiment are shown on every plan; do not gate or list it as a paid benefit |
| `AI_CHAT_DAILY` — questions per day | 0 | 30 | 100 | Planned (T-075) |
| `AI_PERFORMANCE_CONTEXT` | ✗ | ✗ | ✔ | Planned (T-075) |
| `VIDEO_POST` | ✗ | ✗ | ✔ | Planned (T-062) |

How a refusal looks:

| Case | Status | `code` | `messageCode` | `messageArgs` |
|---|---|---|---|---|
| Feature not in plan | 403 | `PLAN_FEATURE_NOT_INCLUDED` | MSG29 | `[lowestTier]`, e.g. `["PRO"]` |
| Limit reached | 409 | `PLAN_LIMIT_REACHED` | MSG27 | `[max, items, tier]`, e.g. `["5", "watchlist items", "FREE"]` |
| Daily AI quota | 429 | `AI_DAILY_QUOTA_EXHAUSTED` | MSG30 | `[quota]` (planned) |

**Gap:** no endpoint tells the client the caller's plan or limits up front (`GET /billing/subscription`
is planned). CR-08 asks for lock icons on features the plan does not include, before the click.
Today the client can only learn it from a 403/409, or from `GET /watchlist` → `limit`. Recorded as
FEQ-02 in `07-open-questions.md`.

Source: `backend/src/main/java/com/cryptopilot/billing/model/enums/Feature.java#L13`,
`backend/src/main/java/com/cryptopilot/billing/service/impl/EntitlementServiceImpl.java#L79`,
`backend/src/main/resources/db/migration/V11__seed_subscription_packages.sql`.
Spec: SRS 3.1.3, Table 3.1, BR-62, CR-08, D-54, D-58, D-60.
