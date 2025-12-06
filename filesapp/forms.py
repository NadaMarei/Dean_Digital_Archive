# filesapp/forms.py
from django import forms
from .models import ManagedFile

class UploadFileForm(forms.ModelForm):
    class Meta:
        model = ManagedFile
        fields = ["file", "name", "description"]

class EditFileForm(forms.ModelForm):
    class Meta:
        model = ManagedFile
        fields = ["name", "description"]
