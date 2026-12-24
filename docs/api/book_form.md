# Add book form API (BK-01 to BK-07)

## Create / edit (librarian or admin)
`POST /api/panel/resources/`, `PATCH /api/panel/resources/<id>/`

| Field | Rule |
|---|---|
| summary | optional, at most 1000 characters |
| isbn | optional, valid ISBN-10 or ISBN-13; hyphens are removed |
| edition | optional text |
| publication_year + publication_calendar | sent together; `gregorian` or `jalali` |

## Publication year
The entered year and calendar are stored as typed. For filtering and sorting a
Gregorian copy is kept: jalali year + 621 (the year in which it starts).

Public list: `?year_from=1390&year_to=1400&calendar=jalali`,
`?ordering=year|-year`.

## Cover
- `PUT /api/panel/resources/<id>/cover/` multipart field `cover`
  (JPEG, PNG, WEBP, at most 2 MB and 4000 px per side)
- `GET` / `DELETE` on the same URL
- `GET /api/resources/<id>/cover/` for readers (404 if the book is hidden)