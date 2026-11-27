"""Security helpers: rate limits, an AI budget, upload checks and HTTP headers.

The app can be shared publicly (e.g. a forwarded port), so every visitor
shares the Groq key and the CPU used for OCR. These limits stop one visitor
from exhausting either.
"""

import io
import os
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

# ---------------- rate limits ----------------
# name: (requests allowed, per seconds)
LIMITS = {
    "api": (120, 60),      # any API call, per visitor
    "ai": (15, 60),        # chat + AI lookups, per visitor
    "upload": (10, 60),    # strip scans (OCR is CPU heavy), per visitor
}
AI_BUDGET_PER_HOUR = 300   # all visitors together, protects the Groq key/quota

_lock = threading.Lock()
_hits = defaultdict(deque)          # (bucket, ip) -> request times
_ai_calls = deque()                 # times of AI calls, all visitors


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _allow(key, limit, window):
    now = time.monotonic()
    with _lock:
        q = _hits[key]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        # Drop idle visitors so memory stays bounded.
        if len(_hits) > 10_000:
            for k in [k for k, v in _hits.items() if not v or now - v[-1] > 3600]:
                _hits.pop(k, None)
        return True


def check_rate(request: Request, bucket: str):
    """Raise 429 when this visitor is over the bucket's limit."""
    limit, window = LIMITS[bucket]
    if not _allow((bucket, client_ip(request)), limit, window):
        raise HTTPException(status_code=429, detail="Too many requests. Please wait a minute and try again.")


def check_ai_budget(request: Request) -> bool:
    """True if an AI call may be made now (per visitor and overall)."""
    limit, window = LIMITS["ai"]
    if not _allow(("ai", client_ip(request)), limit, window):
        return False
    now = time.monotonic()
    with _lock:
        while _ai_calls and now - _ai_calls[0] > 3600:
            _ai_calls.popleft()
        if len(_ai_calls) >= AI_BUDGET_PER_HOUR:
            return False
        _ai_calls.append(now)
    return True


# ---------------- uploads ----------------
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000            # about 7300 x 5500; bigger = decompression bomb
ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "BMP": ".bmp", "GIF": ".gif"}


def inspect_image(data: bytes):
    """Return the file suffix for a real, reasonably sized image, else raise ValueError.

    Checks the bytes themselves; the browser's content type and file name
    are not trusted.
    """
    from PIL import Image, UnidentifiedImageError  # only needed where server OCR runs
    try:
        with Image.open(io.BytesIO(data)) as img:
            fmt = img.format
            width, height = img.size
            img.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError, ValueError):
        raise ValueError("That file isn't a readable image. Please upload a JPG or PNG photo.")
    if fmt not in ALLOWED_FORMATS:
        raise ValueError("Please upload a JPG, PNG or WebP photo.")
    if width * height > MAX_PIXELS:
        raise ValueError("That image is too large. Please use a normal phone photo.")
    return ALLOWED_FORMATS[fmt]


# ---------------- HTTP headers ----------------
CSP = "; ".join([
    "default-src 'self'",
    # cdn.jsdelivr.net + wasm: Tesseract.js reads strip photos in the browser.
    "script-src 'self' https://unpkg.com https://cdn.jsdelivr.net 'wasm-unsafe-eval'",
    "worker-src 'self' blob: https://cdn.jsdelivr.net",
    # Inline style attributes are used by the page, Leaflet and Cropper.
    "style-src 'self' 'unsafe-inline' https://unpkg.com https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data: blob: https://server.arcgisonline.com",
    "media-src 'self' blob:",
    # blob: lets Cropper read the user's own photo to fix its rotation.
    "connect-src 'self' blob: https://cdn.jsdelivr.net",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
])

# Which sites may show the app inside a frame. Nobody by default (blocks
# clickjacking); Hugging Face Spaces shows apps framed on huggingface.co,
# so the deployment sets ALLOW_FRAMING_FROM=https://huggingface.co.
_FRAMERS = os.environ.get("ALLOW_FRAMING_FROM", "").split()
CSP += "; frame-ancestors " + (" ".join(["'self'"] + _FRAMERS) if _FRAMERS else "'none'")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(self), geolocation=(self), microphone=(), payment=(), usb=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}
if not _FRAMERS:
    SECURITY_HEADERS["X-Frame-Options"] = "DENY"  # older browsers; CSP covers the rest

# FastAPI's interactive docs load their own scripts from a CDN.
DOCS_PATHS = ("/docs", "/redoc", "/openapi.json")


def add_security_headers(path: str, headers) -> None:
    for name, value in SECURITY_HEADERS.items():
        headers.setdefault(name, value)
    if not path.startswith(DOCS_PATHS):
        headers.setdefault("Content-Security-Policy", CSP)
