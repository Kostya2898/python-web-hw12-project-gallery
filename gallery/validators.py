import re

from django.core.exceptions import ValidationError
from PIL import ExifTags, Image, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MIN_WIDTH = 300
MIN_HEIGHT = 200

MALICIOUS_PATTERN = re.compile(
    r"<\s*script|<\s*iframe|<\?php|<%|javascript:|on(?:error|load|click)\s*=|"
    r"eval\s*\(|base64_decode|system\s*\(|\bunion\s+select\b|\bdrop\s+table\b",
    re.IGNORECASE,
)


def open_image(file):
    file.seek(0)
    return Image.open(file)


def validate_real_image(file):
    try:
        image = open_image(file)
        image.verify()
        image = open_image(file)
        image.load()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise ValidationError("Файл пошкоджений або не є зображенням.", code="not_image")
    finally:
        file.seek(0)
    if image.format not in ALLOWED_FORMATS:
        raise ValidationError(
            "Формат %(format)s не підтримується. Завантажте JPEG, PNG або WebP.",
            code="bad_format",
            params={"format": image.format},
        )


def validate_min_size(file):
    try:
        width, height = open_image(file).size
    except (OSError, ValueError):
        return
    finally:
        file.seek(0)
    if width < MIN_WIDTH or height < MIN_HEIGHT:
        raise ValidationError(
            "Мінімальний розмір — %(min_width)s×%(min_height)s, а у вас %(width)s×%(height)s.",
            code="too_small",
            params={"min_width": MIN_WIDTH, "min_height": MIN_HEIGHT, "width": width, "height": height},
        )


def metadata_values(image):
    exif = image.getexif()
    yield from exif.values()
    for ifd in (ExifTags.IFD.Exif, ExifTags.IFD.GPSInfo):
        yield from exif.get_ifd(ifd).values()
    for key, value in image.info.items():
        if key not in {"exif", "icc_profile"}:
            yield value


def as_texts(value):
    if isinstance(value, bytes):
        return [value.decode(encoding, "ignore") for encoding in ("utf-8", "utf-16-le", "utf-16-be")]
    if isinstance(value, (list, tuple)):
        return [text for item in value for text in as_texts(item)]
    return [str(value)]


def validate_exif(file):
    try:
        values = list(metadata_values(open_image(file)))
    except (OSError, SyntaxError, ValueError):
        return
    finally:
        file.seek(0)
    for value in values:
        if any(MALICIOUS_PATTERN.search(text) for text in as_texts(value)):
            raise ValidationError("У метаданих зображення знайдено підозрілий код.", code="malicious_exif")