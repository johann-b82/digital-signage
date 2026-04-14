# Sync Protocol

All calls are HTTP. Slaves authenticate with a long-lived bearer token obtained via pairing.

## Pairing (one-time)

```
POST /api/devices/pair
{ "pairing_code": "ABC123" }
→ 200 { "device_id": 3, "token": "<bearer>" }
```

The slave persists the token on disk (`<data_dir>/token`) and never sends the pairing code again.

## Manifest poll

```
GET /api/sync/manifest?since=<etag>
Authorization: Bearer <token>
```

- `200 { etag, playlist_id, items[], media[] }` — manifest changed.
- `304` — no change; slave keeps current playlist.

`etag` is a sha256 over `(playlist.updated_at, items ordered by position)` truncated to 16 chars.

`media[]` entries include `{ id, sha256, mime, size, url }`. The `url` is a
pre-resolved absolute path the slave can GET with its bearer token.

## Media download

```
GET /api/sync/media/<sha256>
Authorization: Bearer <token>
```

Slaves stream to a temp file under their cache dir, verify sha256, then atomic-rename to `<cache>/<sha256>`. Only after **all** media in the new manifest are present locally does the slave swap its active playlist.

## Heartbeat

```
POST /api/devices/heartbeat
Authorization: Bearer <token>
{ "current_media_id": 42 }
```

Fire-and-forget; errors are ignored (offline-first).

## Offline semantics

- Slave boots → loads `<data>/state.json` (last etag + manifest) → starts player immediately from cache. Never blocks on network.
- Fetch errors (DNS, TCP, 5xx) are logged and retried on the next tick.
- A manifest whose media cannot be fully downloaded is discarded until the next successful sync.
