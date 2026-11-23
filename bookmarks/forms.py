from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from .models import Bookmark, Tag


class BookmarkForm(forms.ModelForm):
    tags_input = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "w-full bg-surface border border-bordercol rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-brand",
                "placeholder": "python, web, tutorials",
            }
        ),
    )

    class Meta:
        model = Bookmark
        fields = ["url", "title", "description", "is_private"]
        widgets = {
            "url": forms.URLInput(
                attrs={
                    "class": "w-full bg-surface border border-bordercol rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-brand",
                    "placeholder": "https://example.com/article",
                    "required": True,
                }
            ),
            "title": forms.TextInput(
                attrs={
                    "class": "w-full bg-surface border border-bordercol rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-brand",
                    "placeholder": "Article or resource title",
                    "required": True,
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "w-full bg-surface border border-bordercol rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-brand",
                    "rows": 3,
                    "placeholder": "Brief notes or summary...",
                }
            ),
            "is_private": forms.CheckboxInput(
                attrs={
                    "class": "w-4 h-4 rounded border-bordercol text-brand focus:ring-brand bg-surface",
                }
            ),
        }

    def save(self, commit=True, user=None):
        instance = super().save(commit=False)
        if user:
            instance.user = user
        if commit:
            instance.save()
            tags_raw = self.cleaned_data.get("tags_input", "")
            if tags_raw:
                names = [t.strip() for t in tags_raw.split(",") if t.strip()]
                instance.tags.clear()
                for name in names:
                    tag_slug = slugify(name)[:50]
                    if tag_slug:
                        tag, _ = Tag.objects.get_or_create(
                            slug=tag_slug,
                            defaults={"name": name[:50]},
                        )
                        instance.tags.add(tag)
        return instance


class BookmarkImportForm(forms.Form):
    html_file = forms.FileField(
        widget=forms.FileInput(
            attrs={
                "class": "block w-full text-sm text-zinc-400 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-surface file:text-brand hover:file:bg-zinc-800 cursor-pointer",
                "accept": ".html,.htm",
            }
        )
    )
    is_private = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(
            attrs={
                "class": "w-4 h-4 rounded border-bordercol text-brand focus:ring-brand bg-surface",
            }
        ),
    )


class RegisterForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "w-full bg-surface border border-bordercol rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-brand",
                "placeholder": "••••••••",
            }
        ),
        min_length=6,
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "w-full bg-surface border border-bordercol rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-brand",
                "placeholder": "••••••••",
            }
        ),
        min_length=6,
    )

    class Meta:
        model = User
        fields = ["username", "email", "password"]
        widgets = {
            "username": forms.TextInput(
                attrs={
                    "class": "w-full bg-surface border border-bordercol rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-brand",
                    "placeholder": "username",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "w-full bg-surface border border-bordercol rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-brand",
                    "placeholder": "email@example.com",
                }
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")
        if password and password_confirm and password != password_confirm:
            raise ValidationError("Passwords do not match.")
        return cleaned_data
