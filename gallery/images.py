from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

SIZES = {
    "thumbnail": (150, 150),
    "medium_image": (600, 400),
    "large_image": (1200, 800),
}

EXTENSIONS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


def encode(image, image_format):
    buffer = BytesIO()
    if image_format == "JPEG":
        image.convert("RGB").save(buffer, "JPEG", quality=90, optimize=True)
    else:
        image.save(buffer, image_format)
    return buffer.getvalue()


def without_metadata(image):
    image = ImageOps.exif_transpose(image)
    if image.mode == "P":
        image = image.convert("RGBA")
    clean = Image.new(image.mode, image.size)
    clean.paste(image)
    return clean


def strip_metadata(file):
    file.seek(0)
    image = Image.open(file)
    image_format = image.format
    had_exif = bool(image.getexif())
    content = encode(without_metadata(image), image_format)
    name = f"{Path(file.name).stem}.{EXTENSIONS[image_format]}"
    return ContentFile(content, name=name), had_exif


def make_variant(file, size):
    file.seek(0)
    image = Image.open(file)
    image_format = image.format
    resized = ImageOps.fit(image, size, Image.Resampling.LANCZOS)
    stem = Path(file.name).stem
    name = f"{stem}_{size[0]}x{size[1]}.{EXTENSIONS[image_format]}"
    return ContentFile(encode(resized, image_format), name=name)