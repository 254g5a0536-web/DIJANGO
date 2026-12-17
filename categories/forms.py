from django import forms
from django.utils.text import slugify

from .models import Category


class CategoryForm(forms.ModelForm):
    slug = forms.SlugField(required=False, max_length=100)

    class Meta:
        model = Category
        fields = ["name", "slug"]

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        categories = Category.objects.filter(name__iexact=name)
        if self.instance.pk:
            categories = categories.exclude(pk=self.instance.pk)
        if categories.exists():
            raise forms.ValidationError("That category already exists.")
        return name

    def clean_slug(self):
        slug = self.cleaned_data.get("slug")
        if slug:
            return slug

        base_slug = slugify(self.cleaned_data.get("name", ""))[:100].strip("-")
        slug = base_slug
        suffix = 2
        categories = Category.objects.all()
        if self.instance.pk:
            categories = categories.exclude(pk=self.instance.pk)
        while slug and categories.filter(slug=slug).exists():
            suffix_text = f"-{suffix}"
            slug = f"{base_slug[:100 - len(suffix_text)].rstrip('-')}{suffix_text}"
            suffix += 1
        if not slug:
            raise forms.ValidationError("Enter a name that can be used to create a slug.")
        return slug
