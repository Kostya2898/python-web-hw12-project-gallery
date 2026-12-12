import shutil
import tempfile
from pathlib import Path

from django.contrib.auth.models import User
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Project, ProjectGallery
from .samples import camera_exif, draw_picture, malicious_exif, to_bytes
from .validators import validate_exif, validate_min_size, validate_real_image

MEDIA = tempfile.mkdtemp()


def upload(content, name="photo.jpg"):
    return SimpleUploadedFile(name, content, content_type="image/jpeg")


@override_settings(MEDIA_ROOT=MEDIA)
class GalleryTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.owner = User.objects.create_user("olena", "olena@example.com", "gallery12345")
        self.project = Project.objects.create(title="Будинок", owner=self.owner)

    def create_image(self, content=None, name="photo.jpg", **fields):
        content = content or to_bytes(draw_picture((900, 700)), exif=camera_exif())
        with self.captureOnCommitCallbacks(execute=True):
            return ProjectGallery.objects.create(project=self.project, original_image=upload(content, name), **fields)

    def test_three_sizes_are_created(self):
        image = ProjectGallery.objects.get(pk=self.create_image().pk)
        sizes = {"thumbnail": (150, 150), "medium_image": (600, 400), "large_image": (1200, 800)}
        for field, size in sizes.items():
            with self.subTest(field=field), Image.open(getattr(image, field).path) as picture:
                self.assertEqual(picture.size, size)

    def test_alt_text(self):
        self.assertEqual(self.create_image().alt_text, "Проєкт «Будинок», зображення 1")
        self.assertEqual(self.create_image().alt_text, "Проєкт «Будинок», зображення 2")
        self.assertEqual(self.create_image(alt_text="Фасад").alt_text, "Фасад")

    def test_exif_is_removed(self):
        image = self.create_image()
        for field in ("original_image", "thumbnail", "medium_image", "large_image"):
            with self.subTest(field=field), Image.open(getattr(image, field).path) as picture:
                self.assertFalse(picture.getexif())

    def test_png_is_supported(self):
        picture = draw_picture((700, 500)).convert("RGBA")
        image = self.create_image(to_bytes(picture, "PNG"), "logo.png")
        self.assertTrue(image.thumbnail.name.endswith(".png"))

    def test_owner_gets_email(self):
        self.create_image()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["olena@example.com"])
        self.assertIn("Будинок", mail.outbox[0].subject)

    def test_operations_are_logged(self):
        with self.assertLogs("gallery", "INFO") as logs:
            self.create_image()
        text = "\n".join(logs.output)
        self.assertIn("Збережено оригінал", text)
        self.assertEqual(text.count("Створено"), 3)

    def test_second_save_does_not_process_again(self):
        image = self.create_image()
        names = (image.original_image.name, image.thumbnail.name)
        image.alt_text = "Новий опис"
        with self.captureOnCommitCallbacks(execute=True):
            image.save()
        image.refresh_from_db()
        self.assertEqual((image.original_image.name, image.thumbnail.name), names)
        self.assertEqual(len(mail.outbox), 1)

    def test_files_are_removed(self):
        image = self.create_image()
        old = [Path(getattr(image, f).path) for f in ("original_image", "thumbnail", "medium_image", "large_image")]
        image.original_image = upload(to_bytes(draw_picture((800, 600))), "new.jpg")
        with self.captureOnCommitCallbacks(execute=True):
            image.save()
        self.assertFalse(any(path.exists() for path in old))
        new = Path(image.large_image.path)
        self.assertTrue(new.exists())
        with self.captureOnCommitCallbacks(execute=True):
            self.project.delete()
        self.assertFalse(new.exists())

    def test_fake_image(self):
        with self.assertRaises(ValidationError):
            validate_real_image(upload(b"just a text file"))
        with self.assertRaises(ValidationError):
            validate_real_image(upload(to_bytes(draw_picture((400, 300)), "BMP")))

    def test_small_image(self):
        validate_min_size(upload(to_bytes(draw_picture((300, 200)))))
        with self.assertRaises(ValidationError):
            validate_min_size(upload(to_bytes(draw_picture((299, 200)))))

    def test_malicious_exif(self):
        validate_exif(upload(to_bytes(draw_picture((400, 300)), exif=camera_exif())))
        with self.assertRaises(ValidationError):
            validate_exif(upload(to_bytes(draw_picture((400, 300)), exif=malicious_exif())))

    def test_upload_form(self):
        url = reverse("project_detail", args=[self.project.pk])
        good = {"original_image": upload(to_bytes(draw_picture((600, 500))))}
        self.assertEqual(self.client.post(url, good).status_code, 403)

        self.client.force_login(self.owner)
        bad = {"original_image": upload(to_bytes(draw_picture((400, 300)), exif=malicious_exif()))}
        self.assertContains(self.client.post(url, bad), "підозрілий код")
        self.assertEqual(self.project.images.count(), 0)

        good = {"original_image": upload(to_bytes(draw_picture((600, 500))))}
        self.assertRedirects(self.client.post(url, good), url)
        self.assertEqual(self.project.images.count(), 1)

    def test_only_owner_can_delete(self):
        image = self.create_image()
        url = reverse("image_delete", args=[image.pk])
        self.client.force_login(User.objects.create_user("max", password="gallery12345"))
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.force_login(self.owner)
        self.client.post(url)
        self.assertFalse(ProjectGallery.objects.exists())