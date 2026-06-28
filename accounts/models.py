from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.CharField(max_length=255, blank=True)
    discord_tag = models.CharField(max_length=100, blank=True)
    dark_mode = models.BooleanField(default=True)
    max_servers = models.IntegerField(default=1)
    is_verified = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'

    def __str__(self):
        return self.username
