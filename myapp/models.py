from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver

class UserData(models.Model):
    """
    Simple profile-like model used by admin views.
    Kept in sync with auth.User via post_save signal.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='userdata', null=True, blank=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.email or (self.user.username if self.user else "UserData")

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "User Data"

@receiver(post_save, sender=User)
def create_or_update_userdata(sender, instance, created, **kwargs):
    """
    Create or update a UserData row whenever a User is saved.
    """
    if created:
        UserData.objects.create(
            user=instance,
            email=instance.email or "",
            first_name=instance.first_name or "",
            last_name=instance.last_name or ""
        )
    else:
        userdata, _ = UserData.objects.get_or_create(user=instance, defaults={'email': instance.email or ""})
        userdata.email = instance.email or userdata.email
        userdata.first_name = instance.first_name or userdata.first_name
        userdata.last_name = instance.last_name or userdata.last_name
        userdata.save()

class Feedback(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback from {self.name}"
