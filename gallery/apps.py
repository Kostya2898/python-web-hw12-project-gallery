from django.apps import AppConfig


class GalleryConfig(AppConfig):
    name = "gallery"
    verbose_name = "Галерея проєктів"

    def ready(self):
        from . import signals