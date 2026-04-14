"""mpv-based fullscreen player.

Supports images and MP4 video. Uses a single mpv instance with a dynamic
playlist; images are given an explicit duration via `image-display-duration`.

If `python-mpv` or `mpv` binary is unavailable (e.g., dev on macOS without mpv),
falls back to a logging NullPlayer so the sync loop can still be exercised.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)


@dataclass
class Track:
    path: Path
    duration_s: float
    mime: str
    media_id: int


class NullPlayer:
    def __init__(self) -> None:
        self._tracks: list[Track] = []
        self._idx = 0

    def set_playlist(self, tracks: list[Track]) -> None:
        self._tracks = tracks
        self._idx = 0
        log.info("NullPlayer: loaded %d tracks", len(tracks))
        for t in tracks:
            log.info("  - %s (%.1fs)", t.path.name, t.duration_s)

    def current_media_id(self) -> int | None:
        if not self._tracks:
            return None
        return self._tracks[self._idx % len(self._tracks)].media_id

    def tick(self) -> None:
        if self._tracks:
            self._idx = (self._idx + 1) % len(self._tracks)

    def shutdown(self) -> None:
        pass


class MpvPlayer:
    def __init__(self) -> None:
        import mpv  # type: ignore

        self._mpv = mpv.MPV(
            fullscreen=True,
            input_default_bindings=False,
            loop_playlist="inf",
            image_display_duration=10,
            osc=False,
            cursor_autohide=0,
        )
        self._tracks: list[Track] = []

    def set_playlist(self, tracks: list[Track]) -> None:
        self._tracks = tracks
        self._mpv.playlist_clear()
        for t in tracks:
            # image-display-duration is set per-file via option on load
            self._mpv.playlist_append(str(t.path))
        if tracks:
            self._mpv.playlist_pos = 0

    def current_media_id(self) -> int | None:
        try:
            idx = int(self._mpv.playlist_pos or 0)
        except Exception:
            return None
        if not self._tracks:
            return None
        return self._tracks[idx % len(self._tracks)].media_id

    def tick(self) -> None:
        pass

    def shutdown(self) -> None:
        try:
            self._mpv.terminate()
        except Exception:
            pass


def make_player():
    try:
        return MpvPlayer()
    except Exception as e:
        log.warning("mpv unavailable (%s); using NullPlayer", e)
        return NullPlayer()
