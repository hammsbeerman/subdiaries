from django.conf import settings
from django.db import models

class FriendRequest(models.Model):
    STATUS_PENDING = "PENDING"
    STATUS_APPROVED = "APPROVED"
    STATUS_DENIED = "DENIED"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_DENIED, "Denied"),
    ]

    from_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="friend_requests_sent")
    to_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="friend_requests_received")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["to_user", "status"])]

class Friendship(models.Model):
    user_a = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="friendships_a")
    user_b = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="friendships_b")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user_a", "user_b"], name="uniq_friendship_pair"),
        ]

class MasterLink(models.Model):
    STATUS_PENDING = "PENDING"
    STATUS_APPROVED = "APPROVED"
    STATUS_DENIED = "DENIED"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_DENIED, "Denied"),
    ]

    sub_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="master_links_as_sub")
    master_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="master_links_as_master")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)

    # sub-controlled toggles
    master_can_view_sub_content = models.BooleanField(default=True)
    show_sub_in_master_list = models.BooleanField(default=True)

    # master-granted capability (still per-post)
    allow_post_immediately_capability = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["sub_user", "status"]),
            models.Index(fields=["master_user", "status"]),
        ]

    def clean(self):
        if self.sub_user_id and self.master_user_id and self.sub_user_id == self.master_user_id:
            from django.core.exceptions import ValidationError
            raise ValidationError("sub_user cannot equal master_user")

class MasterLinkExposedSub(models.Model):
    master_link = models.ForeignKey(MasterLink, on_delete=models.CASCADE, related_name="exposed_subs")
    exposed_sub_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="exposed_to_masters")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["master_link", "exposed_sub_user"], name="uniq_exposed_sub_per_link"),
        ]