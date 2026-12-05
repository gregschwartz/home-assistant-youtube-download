"""Constants for the YouTube Download integration."""
from typing import Final

DOMAIN: Final = "youtube_download"

# URL the bundled Lovelace card is served from
FRONTEND_URL: Final = f"/{DOMAIN}/youtube-download-card.js"
FRONTEND_FILENAME: Final = "youtube-download-card.js"

# Configuration keys
CONF_PREFERRED_FOLDER: Final = "preferred_folder"
CONF_MAX_DOWNLOAD_MB: Final = "max_download_mb"
CONF_MAX_HISTORY: Final = "max_history"
CONF_INSTAGRAM_FOLDER: Final = "instagram_folder"
CONF_NOTES_URL: Final = "notes_url"

# Defaults
#
# A YouTube URL pre-selects this folder, which is the whole point of the
# setting: meditations arrive far more often than anything else. Matched as a
# relative path first, so a nested folder can be named exactly. Images
# deliberately pre-select nothing.
DEFAULT_PREFERRED_FOLDER: Final = "meditations/morning"
# Relative on purpose: a bare "unsorted" would also match
# art/holidays/Christmas/unsorted, which sorts earlier and would win.
DEFAULT_INSTAGRAM_FOLDER: Final = "art/unsorted"
# Blank turns "Save to notes" off: the notes service is something you run yourself.
DEFAULT_NOTES_URL: Final = ""
DEFAULT_MAX_DOWNLOAD_MB: Final = 500
DEFAULT_MAX_HISTORY: Final = 20

# Destinations that exist for other tools' housekeeping, not for filing a
# download. Matched against the folder's relative path (case-insensitive);
# excluding a folder also excludes everything below it.
EXCLUDED_MEDIA_FOLDERS: Final = frozenset(
    {
        "art/_edit",
        "art/_errors",
        "art/_junk",
        "sounds/temp",
    }
)

# Job states
STATE_DOWNLOADING: Final = "downloading"
STATE_COMPLETED: Final = "completed"
STATE_FAILED: Final = "failed"
STATE_CANCELLED: Final = "cancelled"

FINISHED_STATES: Final = (STATE_COMPLETED, STATE_FAILED, STATE_CANCELLED)

# Kinds of URL the card can handle
KIND_YOUTUBE: Final = "youtube"
KIND_IMAGE: Final = "image"
KIND_INSTAGRAM: Final = "instagram"

# Services
SERVICE_DOWNLOAD_URL: Final = "download_url"
SERVICE_CANCEL_JOB: Final = "cancel_job"
SERVICE_LIST_MEDIA_FOLDERS: Final = "list_media_folders"
SERVICE_PREVIEW_URL: Final = "preview_url"
SERVICE_UPDATE_YTDLP: Final = "update_ytdlp"
SERVICE_SAVE_NOTE: Final = "save_note"

# Events
EVENT_DOWNLOAD_COMPLETED: Final = f"{DOMAIN}_download_completed"
EVENT_DOWNLOAD_FAILED: Final = f"{DOMAIN}_download_failed"

# Hosts handled by yt-dlp rather than a plain HTTP download.
YOUTUBE_HOSTS: Final = (
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "www.youtu.be",
)

INSTAGRAM_HOSTS: Final = (
    "instagram.com",
    "www.instagram.com",
    "m.instagram.com",
    "instagr.am",
    "www.instagr.am",
)

# Image content types the downloader accepts, mapped to the extension used when
# the URL itself does not carry a usable one.
IMAGE_EXTENSIONS: Final = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/bmp": ".bmp",
    "image/tiff": ".tiff",
    "image/svg+xml": ".svg",
    "image/heic": ".heic",
    "image/heif": ".heif",
    "image/avif": ".avif",
}

# Extensions recognised straight from the URL, so an image URL that answers a
# HEAD request badly still gets identified.
IMAGE_SUFFIXES: Final = tuple(sorted(set(IMAGE_EXTENSIONS.values()) | {".jpeg"}))
