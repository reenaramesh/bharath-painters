"""Shared validation and normalization for per-line-item inspection & quotation images."""

from io import BytesIO
from uuid import uuid4

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError
from rest_framework.exceptions import ValidationError

MAX_IMAGE_UPLOAD_BYTES = 8 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_EDGE_PX = 1280


def prepare_line_item_image_upload(uploaded_file):
    """Validate format/size, apply EXIF rotation, resize <= 1280px, and re-encode cleanly."""
    if not uploaded_file:
        raise ValidationError({"image": "Select an image file to upload."})
    if getattr(uploaded_file, "size", 0) > MAX_IMAGE_UPLOAD_BYTES:
        raise ValidationError({"image": "Each photo must be 8 MB or smaller."})

    try:
        raw_bytes = uploaded_file.read()
        with Image.open(BytesIO(raw_bytes)) as probe:
            fmt = (probe.format or "").upper()
            if fmt not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError({"image": "Upload a valid JPG, PNG, or WebP photo."})
            probe.verify()

        with Image.open(BytesIO(raw_bytes)) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "L"):
                rgb = Image.new("RGB", img.size, (255, 255, 255))
                if "A" in img.getbands():
                    rgb.paste(img, mask=img.getchannel("A"))
                else:
                    rgb.paste(img)
                img = rgb
            elif img.mode == "L":
                img = img.convert("RGB")
            img.thumbnail((MAX_IMAGE_EDGE_PX, MAX_IMAGE_EDGE_PX), Image.Resampling.LANCZOS)
            out = BytesIO()
            img.save(out, format="JPEG", quality=85, optimize=True)
            out.seek(0)
            return ContentFile(out.read(), name=f"line-item-{uuid4().hex[:12]}.jpg")
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError({"image": "The selected image could not be processed. Try another photo."}) from exc
