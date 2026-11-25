import os
import re

import cv2
import easyocr

reader = easyocr.Reader(['en'], gpu=False)

MIN_CONFIDENCE = 0.25
MAX_SIDE = 1600  # downscale huge phone photos; OCR is slow on CPU


def _load(image_path):
    image = cv2.imread(image_path)
    if image is None:
        return None
    h, w = image.shape[:2]
    scale = MAX_SIDE / max(h, w)
    if scale < 1:
        image = cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    elif max(h, w) < 500:
        # Small crops read better when enlarged.
        image = cv2.resize(image, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    return image


def read_lines(image_path):
    """Return the text lines on an image, top to bottom, with confidences."""
    image = _load(image_path)
    if image is None:
        return []

    results = reader.readtext(image)
    lines = []
    for box, text, conf in results:
        text = re.sub(r"\s+", " ", str(text)).strip()
        if conf < MIN_CONFIDENCE or len(text) < 2:
            continue
        top = min(p[1] for p in box)
        left = min(p[0] for p in box)
        lines.append((top, left, text, float(conf)))

    lines.sort(key=lambda item: (round(item[0] / 20), item[1]))
    # Photos can show personal details (e.g. prescriptions): log the text only when debugging.
    if os.environ.get("KHURAKH_DEBUG") == "1":
        print("OCR lines:", [(t, round(c, 2)) for _, _, t, c in lines])
    return [(text, conf) for _, _, text, conf in lines]


def extract_text(image_path):
    """Backward-compatible helper: all recognised text as one string."""
    return " ".join(text for text, _ in read_lines(image_path))
