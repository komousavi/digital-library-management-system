[API_Contract (1).md](https://github.com/user-attachments/files/36945512/API_Contract.1.md)
# Digital Library Management System — API Contract

| | |
|---|---|
| **Version** | 0.5 (adds the language list) |
| **Last updated** | 2026-12-30 |
| **Backend** | Django 6 + Django REST Framework, JWT (SimpleJWT), SQLite for local development |
| **Apps covered** | `accounts` (users, login), `library` (books, home, search), `access` (subscriptions, researcher access) |
| **Status** | Library examples (sections 4.4, 4.6, 4.7) were copied from the running server with the sample data of `python manage.py seed_library`. |

This document is the agreement between the backend and the Flutter app. If the code and this document ever disagree, fix whichever is wrong and add a line to the **Changelog** at the bottom.

Sections 6 and 7 list what is **not built yet** and what the team **still has to decide**. Read them before relying on a shape that may change.

---

## 1. Conventions

### 1.1 Base URL

| Where the Flutter app runs | Base URL |
|---|---|
| Android emulator | `http://10.0.2.2:8000` |
| iOS simulator / Windows desktop | `http://127.0.0.1:8000` |
| Flutter web (Chrome) | `http://127.0.0.1:8000`, and the app itself must run on port `5000` (the only web origins the server allows are `http://localhost:5000` and `http://127.0.0.1:5000`) |
| Real phone | `http://<computer-LAN-IP>:8000` (server started with `runserver 0.0.0.0:8000`) |

Keep the base URL in one constant in the Flutter code.

### 1.2 Request and response format

- Bodies are JSON. Send `Content-Type: application/json` on every POST/PATCH.
- Paths end with a trailing slash (`/api/home/`).

### 1.3 Authentication

1. Log in (`POST /api/auth/login/`) to receive an `access` token and a `refresh` token.
2. Send the access token on protected requests:

   ```
   Authorization: Bearer <access>
   ```
3. **Access token lifetime: 60 minutes. Refresh token lifetime: 1 day.** When the access token expires the server answers `401`; call `POST /api/auth/token/refresh/` for a new pair.
4. **Who needs a token:**

   | Endpoint group | Token |
   |---|---|
   | Register, login, refresh | Not needed |
   | Home, categories, resources list and details, subscription plans | **Not needed** (guests allowed) |
   | Logout, profile, admin user list | Required |
   | `/api/subscriptions/me/`, `/api/researcher-access/me/` | Required |

5. **Important:** if a request carries an invalid or expired token, the server answers `401` **even on the public endpoints**. A logged-out app must send **no** `Authorization` header at all.
6. A guest who sends no token is treated as a guest. A logged-in user gets the same endpoints, but may see and do more (sections 4 and 5).

### 1.4 Roles, subscriptions and researcher access

- Roles are only `ADMIN` (مدیر سیستم), `LIBRARIAN` (کتابدار) and `MEMBER` (کاربر عادی). A Django superuser counts as `ADMIN`. New registrations are always `MEMBER`.
- **Subscriber** and **researcher** are **not roles.** They are separate records (a subscription, a researcher access) that a `MEMBER` can have. They never change the role, and when they end the role stays the same.
- Subscriptions and researcher access are granted by an admin in the Django admin site. There is no purchase or request API yet.

### 1.5 Error shapes

Always check the HTTP status code first, then the shape.

| Shape | Example | When |
|---|---|---|
| Message | `{"detail": "Authentication credentials were not provided."}` | Missing token, no permission, not found, wrong method, logout errors |
| Token error | `{"detail": "...", "code": "token_not_valid", "messages": [...]}` | Invalid / expired / blacklisted token (`messages` appears only for bad access tokens) |
| Field errors (lists) | `{"username": ["A user with that username already exists."]}` | Validation errors on register, profile, login. Each value is a **list** of texts. |
| Parameter errors (texts) | `{"file_type": "Allowed values: pdf, epub."}` | Bad query parameters on `/api/resources/`. Each value is **one text**, and several problems arrive together. |

> Error texts can be English (Django defaults) or Persian (custom messages). Do not match on the text; match on the status code and the field name.

### 1.6 HTTP status codes used

| Code | Meaning in this API |
|---|---|
| 200 | Success |
| 201 | Created (register) |
| 205 | Success with no content to show (logout) — treat as success |
| 400 | Invalid input (validation errors, bad query parameters) |
| 401 | Missing, invalid, expired or blacklisted token, or wrong login credentials |
| 403 | Logged in but not allowed (wrong role) |
| 404 | Not found, **or a book the user is not allowed to see** (section 4.1), or a page number out of range |
| 405 | Method not allowed (e.g. POST to a GET-only endpoint) |
| 500 | Unexpected server error |

---

## 2. Endpoint index

| # | Method | Path | Token | Area |
|---|---|---|---|---|
| 1 | POST | `/api/auth/register/` | No | Accounts |
| 2 | POST | `/api/auth/login/` | No | Accounts |
| 3 | POST | `/api/auth/token/refresh/` | No (refresh token in body) | Accounts |
| 4 | POST | `/api/auth/logout/` | Yes | Accounts |
| 5 | GET / PATCH | `/api/auth/profile/` | Yes | Accounts |
| 6 | GET | `/api/auth/admin/users/` | Yes, ADMIN only | Accounts |
| 7 | GET | `/api/home/` | No | Library |
| 8 | GET | `/api/categories/` | No | Library |
| 9 | GET | `/api/resources/` | No | Library |
| 10 | GET | `/api/resources/<id>/` | No | Library |
| 11 | GET | `/api/resources/<id>/cover/` | No | Library |
| 12 | GET | `/api/subscription-plans/` | No | Access |
| 13 | GET | `/api/subscriptions/me/` | Yes | Access |
| 14 | GET | `/api/researcher-access/me/` | Yes | Access |
| 15 | GET | `/api/languages/` | No | Library |

**Librarian and admin panel (`/api/panel/...`)** is documented in separate files in `docs/api/`: `book_form.md` (add and edit a book, cover), `file_management.md` (book files, upload rules), `categories.md`, `authors_publishers.md`, `change_requests.md`, `librarian_profile.md`, and `resource_list.md` (short summary of 4.6 and 4.7). They are written by Backend B and are not repeated here. Panel endpoints need a LIBRARIAN or ADMIN token.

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

### 4.1 Who can SEE a book

"See" means the book appears in lists and search, and its details page opens. It is decided by two fields of the book, and the user's researcher access:

| Book | Guest | Member / subscriber | Researcher |
|---|---|---|---|
| Published, visibility `public` | Sees it | Sees it | Sees it |
| Published, visibility `researcher` | **Does not see it** | **Does not see it** | Sees it |
| Draft or archived | No | No | No |

- **A subscription never shows research books.** Only researcher access does.
- A book the user may not see behaves exactly like a book that does not exist: lists leave it out, `count` does not include it, and its details URL returns `404` with the same body as an unknown id. Its existence is not revealed.
- **`access_type` does not hide anything.** Every user sees every visible book, even if reading it needs a subscription. `access_type` only decides what the user may *do* with the file (section 4.2).
- A category that contains books but none of them visible to the user is left out of the category lists (so a research-only category is not revealed). A category with no books at all is still listed.
- Lists are sorted **newest first** unless `ordering` says otherwise.

### 4.2 Who can READ or DOWNLOAD a book

Seeing a book and opening its file are separate. The details response (4.6) tells the app what to do with the **Read** and **Download** buttons.

| Book's `access_type` | Guest | Logged-in member | Subscriber |
|---|---|---|---|
| `public` | Allowed | Allowed | Allowed |
| `registered` | `login_required` | Allowed | Allowed |
| `subscription` | `login_required` | `subscription_required` | Allowed **only if** the active plan has that feature (read / download) **and** covers the book |
| `restricted` (old value, being removed) | Treated like `subscription` | | |

- Read and download are checked **independently**. A "basic" plan can allow reading but not downloading.
- A subscription counts only while it is **active right now**: status `ACTIVE`, between its start and end dates, and its plan switched on. A cancelled, pending or expired subscription gives nothing, and the change is visible on the next request.
- Having researcher access does not give read or download rights by itself. It only lets the user *see* research books; reading then follows the table above.
- A disabled account gets no subscription or researcher rights.

The two reason codes the app should handle:

| Reason | Suggested button |
|---|---|
| `login_required` | "Log in" |
| `subscription_required` | "Upgrade subscription" |

(For Sprint 3 the Read and Download buttons are display only; the reader and download endpoints come later.)

### 4.3 Item shapes

**Book card** (used in `home` and in the list)

| Field | Type | Notes |
|---|---|---|
| `id` | integer | |
| `title` | string | |
| `authors` | string | All author names joined with "،". May be empty (`""`). Kept for display; use `author_list` for ids. |
| `author_list` | list | `[{"id": 10, "name": "نظامی گنجوی"}]`, may be empty |
| `publisher` | string or `null` | The publisher **name** |
| `category` | string or `null` | The **first** category's name (kept for old screens) |
| `categories` | list | All categories: `[{"id", "name", "color"}]`, may be empty |
| `language` | string | May be empty, e.g. `"fa"` |
| `access_type` | string | `public`, `registered`, `subscription` (or the old `restricted`), or `""` |
| `file_type` | string | `pdf`, `epub`, or empty (`""`) |
| `publication_year` | integer or `null` | The year **as entered**, in `publication_calendar` |
| `publication_calendar` | string | `gregorian`, `jalali`, or `""` when there is no year |
| `cover_url` | string or `null` | A **path** such as `/api/resources/13/cover/`. Put the server address in front of it. `null` = no cover. |
| `summary` | string | Short text for the card, may be empty (at most 1000 characters) |

**Category**

| Field | Type | Notes |
|---|---|---|
| `id` | integer | |
| `name` | string | |
| `color` | string | HEX code such as `#B6C79E`. Always present. |

> In Flutter, make every optional field tolerant of empty or null values (`authors`, `category`, `publisher`, `language`, `file_type`, `publication_year`, `cover_url`, `summary`).

---

### 4.4 Home screen — `GET /api/home/`

Everything the home screen needs in one call. No parameters, no token needed.

**Success — 200 OK** (lists shortened to one item here)

```json
{
  "categories": [
    { "id": 1, "name": "ادبیات", "color": "#B6C79E" }
  ],
  "featured": [
    { "id": 14, "title": "دیوان حافظ", "authors": "حافظ",
      "author_list": [ { "id": 11, "name": "حافظ" } ],
      "publisher": "نشر نمونه سه",
      "category": "ادبیات",
      "categories": [ { "id": 1, "name": "ادبیات", "color": "#B6C79E" },
                      { "id": 4, "name": "عاشقانه", "color": "#D99AA6" } ],
      "language": "fa", "access_type": "public", "file_type": "epub",
      "publication_year": 1402, "publication_calendar": "jalali",
      "cover_url": "/api/resources/14/cover/",
      "summary": "مجموعه غزل‌های حافظ شیرازی." }
  ],
  "latest": [ { "...": "same card shape as in featured" } ]
}
```

| Key | Content |
|---|---|
| `categories` | Categories visible to this user (4.1), alphabetical |
| `featured` | Up to 10 visible books marked featured, newest first (book card, 4.3) |
| `latest` | Up to 10 newest visible books (book card, 4.3) |

**Empty state:** with no data the reply is `200` with `{"categories": [], "featured": [], "latest": []}`. It is not an error.

**Errors:** 401 (invalid or expired token sent), 405 (non-GET).

---

### 4.5 Categories — `GET /api/categories/`

A plain list, no paging, alphabetical, filtered by 4.1. No token needed.

```json
[
  { "id": 1, "name": "ادبیات", "color": "#B6C79E" },
  { "id": 2, "name": "تاریخ", "color": "#E8C4A0" }
]
```

Empty database: `[]`. **Errors:** 401 (bad token).

---

### 4.6 Resources list and search — `GET /api/resources/`

Paginated list of visible books. The same endpoint does basic search, filters, sorting and advanced search: add parameters. No token needed. Each result is a **book card** (4.3).

**Query parameters (all optional)**

| Parameter | Example | Meaning |
|---|---|---|
| `search` | `search=نرم افزار` | **Basic search** in the title |
| `title` | `title=بوف` | Advanced: title |
| `author` | `author=هدایت` | Advanced: authors |
| `publisher` | `publisher=نشر نمونه` | Advanced: publisher name |
| `keywords` | `keywords=رمان` | Advanced: keywords |
| `description` | `description=کوتاه` | Advanced: description |
| `category` | `category=1,3` | Category id(s). A book matches if it has **any** of them. |
| `language` | `language=fa,en` | Language code(s), not case sensitive |
| `file_type` | `file_type=pdf` | `pdf` and/or `epub` |
| `access_type` | `access_type=public,registered` | One or more access types |
| `year_from`, `year_to` | `year_from=1390&year_to=1400&calendar=jalali` | Publication year range, both ends included. Either end may be left out. `calendar` (`gregorian` or `jalali`) is **required** with a year. Books with no year never match a year filter. |
| `ordering` | `ordering=relevance` | `newest` (default), `oldest`, `title`, `-title`, `year` (oldest publication first), `-year` (newest publication first), `relevance` |
| `page` | `page=2` | Page number, default 1 |
| `page_size` | `page_size=10` | Items per page, default 20, maximum 50 |

**How parameters combine**

- Different parameters are combined with **AND** (`language=fa&file_type=pdf` = Persian **and** PDF).
- Several values inside one parameter are combined with **OR** (`category=1,3` = category 1 **or** 3).
- Text parameters (`search`, `title`, `author`, `publisher`, `keywords`, `description`): **every word** you type must appear, in any order. A blank value is ignored. At most 100 characters.
- Text matching is forgiving for Persian: Arabic `ي` / `ك` equal Persian `ی` / `ک`, `آ` equals `ا`, diacritics and tatweel are ignored, and a half-space (`نرم‌افزار`) equals a normal space. Latin letters are not case sensitive.
- `search` looks at the **title only**. Use `author`, `publisher` and the other parameters for the rest.
- `ordering=title` follows the real Persian alphabet (Latin and digits first). Books with the same title keep a stable order, also across pages.
- `ordering=year` / `-year` compares years across calendars (a Jalali year is converted to the Gregorian year in which it starts, 1400 = 2021). Books with no year come **last** in both directions.
- `ordering=relevance` puts the best match first: a title equal to the typed words, then a title starting with them, then matches in author, publisher, keywords and description. Ties: newest first. With no text parameter it behaves like `newest`.
- Year range limits: Gregorian 1000 up to the current year; Jalali 379 up to the current year minus 621. `year_from` must not be after `year_to`.
- Hidden books (4.1) are never matched, never counted, and never revealed by any filter.

**Success — 200 OK** (`?author=نظامی&ordering=relevance&page_size=1`)

```json
{
  "count": 3,
  "next": "http://127.0.0.1:8000/api/resources/?author=%D9%86%D8%B8%D8%A7%D9%85%DB%8C&ordering=relevance&page=2&page_size=1",
  "previous": null,
  "results": [
    { "id": 13, "title": "هفت پیکر", "authors": "نظامی گنجوی",
      "author_list": [ { "id": 10, "name": "نظامی گنجوی" } ],
      "publisher": "نشر نمونه دو",
      "category": "ادبیات",
      "categories": [ { "id": 1, "name": "ادبیات", "color": "#B6C79E" },
                      { "id": 5, "name": "فانتزی", "color": "#A99BCB" } ],
      "language": "fa", "access_type": "public", "file_type": "pdf",
      "publication_year": 1395, "publication_calendar": "jalali",
      "cover_url": "/api/resources/13/cover/",
      "summary": "منظومه‌ای شامل هفت داستان که در هفت گنبد با رنگ‌های گوناگون روایت می‌شود." }
  ]
}
```

| Field | Meaning |
|---|---|
| `count` | Total visible books matching all parameters (all pages) |
| `next` / `previous` | Full URL of the next / previous page, or `null` |
| `results` | The books on this page |

**Edge cases and errors**

| Situation | Response |
|---|---|
| Nothing matches, or no books | `200`, `{"count": 0, "next": null, "previous": null, "results": []}` |
| `category` id that does not exist | `200` with empty `results` |
| `page` beyond the last page | `404` `{"detail": "Invalid page."}` |
| Invalid parameters | `400`, one text per problem parameter, all at once (example below) |
| Invalid or expired token sent | `401` |

```json
{
  "category": "Category must be a number (or a comma separated list of numbers).",
  "year_to": "Must not be before year_from.",
  "ordering": "Allowed values: newest, oldest, title, -title, year, -year, relevance."
}
```

Other messages: a text parameter over 100 characters gives `{"search": "At most 100 characters."}`; a year without `calendar` gives `{"calendar": "Required with a year: gregorian, jalali."}`; a year outside the limits gives `{"year_from": "Must be between 1000 and 2026."}`; a year that is not a number gives `{"year_to": "Must be a year."}`. An empty `category`, `language`, `file_type` or `access_type` is also a `400`.

---

### 4.7 Book details — `GET /api/resources/<id>/`

One book, with everything the details page needs. No token needed; the answer depends on who is asking.

**Success — 200 OK** (a guest asking about a free book)

```json
{
  "id": 11,
  "title": "لیلی و مجنون",
  "authors": "نظامی گنجوی",
  "author_list": [ { "id": 10, "name": "نظامی گنجوی" } ],
  "publisher": "نشر نمونه سه",
  "category": "ادبیات",
  "category_id": 1,
  "categories": [ { "id": 1, "name": "ادبیات", "color": "#B6C79E" },
                  { "id": 4, "name": "عاشقانه", "color": "#D99AA6" } ],
  "language": "fa",
  "description": "یکی از پنج گنج نظامی گنجوی؛ داستان عشق قیس و لیلی به نظم فارسی.",
  "keywords": ["عشق", "شعر", "منظومه"],
  "file_type": "epub",
  "summary": "منظومه عاشقانه نظامی بر پایه داستان لیلی و مجنون.",
  "isbn": "9786009900060",
  "edition": "چاپ اول (نمونه)",
  "publication_year": 1396,
  "publication_calendar": "jalali",
  "cover_url": "/api/resources/11/cover/",
  "access_type": "public",
  "visibility": "public",
  "created_at": "2026-12-28T22:09:09.155248Z",
  "can_read": true,
  "can_read_reason": null,
  "can_download": true,
  "can_download_reason": null
}
```

The details have all the fields of the book card (4.3) and these:

| Field | Notes |
|---|---|
| `category_id` | Id of the first category, or `null`. Prefer `categories`. |
| `keywords` | A list of words (may be empty) |
| `description` | May be empty (`""`) |
| `isbn` | Digits only, no hyphens (ISBN-10 or ISBN-13), or `""` |
| `edition` | Free text, e.g. `"چاپ دوم"`, or `""` |
| `file_type` | `pdf`, `epub` or `""` |
| `visibility` | `public` or `researcher` |
| `created_at` | ISO date-time |
| `can_read`, `can_download` | `true` / `false` for **this** user (rules in 4.2) |
| `can_read_reason`, `can_download_reason` | `null` when allowed; otherwise `login_required` or `subscription_required` |

A `registered` or `subscription` book for a guest has `can_read: false` and `can_read_reason: "login_required"`.

**Errors**

| Status | Body | Cause |
|---|---|---|
| 404 | `{"detail": "No Resource matches the given query."}` | Unknown id, **or** draft / archived, **or** a research book the user may not see. All three look identical. |
| 401 | | Invalid or expired token sent |

A non-numeric id (`/api/resources/abc/`) is also `404`.

---

### 4.8 Cover image — `GET /api/resources/<id>/cover/`

The picture named by `cover_url`. No token needed. Success: `200` with the image (`image/png`, `image/jpeg` or `image/webp`). A book the user may not see, a missing book and a book without a cover all give `404`. In Flutter, show a placeholder when `cover_url` is `null` or the request fails. (Librarians upload covers through the panel API, see `docs/api/book_form.md`.)

---

### 4.9 Languages — `GET /api/languages/`

The languages that the books in the library use, for the language filter of the resources screen. No parameters, no token needed.

```json
["fa"]
```

(With sample data from `seed_library` every book is Persian, so the list has only `fa`. Real data may give for example `["ar", "en", "fa"]`.)

- A plain list of codes, **alphabetical**, in lower case: the same form `?language=` expects (4.6), so a code from this list can be sent back unchanged.
- Built from the database on every request: empty values and duplicates are left out, and a language of a newly added book appears by itself.
- Only books the user may **see** (4.1) count. A language used only by drafts, archived books or research books the user cannot see is not listed.
- No books (or none with a language): `200` and `[]`.
- **Errors:** 401 (invalid or expired token sent), 405 (non-GET).

---

## 5. Subscriptions and researcher access

### 5.1 Plans — `GET /api/subscription-plans/`

The active plans and what each allows. Public, no paging.

```json
[
  { "id": 2, "name": "ویژه", "description": "مطالعه و دانلود", "duration_days": 90,
    "can_read": true, "can_download": true, "covers_all_resources": true },
  { "id": 1, "name": "پایه", "description": "مطالعه آنلاین", "duration_days": 30,
    "can_read": true, "can_download": false, "covers_all_resources": true }
]
```

`covers_all_resources` is `false` when a plan covers only certain books; the list of those books is not exposed by this endpoint.

### 5.2 My subscription — `GET /api/subscriptions/me/`

**Headers:** `Authorization: Bearer <access>`

`subscription` is the active subscription if there is one; otherwise the most recent one (so the app can say "expired on ..."); otherwise `null`.

```json
{
  "is_active": true,
  "subscription": {
    "id": 1,
    "plan": { "id": 1, "name": "پایه", "description": "مطالعه آنلاین", "duration_days": 30,
              "can_read": true, "can_download": false, "covers_all_resources": true },
    "start_date": "2026-12-17T22:20:46.504566Z",
    "end_date": "2027-01-16T22:20:46.504566Z",
    "status": "ACTIVE",
    "effective_status": "active",
    "is_active": true
  }
}
```

| Field | Notes |
|---|---|
| `status` | What is stored: `PENDING`, `ACTIVE`, `EXPIRED`, `CANCELLED` |
| `effective_status` | What counts **right now**: `pending`, `active`, `expired`, `cancelled`. **Use this one.** A stored `ACTIVE` whose end date has passed shows as `expired`. |
| `is_active` (top level) | `true` only if the user has a working subscription now |

No subscription: `{"is_active": false, "subscription": null}`. **Errors:** 401.

### 5.3 My researcher access — `GET /api/researcher-access/me/`

**Headers:** `Authorization: Bearer <access>`. Same idea as 5.2.

```json
{
  "is_active": true,
  "access": {
    "id": 1,
    "start_date": "2026-12-17T22:20:46.506909Z",
    "end_date": "2027-12-17T22:20:45.697299Z",
    "status": "ACTIVE",
    "effective_status": "active",
    "is_active": true
  }
}
```

`status` is `ACTIVE`, `EXPIRED` or `REVOKED`; `effective_status` is `pending`, `active`, `expired` or `revoked`. No access: `{"is_active": false, "access": null}`. **Errors:** 401.

---

## 6. Not built yet (shapes may change)

| Item | What will change |
|---|---|
| Read and download endpoints | `GET /api/resources/<id>/read/` and `/download/`, with their own permission checks. The Read and Download buttons are display only until then. (A librarian can already download the current file through the panel, see `docs/api/file_management.md`.) |
| Admin APIs for subscriptions and researcher access | Granting and cancelling is done in the Django admin site for now. |
| One search box over title, author and keywords | `search` looks at the title only. Not decided. |

The librarian panel, category / author / publisher requests and change requests are built; see the files named under the endpoint index.

---

## 7. Known differences and open decisions

The contract above describes **how the code behaves today**. The team still has to decide the following.

**Differences from the Sprint 2 planning document**

1. **Error format.** The planning document showed `{"success": false, "message": ..., "errors": {...}}`. The real API uses the shapes in section 1.5.
2. **Token lifetimes.** The planning document says access 30 min / refresh 7 days. The code uses **60 min / 1 day**.
3. **Duplicate username.** The planning document suggested `409`. The code returns `400` with `{"username": [...]}`.
4. **Login and register replies.** The planning document showed a `message` and a `user` object. The real replies are in section 3.
5. **Login by email.** Not supported; username only.
6. **Registration checks.** Passwords: only the 8-character minimum is enforced. Email addresses must be unique (ignoring upper/lower case) when one is given; an empty email is allowed.
7. **Refresh rotation.** After a refresh the old refresh token is not cancelled.

**Open product decisions (Sprint 3)**

8. **Free books and guests.** The code lets everybody (even guests) read and download a book whose `access_type` is `public`. The access matrix in the Sprint 3 report can also be read as "a guest may only *see* a public book, not read it". If the team means the second, one line in the access service changes.
9. **Researcher and subscription.** Researcher access lets a user *see* research books; reading or downloading them still follows `access_type` and the subscription plan. The team has not decided whether researcher access alone should be enough.
10. **`restricted` access type.** It still exists in the database but has no meaning in the new design, so it is treated like `subscription`. The plan is to remove it.
11. **Admins and research books.** An admin sees research books only if they also have researcher access.
12. **Hidden categories.** Categories whose books are all invisible to the user are hidden (4.1). Tell us if the app wants all categories always.
13. **Subscription rules.** A user cannot have two overlapping active subscriptions. Renewing a running subscription extends its end date; renewing an ended or cancelled one creates a new subscription starting now.
14. **`category` and `authors` stay for old screens.** Books now have several categories and authors. `category` / `category_id` show only the first category and `authors` is a joined text. New screens should use `categories` and `author_list`.
15. **Year across calendars.** A Jalali year is stored as entered, and a Gregorian copy (Jalali + 621) is used only for filtering and sorting. Books without a year come last when sorting by year.
16. **Covers need a request.** `cover_url` is a path to a protected endpoint, not a public file link (4.8).

---

## 8. Template for adding a new endpoint

Copy this block, fill it in, and add a row to the index in section 2.

````markdown
### X.Y Name — `METHOD /api/path/`

One sentence: what it does and who may call it.

**Headers:** `Authorization: Bearer <access>` (or "none")

**Request body / query parameters**

| Field | Type | Required | Rules |
|---|---|---|---|
| | | | |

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

## 9. Changelog

| Date | Version | Change |
|---|---|---|
| 2026-12-09 | 0.1 | First version: accounts endpoints and the first library endpoints. |
| 2026-12-18 | 0.2 | Library endpoints are open to guests. Added category `color`, book `access_type` and `file_type`, book details, search, filters and sorting, subscription plans, "my subscription" and "my researcher access". Documented visibility and read/download rules. Added the "not built yet" and "open decisions" sections. |
| 2026-12-20 | 0.2.1 | Login contract reviewed against the running API (BF-03): added blank-field and 405 errors and notes for the Flutter app. Registration: added duplicate-email error and the English password message (BF-01). Logout: documented token ownership behaviour (BF-08). |
| 2026-12-22 | 0.3 | Merged the Sprint 2 bug-fix updates (accounts: BF-01, BF-03, BF-08) with the Sprint 3 library and access sections. |
| 2026-12-29 | 0.4 | Book cards and details now carry `author_list`, `publisher`, `categories`, `summary`, publication year and calendar, `cover_url`; details also `isbn` and `edition`. New list parameters `publisher`, `year_from`, `year_to`, `calendar` and new `ordering` values `year`, `-year`, `relevance`; year range checks. Added the cover endpoint (4.8). Sections 6 and 7 updated; panel documents listed under the endpoint index. |
| 2026-12-30 | 0.5 | Added `GET /api/languages/` (4.9). Confirmed with tests that the list filters combine as described in 4.6 (AND between parameters, OR inside one, year range in the chosen calendar, `count` and paging follow the filters). |
