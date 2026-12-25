# Categories (CAT-01 to CAT-07, CAT-10, CAT-12)

A book can have several categories. Only **approved** categories can be
selected for a book or are shown to readers.

| Method | URL | Who | Purpose |
|---|---|---|---|
| GET | `/api/categories/` | everyone | Approved categories |
| GET | `/api/panel/categories/?status=` | librarian, admin | List with status. A librarian sees approved ones and own requests |
| POST | `/api/panel/categories/` | admin | Create |
| PATCH / DELETE | `/api/panel/categories/<id>/` | admin | Edit; delete only if no books |
| POST | `/api/panel/category-requests/` | librarian | Request `{"name", "color"}` |
| POST | `/api/panel/categories/<id>/approve/` | admin | Approve a pending request |
| POST | `/api/panel/categories/<id>/reject/` | admin | Reject, optional `{"reason"}` |
| PUT | `/api/panel/resources/<id>/category/` | librarian, admin | `{"categories": [1, 2]}` |

- `status`: `approved`, `pending`, `rejected` (see `rejection_reason`).
- Book answers have `categories` (list) and `category` (the first one by name,
  kept for older clients).
- Writing `category` (one id) still works; do not send both.
- `?category=1,2` returns books that have any of these categories.
