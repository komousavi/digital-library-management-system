# Authors and publishers (AP-01 to AP-08, AP-12)

## Rules (AP-01)
- Only `name` (at most 200 characters) is required.
- Names must be unique, ignoring letter case, extra spaces, half-spaces and
  Arabic/Persian letters.
- A book can have several authors and at most one publisher. Both are optional.
- `status`: `approved`, `pending`, `rejected`. Only approved items can be selected.
- A librarian's request is `pending`; an admin's request is approved at once.
  A rejected name can be requested again.

## APIs (replace `author` with `publisher` for publishers)
| Method | URL | Who |
|---|---|---|
| GET | `/api/panel/authors/?status=&search=` | librarian (approved and own requests), admin (all) |
| POST | `/api/panel/author-requests/` `{"name"}` | librarian, admin |
| POST | `/api/panel/authors/<id>/approve/` | admin |
| POST | `/api/panel/authors/<id>/reject/` `{"reason"}` | admin |

## Books
- Write `author_ids` (list) and `publisher` (id) in `/api/panel/resources/`.
  Sending the `authors` text is now an error.
- Read: `authors` (text, names joined with `، `), `author_list` `[{id, name}]`,
  `publisher` (name, public APIs).
- In panel APIs `publisher` is the id and `publisher_name` the name.
- Advanced search: `/api/resources/?author=...&publisher=...`.
  Basic search (`?search=`) still looks at titles only.
