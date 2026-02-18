"""
Image pre-processing pipeline for document images.
Handles PDF/JPG/PNG from WhatsApp photos, email scans, etc.
"""
import io
import logging
import cv2
import numpy as np
from PIL import Image, ImageEnhance
from pdf2image import convert_from_bytes, convert_from_path

logger = logging.getLogger(__name__)


def load_from_bytes(file_bytes, file_type):
    """Convert raw bytes into list of PIL Images."""
    if file_type in ("pdf",):
        images = convert_from_bytes(file_bytes, dpi=300)
        logger.info(f"Converted PDF to {len(images)} page(s)")
        return images
    else:
        img = Image.open(io.BytesIO(file_bytes))
        return [img]


def load_from_path(filepath):
    """Load a file from disk into list of PIL Images."""
    ext = filepath.rsplit(".", 1)[-1].lower()
    if ext == "pdf":
        images = convert_from_path(filepath, dpi=300)
        logger.info(f"Converted PDF to {len(images)} page(s)")
        return images
    else:
        return [Image.open(filepath)]


def enhance_for_ocr(pil_image):
    """
    Clean up a scanned/photographed document for better OCR.
    Only needed for poor quality images. For clear docs, skip this.
    """
    if pil_image.mode != "RGB":
        pil_image = pil_image.convert("RGB")

    # Increase contrast
    pil_image = ImageEnhance.Contrast(pil_image).enhance(1.5)
    # Increase sharpness
    pil_image = ImageEnhance.Sharpness(pil_image).enhance(2.0)

    # Convert to OpenCV for advanced processing
    cv_img = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)

    # Denoise
    denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)

    # Adaptive threshold for uneven lighting (common in phone photos)
    thresh = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )
    return Image.fromarray(thresh)


def prepare_for_claude(pil_image, max_size=1568):
    """
    Prepare an image for Claude Vision API.
    Claude accepts images up to 1568px on the long side.
    Returns a clean RGB PIL Image.
    """
    if pil_image.mode != "RGB":
        pil_image = pil_image.convert("RGB")

    # Resize if too large (maintain aspect ratio)
    w, h = pil_image.size
    if max(w, h) > max_size:
        ratio = max_size / max(w, h)
        new_w = int(w * ratio)
        new_h = int(h * ratio)
        pil_image = pil_image.resize((new_w, new_h), Image.LANCZOS)
        logger.info(f"Resized image from {w}x{h} to {new_w}x{new_h}")

    return pil_image


def preprocess(file_bytes=None, file_type="pdf", filepath=None):
    """
    Full preprocessing pipeline.

    Args:
        file_bytes: Raw file bytes (for API mode)
        file_type: 'pdf', 'jpg', 'png', etc.
        filepath: Path to file on disk (alternative to bytes)

    Returns:
        List of PIL Images ready for Claude Vision
    """
    if file_bytes:
        raw_images = load_from_bytes(file_bytes, file_type)
    elif filepath:
        raw_images = load_from_path(filepath)
    else:
        raise ValueError("Provide either file_bytes or filepath")

    processed = []
    for img in raw_images:
        processed.append(prepare_for_claude(img))

    return processed
