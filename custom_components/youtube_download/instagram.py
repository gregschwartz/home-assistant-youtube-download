"""Inspect and download the images of an Instagram post with yt-dlp.

Only yt-dlp's Instagram extractor can read a post anonymously, but its normal
entry point rejects image posts ("No video formats found"), so the extractor is
called directly and the image URLs are read off the thumbnails. The pictures
themselves are then saved by the plain image downloader.
"""
from __future__ import annotations

import logging
import os
import re
import threading
from dataclasses import dataclass
from typing import Any, Callable
from urllib.parse import urlparse

from homeassistant.core import HomeAssistant

from .const import INSTAGRAM_HOSTS
from .images import _remove_quietly, async_download_image
from .youtube import YouTubeError, _ydl

_LOGGER = logging.getLogger(__name__)

# Optionally prefixed by /<username>/ (the form profile pages link to).
_POST_PATH = re.compile(r"^/(?:[\w.]+/)?(?:p|reels?|tv)/([\w-]+)/?$")

LOGIN_MESSAGE = (
    "Instagram would not show that post without a login - it may be private, "
    "deleted, or rate-limited"
)


NO_IMAGES_MESSAGE = "That Instagram post has no images (videos are skipped)"


class InstagramError(Exception):
    """Raised when the post could not be inspected or fetched."""


@dataclass
class InstagramPost:
    """What an Instagram post holds that we can save."""

    url: str
    shortcode: str
    username: str
    caption: str
    images: list[str]
    # Videos are never downloaded, but a notes service can transcribe them, so
    # a video-only post still has to be describable.
    videos: int = 0
    poster: str | None = None


@dataclass
class InstagramResult:
    """Details about a completed Instagram download."""

    paths: list[str]
    bytes_downloaded: int


def _shortcode(url: str) -> str | None:
    """Return the post's shortcode, or None when ``url`` is not a post."""
    try:
        parsed = urlparse((url or "").strip())
    except ValueError:
        return None
    if (parsed.hostname or "").lower() not in INSTAGRAM_HOSTS:
        return None
    match = _POST_PATH.match(parsed.path)
    return match.group(1) if match else None


def is_instagram_url(url: str) -> bool:
    """Return True when ``url`` points at an Instagram post (not a profile)."""
    return _shortcode(url) is not None


def normalize_instagram_url(url: str) -> str:
    """Reduce an Instagram post link to its canonical URL.

    Share links carry tracking (``igsh=``) and ``img_index``; the shortcode is
    all that identifies the post.
    """
    code = _shortcode(url)
    return f"https://www.instagram.com/p/{code}/" if code else url


def post_from_info(info: dict[str, Any] | None, url: str) -> InstagramPost:
    """Read the saveable images out of what yt-dlp's Instagram extractor returns.

    A carousel is a playlist; a single post is the entry itself. Images have no
    formats (videos do) and carry the full-size picture as the last thumbnail.
    A post of only videos comes back with no images rather than an error.
    """
    info = info or {}
    entries = [entry for entry in (info.get("entries") or [info]) if entry]
    images = [
        entry["thumbnails"][-1]["url"]
        for entry in entries
        if not entry.get("formats") and entry.get("thumbnails")
    ]
    videos = [entry for entry in entries if entry.get("formats")]
    if not images and not videos:
        raise InstagramError(NO_IMAGES_MESSAGE)

    return InstagramPost(
        url=url,
        shortcode=_shortcode(url) or "",
        username=info.get("channel") or info.get("uploader") or "",
        caption=info.get("description") or "",
        images=images,
        videos=len(videos),
        poster=next(
            (v["thumbnails"][-1]["url"] for v in videos if v.get("thumbnails")), None
        ),
    )


async def async_fetch_instagram_post(hass: HomeAssistant, url: str) -> InstagramPost:
    """Look the post up and list its images (the URLs are signed and expire)."""
    return await hass.async_add_executor_job(_fetch, url)


def _fetch(url: str) -> InstagramPost:
    """Run the Instagram extractor (blocking; executor only)."""
    try:
        yt_dlp = _ydl()
    except YouTubeError as err:
        raise InstagramError(str(err)) from err

    options = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        # Without this a single-image post raises "There is no video in this post".
        "ignore_no_formats_error": True,
        "logger": _LOGGER,
    }
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            extractor = ydl.get_info_extractor("Instagram")
            extractor.set_downloader(ydl)
            info = extractor.extract(url)
    except Exception as err:  # noqa: BLE001 - yt-dlp raises a wide variety
        # Its message advises command-line cookie flags, which mean nothing here.
        _LOGGER.debug("Instagram extraction of %s failed: %s", url, err)
        raise InstagramError(LOGIN_MESSAGE) from err

    return post_from_info(info, url)


async def async_download_instagram(
    hass: HomeAssistant,
    url: str,
    destination_dir: str,
    *,
    stem: str,
    max_bytes: int,
    progress_callback: Callable[..., None] | None = None,
    cancel_event: threading.Event | None = None,
) -> InstagramResult:
    """Save every image of the post at ``url`` into ``destination_dir``.

    One image is saved as ``stem``; several as ``stem 1``, ``stem 2``, and so
    on. Raises :class:`InstagramError` (or ``ImageError``) on any failure, after
    deleting what this attempt already wrote - the manager retries a failed
    job, and leftovers would turn the retry's files into " (2)" duplicates.
    """
    # Re-read the post: preview URLs are signed and may have expired by now.
    post = await async_fetch_instagram_post(hass, url)
    if not post.images:
        raise InstagramError(NO_IMAGES_MESSAGE)
    count = len(post.images)
    saved: list[str] = []
    total = 0

    try:
        for index, image_url in enumerate(post.images):
            if cancel_event is not None and cancel_event.is_set():
                raise InstagramError("Cancelled")

            def _progress(fraction: float, downloaded: int, _total: int | None) -> None:
                if progress_callback is not None:
                    progress_callback(
                        (index + fraction) / count,
                        total + downloaded,
                        None,
                        f"Image {index + 1} of {count}" if count > 1 else None,
                    )

            result = await async_download_image(
                hass,
                image_url,
                destination_dir,
                stem=stem if count == 1 else f"{stem} {index + 1}",
                max_bytes=max_bytes,
                progress_callback=_progress,
                cancel_event=cancel_event,
            )
            saved.append(result.path)
            total += result.bytes_downloaded
    except BaseException:
        for path in saved:
            await hass.async_add_executor_job(_remove_quietly, path)
        raise

    return InstagramResult(paths=saved, bytes_downloaded=total)
