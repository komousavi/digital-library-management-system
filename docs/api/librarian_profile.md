# Librarian profile (LPT-01, LPT-02)

The librarian profile uses the same API as every account.
It is separate from the librarian panel.

`GET /api/auth/profile/` (header `Authorization: Bearer <access>`)

| Shown on the page | Field |
|---|---|
| Name | `first_name`, `last_name` |
| Username | `username` |
| Email | `email` |
| Role | `role` (`LIBRARIAN`) |
| Account status | `is_active` |

- `PATCH` can change `email`, `first_name`, `last_name`, `phone_number`.
- `role`, `username` and `is_active` are read-only.
- An email used by another account gives `400`:
  `{"email": ["A user with this email already exists."]}`
- Without a valid token the answer is `401`.