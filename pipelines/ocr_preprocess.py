"""Image preprocessing for OCR crops — upscale + sharpen for small text.

Improves recognition accuracy on small/blurry Vietnamese text crops
before passing to VietOCR. Keeps RGB colorspace (VietOCR expects RGB).
"""

import cv2
import numpy as np
from PIL import Image, ImageEnhance

# Threshold: crops smaller than this get upscaled
SMALL_CROP_THRESHOLD = 64


def preprocess_crop(pil_img, upscale=2.0):
    """Preprocess a crop image for better OCR recognition.

    Steps:
      1. Upscale small crops (max dim < SMALL_CROP_THRESHOLD)
      2. Sharpen slightly (ImageEnhance — keeps RGB)
      3. Enhance contrast slightly

    VietOCR expects RGB input, so we avoid grayscale conversion.

    Args:
        pil_img: PIL Image (RGB) from crop_bbox.
        upscale: Scale factor for small crops.

    Returns:
        PIL Image (RGB) ready for VietOCR predict.
    """
    w, h = pil_img.size

    # Step 1: Upscale small crops using OpenCV INTER_CUBIC
    if max(h, w) < SMALL_CROP_THRESHOLD:
        img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        img = cv2.resize(
            img,
            None,
            fx=upscale,
            fy=upscale,
            interpolation=cv2.INTER_CUBIC,
        )
        pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

    # Step 2: Sharpen slightly (1.0 = original, >1.0 = sharper)
    pil_img = ImageEnhance.Sharpness(pil_img).enhance(1.5)

    # Step 3: Enhance contrast slightly
    pil_img = ImageEnhance.Contrast(pil_img).enhance(1.2)

    return pil_img
