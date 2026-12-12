from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from gallery.models import Project, ProjectGallery
from gallery.samples import camera_exif, draw_picture, to_bytes

PROJECTS = [
    ("olena", "Будинок біля озера", "Візуалізація фасаду та подвір'я заміського будинку.",
     [((30, 64, 120), (190, 220, 245)), ((15, 118, 110), (204, 251, 241)), ((120, 53, 15), (254, 215, 170))]),
    ("olena", "Кав'ярня Зерно", "Інтер'єр та айдентика невеликої міської кав'ярні.",
     [((87, 47, 23), (245, 222, 190)), ((63, 63, 70), (228, 228, 231))]),
    ("max", "Мобільний застосунок", "Екрани застосунку для планування тренувань.",
     [((91, 33, 182), (221, 214, 254)), ((190, 24, 93), (252, 231, 243))]),
]


class Command(BaseCommand):
    help = "Створює користувачів, проєкти та зображення"

    def handle(self, *args, **options):
        Project.objects.all().delete()
        users = {
            "admin": self.create_user("admin", "admin12345", "Адміністратор", is_staff=True, is_superuser=True),
            "olena": self.create_user("olena", "gallery12345", "Олена"),
            "max": self.create_user("max", "gallery12345", "Максим"),
        }
        seed = 0
        for owner, title, description, palettes in PROJECTS:
            project = Project.objects.create(owner=users[owner], title=title, description=description)
            for colors in palettes:
                seed += 1
                content = to_bytes(draw_picture(colors=colors, seed=seed), exif=camera_exif(), quality=90)
                image = ProjectGallery(project=project, original_image=ContentFile(content, name=f"photo_{seed}.jpg"))
                image.full_clean(exclude=["alt_text"])
                image.save()
        self.stdout.write(self.style.SUCCESS("Готово: admin / admin12345, olena та max / gallery12345"))

    def create_user(self, username, password, first_name, **flags):
        defaults = {"email": f"{username}@example.com", "first_name": first_name, **flags}
        user, _ = User.objects.get_or_create(username=username, defaults=defaults)
        user.set_password(password)
        user.save()
        return user