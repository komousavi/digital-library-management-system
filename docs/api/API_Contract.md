# Digital Library Management System — API Contract

| | |
|---|---|
| **Version** | 0.1 (Sprint 2) |
| **Last updated** | 2026-12-20 |
| **Backend** | Django 6 + Django REST Framework, JWT (SimpleJWT), SQLite for local development |
| **Branches covered** | `feature/authentication-api` (accounts), `feature/home-api` (library) |
| **Status** | All endpoints below were called against the running server and the responses are real. |

This document is the agreement between the Backend and the Flutter app. If the code and this document ever disagree, fix whichever is wrong and update the **Changelog** at the bottom.

---

## 1. Conventions

### 1.1 Base URL

| Where the Flutter app runs | Base URL |
|---|---|
| Android emulator | `http://10.0.2.2:8000` |
| iOS simulator / Windows desktop / Chrome | `http://127.0.0.1:8000` |
| Real phone | `http://<computer-LAN-IP>:8000` (server started with `runserver 0.0.0.0:8000`) |

Keep the base URL in one constant in the Flutter code.

### 1.2 Request and response format

- Bodies are JSON. Send the header `Content-Type: application/json` on every POST/PATCH.
- Paths end with a trailing slash (`/api/home/`). Leaving it off can cause a redirect or an error.

### 1.3 Authentication

1. Log in (`POST /api/auth/login/`) to receive an `access` token and a `refresh` token.
2. Send the access token on every protected request:

   ```
   Authorization: Bearer <access>
   ```
3. **Access token lifetime: 60 minutes. Refresh token lifetime: 1 day.** When the access token expires the server answers `401`; call `POST /api/auth/token/refresh/` for a new pair.
4. Everything except **Register**, **Login** and **Refresh** requires a valid access token (this is the project-wide default).

### 1.4 Roles

`ADMIN` (مدیر سیستم), `LIBRARIAN` (کتابدار), `MEMBER` (کاربر عادی). A Django superuser is treated as `ADMIN`. New registrations are always `MEMBER`.

### 1.5 Error shapes

The server returns one of three shapes. Always check the HTTP status code first.

| Shape | Example | When |
|---|---|---|
| Message | `{"detail": "Authentication credentials were not provided."}` | Missing token, no permission, not found, wrong method, logout errors |
| Token error | `{"detail": "...", "code": "token_not_valid", "messages": [...]}` | Invalid / expired / blacklisted token (`messages` appears only for bad access tokens) |
| Field errors | `{"username": ["A user with that username already exists."]}` | Validation errors (400). Each key is a field name. |

> Error message texts for validation can be English (Django defaults) or Persian (custom messages). Do not match on the text — match on the status code and the field name.

### 1.6 HTTP status codes used

| Code | Meaning in this API |
|---|---|
| 200 | Success |
| 201 | Created (register) |
| 205 | Success with no content to show (logout) — treat as success |
| 400 | Invalid input (validation errors, missing fields) |
| 401 | Missing, invalid, expired, or blacklisted token, or wrong login credentials |
| 403 | Logged in but not allowed (wrong role) |
| 404 | Not found (e.g. page number out of range) |
| 405 | Method not allowed (e.g. POST to a GET-only endpoint) |
| 500 | Unexpected server error |

---

## 2. Endpoint index

| # | Method | Path | Auth | Area | Status |
|---|---|---|---|---|---|
| 1 | POST | `/api/auth/register/` | None | Accounts | Done |
| 2 | POST | `/api/auth/login/` | None | Accounts | Done |
| 3 | POST | `/api/auth/token/refresh/` | None (refresh token in body) | Accounts | Done |
| 4 | POST | `/api/auth/logout/` | Bearer | Accounts | Done |
| 5 | GET / PATCH | `/api/auth/profile/` | Bearer | Accounts | Done |
| 6 | GET | `/api/auth/admin/users/` | Bearer, ADMIN only | Accounts | Done |
| 7 | GET | `/api/home/` | Bearer | Library | Done |
| 8 | GET | `/api/categories/` | Bearer | Library | Done |
| 9 | GET | `/api/resources/` | Bearer | Library | Done |

---

## 3. Accounts endpoints

### 3.1 Register — `POST /api/auth/register/`

Creates a new `MEMBER` account. No token is returned; log in afterwards.

**Request body**

| Field | Type | Required | Rules |
|---|---|---|---|
| `username` | string | Yes | Must be unique |
| `password` | string | Yes | At least 8 characters |
| `password_confirm` | string | Yes | Must equal `password` |
| `email` | string | No | Must be a valid email address if sent, and must not be used by another account (upper/lower case is ignored) |
| `first_name` | string | No | |
| `last_name` | string | No | |

```json
{
  "username": "ali",
  "email": "a@x.com",
  "first_name": "Ali",
  "last_name": "R",
  "password": "Pass12345!",
  "password_confirm": "Pass12345!"
}
```

**Success — 201 Created**

```json
{
  "id": 2,
  "username": "ali",
  "email": "a@x.com",
  "first_name": "Ali",
  "last_name": "R",
  "role": "MEMBER"
}
```

**Errors**

| Status | Body | Cause |
|---|---|---|
| 400 | `{"username": ["A user with that username already exists."]}` | Username taken |
| 400 | `{"password": ["Password and password confirmation do not match."]}` | `password` ≠ `password_confirm` |
| 400 | `{"email": ["A user with this email already exists."]}` | Email already used by another account (compared ignoring upper/lower case). An empty email is allowed and is not checked. |
| 400 | `{"username": ["This field is required."], "password": ["Ensure this field has at least 8 characters."]}` | Missing or too-short fields |
| 400 | `{"email": ["Enter a valid email address."]}` | Bad email format |

---

### 3.2 Login — `POST /api/auth/login/`

Login is by **username** (email login is not supported).

**Request body**

| Field | Type | Required |
|---|---|---|
| `username` | string | Yes |
| `password` | string | Yes |

```json
{ "username": "ali", "password": "Pass12345!" }
```

**Success — 200 OK**

```json
{
  "refresh": "<refresh-token>",
  "access": "<access-token>"
}
```

The reply has **no** `user` or `message` field. Call `GET /api/auth/profile/` to get the user's details and role.

**Errors**

| Status | Body | Cause |
|---|---|---|
| 401 | `{"detail": "No active account found with the given credentials"}` | Wrong username/password, or inactive account |
| 400 | `{"username": ["This field is required."], "password": ["This field is required."]}` | Missing fields |
| 400 | `{"username": ["This field may not be blank."], "password": ["This field may not be blank."]}` | Fields sent but empty (`""`) |
| 405 | `{"detail": "Method \"GET\" not allowed."}` | Any method other than `POST` |

**Notes for the Flutter app**

- All login failures caused by credentials return the **same** `401` message: wrong password, unknown username and inactive account. This is intentional so the server does not reveal which usernames exist. The app must show one general message (for example "Invalid username or password") and must not try to tell these cases apart.
- Decide by **status code**, not by message text: `401` means wrong credentials, `400` means a field problem (show each message next to its field), and a network or `5xx` error means the server is unavailable.
- The login reply contains no user data. To show the user's name and role, call `GET /api/auth/profile/` right after a successful login.

---

### 3.3 Refresh token — `POST /api/auth/token/refresh/`

**Request body**

| Field | Type | Required |
|---|---|---|
| `refresh` | string | Yes |

**Success — 200 OK**

```json
{ "access": "<new-access-token>", "refresh": "<new-refresh-token>" }
```

Refresh tokens are rotated: store the **new** `refresh` value from this reply.

**Errors**

| Status | Body | Cause |
|---|---|---|
| 401 | `{"detail": "Token is invalid", "code": "token_not_valid"}` | Malformed or expired refresh token |
| 401 | `{"detail": "Token is blacklisted", "code": "token_not_valid"}` | Refresh token was used in logout |
| 400 | `{"refresh": ["This field is required."]}` | Missing field |

If refresh fails with 401, the user must log in again.

---

### 3.4 Logout — `POST /api/auth/logout/`

Cancels the refresh token so it can no longer be used. The app must also delete both tokens from its own storage.

**Headers:** `Authorization: Bearer <access>`

**Request body**

| Field | Type | Required |
|---|---|---|
| `refresh` | string | Yes |

**Success — 205 Reset Content**

```json
{ "detail": "با موفقیت از حساب کاربری خارج شدید." }
```

**Errors**

| Status | Body | Cause |
|---|---|---|
| 400 | `{"detail": "ارسال توکن refresh الزامی است."}` | `refresh` missing |
| 400 | `{"detail": "توکن نامعتبر است یا قبلاً باطل شده است."}` | Invalid or already-cancelled refresh token |
| 401 | `{"detail": "Authentication credentials were not provided."}` | No access token |

The server blacklists the refresh token that is sent in the body. It does **not** check that this token belongs to the logged-in user, so the app must always send the refresh token it received at login. After a successful logout, trying to refresh with the same token returns `401` with `Token is blacklisted`.

---

### 3.5 Profile — `GET` and `PATCH /api/auth/profile/`

Shows or edits the **logged-in user's own** profile.

**Headers:** `Authorization: Bearer <access>`

**GET — 200 OK**

```json
{
  "id": 2,
  "username": "ali",
  "email": "a@x.com",
  "first_name": "Ali",
  "last_name": "R",
  "role": "MEMBER",
  "phone_number": null,
  "is_active": true,
  "date_joined": "2026-12-09T12:05:59.087043Z"
}
```

`phone_number` can be `null`.

**PATCH body** — send only the fields to change.

| Editable | Read-only (ignored if sent) |
|---|---|
| `email`, `first_name`, `last_name`, `phone_number` | `id`, `username`, `role`, `is_active`, `date_joined` |

**PATCH — 200 OK** returns the full profile as above.

**Errors:** 401 (no or invalid token), 400 (invalid field value, same field-error shape as Register).

---

### 3.6 List all users (admin) — `GET /api/auth/admin/users/`

**Headers:** `Authorization: Bearer <access>` — the user must have role `ADMIN` or be a superuser.

**Success — 200 OK** — a plain JSON list (not paginated), each item has the same fields as the profile response.

```json
[
  { "id": 1, "username": "boss", "email": "b@x.com", "first_name": "", "last_name": "",
    "role": "MEMBER", "phone_number": null, "is_active": true,
    "date_joined": "2026-12-09T12:05:54.731311Z" }
]
```

**Errors**

| Status | Body | Cause |
|---|---|---|
| 403 | `{"detail": "You do not have permission to perform this action."}` | Logged in but not an admin |
| 401 | `{"detail": "Authentication credentials were not provided."}` | No token |

---

## 4. Library endpoints

All library endpoints need `Authorization: Bearer <access>` and only ever return resources the logged-in user is allowed to see.

### 4.0 Which resources are returned

A resource appears **only if**:

- its status is **published** (drafts and archived resources never appear), **and**
- its access policy is **public** or **registered** (subscription-only and restricted resources are not shown yet).

The `count` values and page contents are calculated from this visible set only, so hidden resources are never revealed. Lists are sorted **newest first**.

### 4.1 Item shapes

**Resource card**

| Field | Type | Notes |
|---|---|---|
| `id` | integer | |
| `title` | string | |
| `authors` | string | May be empty (`""`) |
| `category` | string or `null` | The category **name**, not its id |
| `language` | string | May be empty (`""`), e.g. `"fa"` |

**Category**

| Field | Type |
|---|---|
| `id` | integer |
| `name` | string |

> In Flutter, make `authors`, `category` and `language` nullable/default-safe in the model.

---

### 4.2 Home screen — `GET /api/home/`

Everything the home screen needs in a single call. No parameters.

**Success — 200 OK**

```json
{
  "categories": [
    { "id": 1, "name": "ادبیات" },
    { "id": 2, "name": "تاریخ" }
  ],
  "featured": [
    { "id": 2, "title": "تاریخ بیهقی", "authors": "ابوالفضل بیهقی", "category": "تاریخ", "language": "fa" }
  ],
  "latest": [
    { "id": 3, "title": "مهندسی نرم‌افزار", "authors": "سامرویل", "category": "علوم کامپیوتر", "language": "fa" }
  ]
}
```

| Key | Content |
|---|---|
| `categories` | All categories, alphabetical |
| `featured` | Up to 10 visible resources marked as featured, newest first |
| `latest` | Up to 10 newest visible resources |

**Empty state:** with no data the reply is `200` with `{"categories": [], "featured": [], "latest": []}` — it is **not** an error. The app should show a friendly "nothing here yet" message.

**Errors:** 401 (no/invalid/expired token), 405 (non-GET method).

---

### 4.3 Categories — `GET /api/categories/`

Returns all categories as a plain list (no paging), alphabetical.

**Success — 200 OK**

```json
[
  { "id": 1, "name": "ادبیات" },
  { "id": 2, "name": "تاریخ" },
  { "id": 3, "name": "علوم کامپیوتر" }
]
```

Empty database: `[]`.

**Errors:** 401.

---

### 4.4 Resources list — `GET /api/resources/`

Paginated list of visible resources.

**Query parameters (all optional)**

| Parameter | Type | Default | Meaning |
|---|---|---|---|
| `page` | integer | 1 | Page number |
| `page_size` | integer | 20 | Items per page (maximum 50) |
| `category` | integer | — | Only resources in this category id |

**Success — 200 OK**

```json
{
  "count": 3,
  "next": "http://127.0.0.1:8000/api/resources/?page=2&page_size=1",
  "previous": null,
  "results": [
    { "id": 3, "title": "مهندسی نرم‌افزار", "authors": "سامرویل", "category": "علوم کامپیوتر", "language": "fa" }
  ]
}
```

| Field | Meaning |
|---|---|
| `count` | Total visible resources matching the filter (all pages) |
| `next` / `previous` | Full URL of the next/previous page, or `null` |
| `results` | The items of this page |

**Edge cases**

| Situation | Response |
|---|---|
| No resources | `200`, `{"count": 0, "next": null, "previous": null, "results": []}` |
| `category` id that does not exist | `200` with an empty `results` |
| `category=abc` (not a number) | `400` `{"category": "Category must be a number."}` |
| `page` beyond the last page | `404` `{"detail": "Invalid page."}` |

**Errors:** 400, 401, 404 as above.

---

## 5. Known differences and open decisions

These are things the team should decide; the contract above describes **how the code behaves today**.

1. **Error format.** The Sprint 2 planning document showed errors as `{"success": false, "message": ..., "errors": {...}}`. The real API uses Django REST Framework's shapes (section 1.5). Decide whether to change the code or the planning document.
2. **Token lifetimes.** The planning document says access 30 min / refresh 7 days. The code uses **60 min / 1 day**.
3. **Duplicate username status.** The planning document suggested `409`. The code returns `400` with `{"username": [...]}`.
4. **Login and register shapes.** The planning document showed a `message` and `user` object in the login reply and a `message` in the register reply. The real replies are as shown in sections 3.1–3.2.
5. **Login by email.** Not supported — username only.
6. **Guests.** Every endpoint, including the home page, requires login. Guest browsing of public resources is not available yet.
7. **Refresh rotation.** After a refresh, the old refresh token is not cancelled (it keeps working until it expires). Consider cancelling old tokens after rotation.
8. **Registration checks.** Only the 8-character minimum is enforced on passwords. Email addresses must be unique (ignoring upper/lower case) when provided; an empty email is allowed.

---

## 6. Template for adding a new endpoint

Copy this block, fill it in, and add a row to the index in section 2.

````markdown
### X.Y Name — `METHOD /api/path/`

One sentence: what it does and who may call it.

**Headers:** `Authorization: Bearer <access>` (or "none")

**Request body / query parameters**

| Field | Type | Required | Rules |
|---|---|---|---|
| | | | |

```json
{ }
```

**Success — 200 OK**

```json
{ }
```

**Errors**

| Status | Body | Cause |
|---|---|---|
| 400 | `{ }` | |
| 401 | `{"detail": "Authentication credentials were not provided."}` | No token |
| 403 | | |

**Notes:** empty-state behaviour, nullable fields, who owns the endpoint.
````

---

## 7. Changelog

| Date | Change | By |
|---|---|---|
| 2026-12-09 | First version: accounts endpoints 1–6 and library endpoints 7–9 documented from the running code. | — |
| 2026-12-20 | Login contract reviewed against the running API (BF-03): added blank-field and 405 errors and notes for the Flutter app. Registration: added duplicate-email error and the English password message (BF-01). Logout: documented token ownership behaviour (BF-08). | — |
