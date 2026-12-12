from django import forms

from .models import Project, ProjectGallery


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["title", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


class GalleryForm(forms.ModelForm):
    class Meta:
        model = ProjectGallery
        fields = ["original_image", "alt_text"]
        widgets = {
            "original_image": forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
            "alt_text": forms.TextInput(attrs={"placeholder": "Порожньо — згенерується з назви проєкту"}),
        }