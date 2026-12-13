from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'مدیر سیستم'
        LIBRARIAN = 'LIBRARIAN', 'کتابدار'
        MEMBER = 'MEMBER', 'کاربر عادی'

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.MEMBER,
        verbose_name="نقش کاربر"
    )
    phone_number = models.CharField(
        max_length=15, 
        blank=True, 
        null=True, 
        verbose_name="شماره تلفن"
    )

    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def is_librarian(self):
        return self.role == self.Role.LIBRARIAN or self.is_admin()

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
