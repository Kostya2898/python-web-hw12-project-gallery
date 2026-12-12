import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import GalleryForm, ProjectForm
from .models import Project, ProjectGallery

logger = logging.getLogger("gallery")


def project_list(request):
    projects = (
        Project.objects.select_related("owner")
        .prefetch_related("images")
        .annotate(total=Count("images"))
        .order_by("-created_at")
    )
    return render(request, "gallery/project_list.html", {"projects": projects})


@login_required
def project_create(request):
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        return redirect(project)
    return render(request, "gallery/project_form.html", {"form": form})


def project_detail(request, pk):
    project = get_object_or_404(Project.objects.select_related("owner"), pk=pk)
    is_owner = request.user == project.owner
    form = GalleryForm()

    if request.method == "POST":
        if not is_owner:
            raise PermissionDenied
        form = GalleryForm(request.POST, request.FILES)
        if form.is_valid():
            image = form.save(commit=False)
            image.project = project
            image.save()
            messages.success(request, "Зображення додано, усі розміри створено.")
            return redirect(project)
        for file in request.FILES.values():
            errors = " ".join(error for items in form.errors.values() for error in items)
            logger.warning("Відхилено файл %s від %s: %s", file.name, request.user, errors)

    context = {"project": project, "images": project.images.all(), "form": form, "is_owner": is_owner}
    return render(request, "gallery/project_detail.html", context)


@login_required
@require_POST
def image_delete(request, pk):
    image = get_object_or_404(ProjectGallery.objects.select_related("project"), pk=pk)
    if image.project.owner != request.user:
        raise PermissionDenied
    project = image.project
    image.delete()
    messages.success(request, "Зображення видалено разом з усіма копіями.")
    return redirect(project)