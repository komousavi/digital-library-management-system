# Book file APIs (LF-05 to LF-16)

All URLs need a librarian or admin token (401 without a token, 403 for other roles).

| Method | URL | Purpose |
|---|---|---|
| GET | `/api/panel/upload-rules/` | Size limit and allowed extensions |
| POST | `/api/panel/resources/<id>/file/` | Upload or replace (multipart, field `file`) |
| GET | `/api/panel/resources/<id>/file/` | Download the current file |
| GET | `/api/panel/resources/<id>/file/versions/` | All versions, newest first |
| POST | `/api/panel/resources/<id>/file/retry/` | Process the newest version again |

## Rules
- Only PDF and EPUB, at most 50 MB (`MAX_BOOK_FILE_BYTES`). The app should read `upload-rules` before uploading.
- The extension must match the real content.
- The same content (SHA-256) is rejected. A similar title or ISBN only adds a `warnings` entry.
- Replacing a file keeps the earlier versions. The current file is the newest **successful** version.
- `status`: `pending`, `processing`, `succeeded`, `failed` (see `error_message`).
- `has_text` is `false` for a scanned book (no OCR).
- Publishing needs a successfully processed file.
- `file_status` in the panel: `no_file`, `registered` (format only) or the status of the newest version.
- `file_type` is set by the upload and cannot be changed by hand afterwards.

## Upload response (201)
```json
{"version": 1, "file_type": "pdf", "size": 1024, "original_name": "book.pdf",
 "status": "succeeded", "error_message": "", "has_text": true,
 "uploaded_by": 2, "uploaded_at": "...", "processed_at": "...", "warnings": []}
```

## Error (400)
```json
{"file": ["Only .pdf and .epub files are allowed."]}
```
