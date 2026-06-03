from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import json

class Conversation(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ai_conversations'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    summary = models.TextField(blank=True, default='', verbose_name=_('Conversation Summary'))
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = _('Conversation')
        verbose_name_plural = _('Conversations')
        ordering = ['-updated_at']

    def __str__(self):
        return f"Conversation with {self.user.username} - {self.created_at.date()}"

class Message(models.Model):
    class Role(models.TextChoices):
        USER = 'user', _('User')
        ASSISTANT = 'assistant', _('Assistant')

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    role = models.CharField(
        max_length=10,
        choices=Role.choices
    )
    content = models.TextField(verbose_name=_('Content'))
    timestamp = models.DateTimeField(auto_now_add=True)
    
    # Metadata for additional context
    metadata = models.TextField(
        default='{}',
        verbose_name=_('Metadata'),
        help_text=_('JSON data containing cognitive state and chat settings.')
    )

    class Meta:
        verbose_name = _('Message')
        verbose_name_plural = _('Messages')
        ordering = ['timestamp']

    def set_metadata(self, data):
        self.metadata = json.dumps(data)

    def get_metadata(self):
        try:
            return json.loads(self.metadata)
        except:
            return {}

    def __str__(self):
        return f"{self.role}: {self.content[:50]}..."
