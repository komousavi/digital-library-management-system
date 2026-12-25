# Change requests (CR-01 to CR-06, CR-09)

## Rules (CR-01)
- A librarian cannot edit or delete a category, author or publisher directly.
  He or she sends a request; an admin approves or rejects it.
- Only approved items can be changed. One pending request per item.
- Interim rule: an item used by any book cannot be deleted, not even by an
  admin. This is checked on the request, on approval and on direct delete.
- Only a category has a `color`.

## APIs
| Method | URL | Who |
|---|---|---|
| POST | `/api/panel/change-requests/` | librarian, admin |
| GET | `/api/panel/change-requests/?status=&target=&type=` | admin: all, librarian: own |
| POST | `/api/panel/change-requests/<id>/approve/` | admin |
| POST | `/api/panel/change-requests/<id>/reject/` `{"reason"}` | admin |
| PATCH / DELETE | `/api/panel/authors/<id>/`, `publishers/<id>/`, `categories/<id>/` | admin |

Request body:
```json
{"type": "edit", "target": "author", "target_id": 3, "name": "New name"}
```
`type`: `edit`, `delete`. `target`: `category`, `author`, `publisher`.

- The answer has `old_name`, `new_name`, `old_color`, `new_color`, `linked_books`.
- Items in panel lists have `resource_count` (linked books) and
  `pending_change` (`edit`, `delete` or `null`) for the "Pending" badge.
