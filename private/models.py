from django.conf import settings
from django.db import models
from tenancy.models import Organization

class PrivateSpace(models.Model):
    org = models.ForeignKey(Organization, on_delete=models.SET_NULL, null=True, blank=True, related_name="private_spaces")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_private_spaces")
    open_to_owner = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class PrivateSpaceParticipant(models.Model):
    space = models.ForeignKey(PrivateSpace, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="private_space_participations")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["space", "user"], name="uniq_private_space_participant"),
        ]

class Message(models.Model):
    space = models.ForeignKey(PrivateSpace, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="messages")
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["space", "created_at"])]