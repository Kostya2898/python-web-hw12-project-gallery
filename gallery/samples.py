from io import BytesIO

from PIL import ExifTags, Image, ImageDraw


def draw_picture(size=(1600, 1067), colors=((15, 118, 110), (204, 251, 241)), seed=1):
    width, height = size
    top, bottom = colors
    image = Image.new("RGB", size)
    draw = ImageDraw.Draw(image)
    for y in range(height):
        part = y / height
        draw.line([(0, y), (width, y)], fill=tuple(round(a + (b - a) * part) for a, b in zip(top, bottom)))
    for i in range(5):
        radius = height // (4 + i)
        x = width * ((i * 37 + seed * 23) % 100) // 100
        y = height * ((i * 53 + seed * 31) % 100) // 100
        color = tuple(min(255, channel + 25 * i) for channel in top)
        draw.ellipse([x - radius, y - radius, x + radius, y + radius], outline=color, width=max(2, height // 60))
    hill = height * 3 // 4
    draw.polygon([(0, height), (width // 3, hill - height // 5), (width * 2 // 3, height)], fill=top)
    draw.polygon([(width // 3, height), (width * 3 // 4, hill - height // 8), (width, height)], fill=bottom)
    return image


def to_bytes(image, image_format="JPEG", **options):
    buffer = BytesIO()
    image.save(buffer, image_format, **options)
    return buffer.getvalue()


def camera_exif():
    exif = Image.Exif()
    exif[ExifTags.Base.Make] = "Canon"
    exif[ExifTags.Base.Model] = "EOS R10"
    exif[ExifTags.Base.DateTime] = "2026:07:20 14:30:00"
    gps = exif.get_ifd(ExifTags.IFD.GPSInfo)
    gps[ExifTags.GPS.GPSLatitudeRef] = "N"
    gps[ExifTags.GPS.GPSLatitude] = (50.0, 27.0, 0.0)
    gps[ExifTags.GPS.GPSLongitudeRef] = "E"
    gps[ExifTags.GPS.GPSLongitude] = (30.0, 31.0, 24.0)
    return exif


def malicious_exif():
    exif = Image.Exif()
    exif[ExifTags.Base.ImageDescription] = "<script>alert('xss')</script>"
    return exif