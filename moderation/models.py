from django.conf import settings
from django.db import models
from content.models import Post
from private.models import PrivateSpace, Message

class Report(models.Model):
    STATUS_OPEN = "OPEN"
    STATUS_REVIEW = "IN_REVIEW"
    STATUS_CLOSED = "CLOSED"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_REVIEW, "In review"),
        (STATUS_CLOSED, "Closed"),
    ]

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports")
    reason = models.CharField(max_length=200, blank=True)
    details = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    post = models.ForeignKey(Post, on_delete=models.SET_NULL, null=True, blank=True, related_name="reports")
    private_space = models.ForeignKey(PrivateSpace, on_delete=models.SET_NULL, null=True, blank=True, related_name="reports")
    message = models.ForeignKey(Message, on_delete=models.SET_NULL, null=True, blank=True, related_name="reports")

class GlobalModeratorAccessGrant(models.Model):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="grants")
    granted_to_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mod_grants")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)