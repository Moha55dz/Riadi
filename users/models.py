from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _
from .choices import WILAYA_CHOICES

class User(AbstractUser):
    class Roles(models.TextChoices):
        STUDENT = 'student', _('Student')
        TEACHER = 'teacher', _('Teacher')
        PARENT = 'parent', _('Parent')
        ADMIN = 'admin', _('Admin')

    role = models.CharField(
        max_length=10,
        choices=Roles.choices,
        default=Roles.STUDENT,
        verbose_name=_('Role')
    )

    def is_student(self):
        return self.role == self.Roles.STUDENT

    def is_teacher(self):
        return self.role == self.Roles.TEACHER

    def is_parent(self):
        return self.role == self.Roles.PARENT

class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    grade_level = models.IntegerField(default=1, verbose_name=_('Grade Level'))
    wilaya = models.CharField(
        max_length=2,
        choices=WILAYA_CHOICES,
        null=True,
        blank=True,
        verbose_name=_('Wilaya')
    )
    # Track current math unit or skill level here later
    
    def __str__(self):
        return f"{self.user.username} - Grade {self.grade_level}"

class ParentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='parent_profile')
    children = models.ManyToManyField(User, related_name='parents', limit_choices_to={'role': User.Roles.STUDENT})

    def __str__(self):
        return self.user.username
