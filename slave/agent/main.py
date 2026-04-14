"""Slave agent main loop.

Offline-first: on startup, load the last cached manifest and start playing
immediately. Then in the background, poll the master for changes and swap the
active playlist ONLY when all media is present locally.
"""

import asyncio
import logging
import signal

import httpx

from .config import settings
from .player import Track, make_player
from .sync import (
    cached_path,
    download_media,
    fetch_manifest,
    heartbeat,
    load_state,
    pair_if_needed,
    save_state,
    verify,
)

log = logging.getLogger("signage.slave")


def _tracks_from_manifest(manifest: dict) -> list[Track]:
    media_by_id = {m["id"]: m for m in manifest.get("media", [])}
    tracks: list[Track] = []
    for it in manifest.get("items", []):
        m = media_by_id.get(it["media_id"])
        if not m:
            continue
        tracks.append(
            Track(
                path=cached_path(m["sha256"]),
                duration_s=float(it["duration_s"]),
                mime=m["mime"],
                media_id=m["id"],
            )
        )
    return tracks


async def _ensure_media(client: httpx.AsyncClient, token: str, manifest: dict) -> bool:
    ok = True
    for m in manifest.get("media", []):
        sha = m["sha256"]
        if verify(cached_path(sha), sha):
            continue
        try:
            log.info("Downloading %s (%s)", m["sha256"][:8], m.get("size"))
            await download_media(client, token, sha, m["url"])
        except Exception as e:
            log.error("Failed to download %s: %s", sha, e)
            ok = False
    return ok


async def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    player = make_player()
    state = load_state()

    # Offline-first: play last known manifest immediately.
    if state.get("manifest"):
        tracks = _tracks_from_manifest(state["manifest"])
        tracks = [t for t in tracks if t.path.exists()]
        if tracks:
            log.info("Loading cached playlist: %d tracks", len(tracks))
            player.set_playlist(tracks)

    stop = asyncio.Event()

    def _handle_sig(*_: object) -> None:
        stop.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            asyncio.get_running_loop().add_signal_handler(sig, _handle_sig)
        except NotImplementedError:
            pass  # Windows

    async with httpx.AsyncClient(timeout=30.0) as client:
        token: str | None = None
        while not stop.is_set():
            try:
                if token is None:
                    token = await pair_if_needed(client)

                manifest = await fetch_manifest(client, token, state.get("etag"))
                if manifest is not None:
                    log.info("New manifest etag=%s items=%d", manifest["etag"], len(manifest["items"]))
                    if await _ensure_media(client, token, manifest):
                        tracks = _tracks_from_manifest(manifest)
                        player.set_playlist(tracks)
                        state = {"etag": manifest["etag"], "manifest": manifest}
                        save_state(state)
                    else:
                        log.warning("Some media missing; keeping current playlist")

                await heartbeat(client, token, player.current_media_id())
            except httpx.HTTPError as e:
                log.warning("Sync error (will retry): %s", e)
            except Exception as e:
                log.exception("Unexpected error: %s", e)

            player.tick()
            try:
                await asyncio.wait_for(stop.wait(), timeout=settings.poll_interval_s)
            except asyncio.TimeoutError:
                pass

    player.shutdown()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
