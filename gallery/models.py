from django.conf import settings
from django.db import models
from django.urls import reverse

from .validators import validate_exif, validate_min_size, validate_real_image


class Project(models.Model):
    title = models.CharField("Назва", max_length=150)
    description = models.TextField("Опис", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="projects", verbose_name="Власник"
    )
    created_at = models.DateTimeField("Створено", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Проєкт"
        verbose_name_plural = "Проєкти"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("project_detail", args=[self.pk])


class ProjectGallery(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    original_image = models.ImageField(
        "Зображення",
        upload_to="gallery/original/",
        validators=[validate_real_image, validate_min_size, validate_exif],
    )
    thumbnail = models.ImageField(upload_to="gallery/thumbs/", blank=True, editable=False)
    medium_image = models.ImageField(upload_to="gallery/medium/", blank=True, editable=False)
    large_image = models.ImageField(upload_to="gallery/large/", blank=True, editable=False)
    alt_text = models.CharField("Alt-текст", max_length=200, blank=True)
    uploaded_at = models.DateTimeField("Завантажено", auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at", "-id"]
        verbose_name = "Зображення"
        verbose_name_plural = "Зображення"

    def __str__(self):
        return self.alt_text or f"Зображення {self.pk}"