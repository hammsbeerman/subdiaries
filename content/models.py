from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from private.models import PrivateSpace
from tenancy.models import Organization, TenantGroup

class Post(models.Model):
    AUD_PUBLIC = "PUBLIC"
    AUD_FRIENDS = "FRIENDS"
    AUD_TENANT = "TENANT"
    AUD_PRIVATE = "PRIVATE"
    AUDIENCE_CHOICES = [
        (AUD_PUBLIC, "Public (auth-only)"),
        (AUD_FRIENDS, "Friends"),
        (AUD_TENANT, "Tenant"),
        (AUD_PRIVATE, "Private"),
    ]

    ST_DRAFT = "DRAFT"
    ST_SUBMITTED = "SUBMITTED"
    ST_NEEDS_CHANGES = "NEEDS_CHANGES"
    ST_PUBLISHED = "PUBLISHED"
    STATUS_CHOICES = [
        (ST_DRAFT, "Draft"),
        (ST_SUBMITTED, "Submitted"),
        (ST_NEEDS_CHANGES, "Needs changes"),
        (ST_PUBLISHED, "Published"),
    ]

    PUB_APPROVED = "APPROVED"
    PUB_IMMEDIATE = "IMMEDIATE"
    PUBLISHED_VIA_CHOICES = [
        (PUB_APPROVED, "Approved"),
        (PUB_IMMEDIATE, "Immediate"),
    ]

    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")
    org = models.ForeignKey(Organization, on_delete=models.SET_NULL, null=True, blank=True, related_name="posts")
    private_space = models.ForeignKey(PrivateSpace, on_delete=models.CASCADE, null=True, blank=True, related_name="posts")

    audience = models.CharField(max_length=16, choices=AUDIENCE_CHOICES)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=ST_DRAFT)

    title = models.CharField(max_length=200, blank=True)
    body = models.TextField(blank=True)

    # review (if author has master)
    review_master = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="posts_to_review"
    )

    reviewer_note = models.TextField(blank=True)
    published_via = models.CharField(max_length=16, choices=PUBLISHED_VIA_CHOICES, default=PUB_APPROVED)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)

    tenant_groups = models.ManyToManyField(TenantGroup, blank=True, related_name="posts")

    class Meta:
        indexes = [
            models.Index(fields=["status", "published_at"]),
            models.Index(fields=["audience", "status", "published_at"]),
            models.Index(fields=["author", "status", "created_at"]),
            models.Index(fields=["private_space", "status", "created_at"]),
            models.Index(fields=["org", "audience", "status", "published_at"]),
        ]

    def clean(self):
        # Private implies private_space
        if self.audience == self.AUD_PRIVATE and not self.private_space_id:
            raise ValidationError("PRIVATE posts must have private_space set.")
        if self.private_space_id and self.audience != self.AUD_PRIVATE:
            raise ValidationError("Posts with private_space must have audience=PRIVATE.")
        # Tenant implies org
        if self.audience == self.AUD_TENANT and not self.org_id:
            raise ValidationError("TENANT posts must have org set.")

class PostMedia(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="media")
    file = models.FileField(upload_to="post_media/%Y/%m/%d/")
    created_at = models.DateTimeField(auto_now_add=True)

class PostBlock(models.Model):
    """
    v1: used mainly for blocking master/general viewers. We are NOT using
    per-participant blocking in private spaces.
    """
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="blocks")
    blocked_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blocked_on_posts")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["post", "blocked_user"], name="uniq_post_block"),
        ]