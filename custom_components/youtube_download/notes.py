"""Hand a link to a notes service, which turns the video into a written note.

The service is separate on purpose: transcribing speech and reading on-screen
text need more machine than Home Assistant usually runs on. All it has to do is
accept ``POST {"url": ..., "ocr": true|false|null}`` and answer with JSON.
"""
from __future__ import annotations

import asyncio
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

# The service only queues the link, so a slow answer means it is not there.
TIMEOUT = aiohttp.ClientTimeout(total=15)


class NotesError(Exception):
    """Raised when the notes service did not take the link."""


async def async_send_to_notes(
    hass: HomeAssistant, endpoint: str, url: str, ocr: bool | None
) -> dict[str, Any]:
    """Queue ``url`` at the notes service and return its answer."""
    session = async_get_clientsession(hass)
    try:
        async with session.post(
            endpoint, json={"url": url, "ocr": ocr}, timeout=TIMEOUT
        ) as response:
            if response.status >= 400:
                raise NotesError(f"The notes service answered {response.status}")
            answer = await response.json(content_type=None)
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
        raise NotesError(f"Could not reach the notes service: {err}") from err
    return answer if isinstance(answer, dict) else {}
