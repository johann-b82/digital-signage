import hashlib
import json
import tempfile
from pathlib import Path

import httpx

from .config import settings


class SyncError(Exception):
    pass


def _token() -> str:
    if settings.device_token:
        return settings.device_token
    if settings.token_path.exists():
        return settings.token_path.read_text().strip()
    return ""


def save_token(token: str) -> None:
    settings.token_path.write_text(token)


def load_state() -> dict:
    if settings.state_path.exists():
        return json.loads(settings.state_path.read_text())
    return {"etag": None, "manifest": None}


def save_state(state: dict) -> None:
    settings.state_path.write_text(json.dumps(state, indent=2))


def cached_path(sha256: str) -> Path:
    return settings.cache_dir / sha256


def verify(path: Path, sha256: str) -> bool:
    if not path.exists():
        return False
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest() == sha256


async def pair_if_needed(client: httpx.AsyncClient) -> str:
    token = _token()
    if token:
        return token
    if not settings.pairing_code:
        raise SyncError("No device token and no pairing code configured")
    r = await client.post(
        f"{settings.master_url}/api/devices/pair",
        json={"pairing_code": settings.pairing_code},
    )
    r.raise_for_status()
    token = r.json()["token"]
    save_token(token)
    return token


async def fetch_manifest(client: httpx.AsyncClient, token: str, etag: str | None) -> dict | None:
    params = {"since": etag} if etag else {}
    r = await client.get(
        f"{settings.master_url}/api/sync/manifest",
        headers={"Authorization": f"Bearer {token}"},
        params=params,
    )
    if r.status_code == 304:
        return None
    r.raise_for_status()
    return r.json()


async def download_media(client: httpx.AsyncClient, token: str, sha256: str, url: str) -> Path:
    dest = cached_path(sha256)
    if verify(dest, sha256):
        return dest
    tmp = tempfile.NamedTemporaryFile(dir=settings.cache_dir, delete=False)
    try:
        async with client.stream(
            "GET", url, headers={"Authorization": f"Bearer {token}"}, timeout=None
        ) as r:
            r.raise_for_status()
            async for chunk in r.aiter_bytes(1024 * 1024):
                tmp.write(chunk)
        tmp.close()
        Path(tmp.name).rename(dest)
    except Exception:
        Path(tmp.name).unlink(missing_ok=True)
        raise
    if not verify(dest, sha256):
        dest.unlink(missing_ok=True)
        raise SyncError(f"Checksum mismatch for {sha256}")
    return dest


async def heartbeat(client: httpx.AsyncClient, token: str, current_media_id: int | None) -> None:
    try:
        await client.post(
            f"{settings.master_url}/api/devices/heartbeat",
            headers={"Authorization": f"Bearer {token}"},
            json={"current_media_id": current_media_id},
            timeout=5.0,
        )
    except httpx.HTTPError:
        pass  # offline is fine
