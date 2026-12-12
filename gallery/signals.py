import logging

from django.core.mail import send_mail
from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .images import SIZES, make_variant, strip_metadata
from .models import ProjectGallery

logger = logging.getLogger("gallery")

FILE_FIELDS = ["original_image", *SIZES]


def stored_files(instance):
    files = [getattr(instance, field) for field in FILE_FIELDS]
    return [(file.storage, file.name) for file in files if file]


def remove_files(files):
    for storage, name in files:
        if storage.exists(name):
            storage.delete(name)
            logger.info("Видалено файл %s", name)


def build_alt_text(instance):
    number = ProjectGallery.objects.filter(project=instance.project).exclude(pk=instance.pk).count() + 1
    return f"Проєкт «{instance.project.title}», зображення {number}"[:200]


def notify_owner(instance):
    owner = instance.project.owner
    if not owner.email:
        logger.warning("Власник %s не має email, лист не надіслано", owner)
        return
    subject = f"Нове зображення у проєкті «{instance.project.title}»"
    send_mail(
        subject=subject,
        message=(
            f"Вітаю, {owner.get_full_name() or owner.username}!\n\n"
            f"До проєкту «{instance.project.title}» додано зображення «{instance.alt_text}».\n"
            f"Готові розміри: {', '.join(f'{w}x{h}' for w, h in SIZES.values())}.\n"
        ),
        from_email=None,
        recipient_list=[owner.email],
    )
    logger.info("Надіслано лист «%s» на %s", subject, owner.email)


@receiver(pre_save, sender=ProjectGallery)
def prepare_image(sender, instance, raw=False, **kwargs):
    if raw:
        return
    if not instance.alt_text:
        instance.alt_text = build_alt_text(instance)

    image = instance.original_image
    instance.has_new_image = bool(image) and not image._committed
    if not instance.has_new_image:
        return

    previous = sender.objects.filter(pk=instance.pk).first() if instance.pk else None
    instance.outdated_files = stored_files(previous) if previous else []
    instance.original_image, had_exif = strip_metadata(image)
    if had_exif:
        logger.info("Видалено EXIF-дані з файлу %s", image.name)


@receiver(post_save, sender=ProjectGallery)
def create_sizes(sender, instance, raw=False, **kwargs):
    if raw or not instance.has_new_image:
        return
    instance.has_new_image = False
    logger.info("Збережено оригінал %s", instance.original_image.name)

    with instance.original_image.open("rb") as original:
        for field, size in SIZES.items():
            variant = make_variant(original, size)
            getattr(instance, field).save(variant.name, variant, save=False)
            logger.info("Створено %s %sx%s: %s", field, *size, getattr(instance, field).name)

    sender.objects.filter(pk=instance.pk).update(**{field: getattr(instance, field).name for field in SIZES})
    transaction.on_commit(lambda: remove_files(instance.outdated_files))
    transaction.on_commit(lambda: notify_owner(instance))


@receiver(post_delete, sender=ProjectGallery)
def delete_files(sender, instance, **kwargs):
    files = stored_files(instance)
    transaction.on_commit(lambda: remove_files(files))