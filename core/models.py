from django.conf import settings
from django.db import models

class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=120, blank=True)
    onboarding_enabled = models.BooleanField(default=True)
    onboarding_step = models.PositiveSmallIntegerField(default=1)

    # v2 privacy defaults (expand later)
    discoverable = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.display_name or self.user.get_username()

class GlobalRole(models.Model):
    ROLE_GLOBAL_MOD = "GLOBAL_MOD"
    ROLE_CHOICES = [(ROLE_GLOBAL_MOD, "Global Moderator")]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="global_role")
    role = models.CharField(max_length=32, choices=ROLE_CHOICES, default=ROLE_GLOBAL_MOD)

    def __str__(self) -> str:
        return f"{self.user} ({self.role})"