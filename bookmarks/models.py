from django.contrib.auth.models import User
from django.db import IntegrityError, models
from django.db.models.signals import post_save
from django.dispatch import receiver

from .tags import make_tag_slug


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True, blank=True, allow_unicode=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_tag_slug(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


def get_or_create_tag(slug, name):
    """Return the tag with this slug, creating it if needed."""
    try:
        tag, _ = Tag.objects.get_or_create(slug=slug, defaults={"name": name})
    except IntegrityError:  # an older row has this name under another slug
        tag = Tag.objects.get(name=name)
    return tag


class Bookmark(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookmarks")
    url = models.URLField(max_length=2000)
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    is_private = models.BooleanField(default=False)
    tags = models.ManyToManyField(Tag, blank=True, related_name="bookmarks")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    following = models.ManyToManyField(
        "self",
        symmetrical=False,
        related_name="followers",
        blank=True,
    )

    def follow(self, profile):
        if profile != self:
            self.following.add(profile)

    def unfollow(self, profile):
        self.following.remove(profile)

    def is_following(self, profile):
        return self.following.filter(pk=profile.pk).exists()

    def __str__(self):
        return f"{self.user.username}'s profile"


@receiver(post_save, sender=User)
def create_or_save_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
    else:
        UserProfile.objects.get_or_create(user=instance)
