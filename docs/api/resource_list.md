# Resource list and details (RL-01 to RL-09)

## `GET /api/resources/`
Open to guests. A token is optional.

Answer: `{"count", "next", "previous", "results": [card]}`.

**Card fields:** `id`, `title`, `authors`, `author_list`, `publisher`,
`category`, `categories`, `language`, `access_type`, `file_type`,
`publication_year`, `publication_calendar`, `cover_url`, `summary`.

## Visibility (RL-03, RL-04)
- Only `published` books appear. Drafts and archived books never do.
- `visibility=researcher` books appear only with valid researcher access.
- `access_type` does not hide a book; it controls reading and downloading.

## File type (RL-06)
`file_type` is `pdf`, `epub` or `""` (unknown). Filter: `?file_type=pdf,epub`.

## Pagination (RL-08)
`?page=2&page_size=10`. Default 20, maximum 50.
A page out of range gives `404`.

## Category (RL-09)
`?category=1` or `?category=1,3` (any of them). A value that is not a normal
number gives `400`: `{"category": "..."}`. An unknown id gives an empty list.

## Other parameters
`search`, `title`, `author`, `publisher`, `keywords`, `description`,
`language`, `access_type`, `year_from`, `year_to` (with `calendar`),
`ordering` (`newest`, `oldest`, `title`, `-title`, `year`, `-year`,
`relevance`).

**Relevance (ASB-15):** `?ordering=relevance` with a text parameter puts the best
match first: a whole-title match, then a title that starts with the words, then
matches in the author, publisher, keywords and description (in that order of
weight). Ties: newest first. With no text parameter it is the same as `newest`.

**Year range (ASB-22):** `year_from` / `year_to` must be real years in the given
`calendar` (Gregorian 1000 up to this year; Jalali 379 up to this year minus 621)
and `year_from` must not be after `year_to`. Otherwise `400`, e.g.
`{"year_from": "Must be between 1000 and 2026."}`.

## `GET /api/resources/<id>/` (RL-07)
The card fields and `category_id`, `description`, `keywords`, `isbn`,
`edition`, `visibility`, `created_at`, `can_read`, `can_read_reason`,
`can_download`, `can_download_reason`.
A hidden book and a missing book both give `404`.

## `GET /api/languages/`
Open to guests. A sorted list of lower case language codes used by the books the user can see, e.g. `["ar", "en", "fa"]`. Empty and repeated values are left out; a new language appears by itself. Each code works as `?language=`.
