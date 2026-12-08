"""Download a photo from a web link (used by the staff "paste photo link" box).

Safety: only http/https, only public internet addresses (no localhost / private networks),
max 5 MB, a timeout, and the bytes must open as a real image with Pillow.
"""
import ipaddress
import socket
import urllib.error
import urllib.request
from io import BytesIO
from urllib.parse import urljoin, urlparse

from PIL import Image

MAX_BYTES = 5 * 1024 * 1024
TIMEOUT = 10
MAX_REDIRECTS = 3
FORMAT_EXT = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


class ImageFetchError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # we follow redirects ourselves so every hop is checked


def _check_public(url):
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ImageFetchError("Please paste a full link starting with http:// or https://")
    try:
        infos = socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80))
    except socket.gaierror:
        raise ImageFetchError("Could not find that website. Check the link.")
    for info in infos:
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise ImageFetchError("That link is not allowed.")


def fetch_image(url):
    """Return (bytes, extension) or raise ImageFetchError with a friendly message."""
    opener = urllib.request.build_opener(_NoRedirect)
    headers = {"User-Agent": "Mozilla/5.0 (CoffeeClub photo import)", "Accept": "image/*"}
    for _ in range(MAX_REDIRECTS + 1):
        _check_public(url)
        try:
            resp = opener.open(urllib.request.Request(url, headers=headers), timeout=TIMEOUT)
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                url = urljoin(url, e.headers["Location"])
                continue
            raise ImageFetchError(f"The website refused the download (error {e.code}). Download the photo and upload it instead.")
        except (urllib.error.URLError, socket.timeout, OSError):
            raise ImageFetchError("Could not download from that link. Try again or upload the photo.")
        with resp:
            data = resp.read(MAX_BYTES + 1)
        break
    else:
        raise ImageFetchError("That link redirects too many times.")
    if len(data) > MAX_BYTES:
        raise ImageFetchError("Image is too large. Maximum size is 5 MB.")
    try:
        img = Image.open(BytesIO(data))
        img.verify()
        fmt = img.format
    except Exception:
        raise ImageFetchError("That link is not a direct picture. Right-click the photo and choose 'Copy image address'.")
    if fmt not in FORMAT_EXT:
        raise ImageFetchError("Only JPG, PNG or WebP pictures are supported.")
    return data, FORMAT_EXT[fmt]
