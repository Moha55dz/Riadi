from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _

class StudentCognitiveModel(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='cognitive_model'
    )
    
    # Core Cognitive Metrics
    mastery_score = models.FloatField(default=0.0, verbose_name=_('Mastery Score'))
    confidence_score = models.FloatField(default=50.0, verbose_name=_('Confidence Score'))
    consistency_score = models.FloatField(default=0.0, verbose_name=_('Consistency Score'))
    learning_velocity = models.FloatField(default=0.0, verbose_name=_('Learning Velocity'))
    frustration_risk = models.FloatField(default=0.0, verbose_name=_('Frustration Risk'))
    retention_strength = models.FloatField(default=100.0, verbose_name=_('Retention Strength'))
    
    # Metadata
    last_updated = models.DateTimeField(auto_now=True)
    total_interactions = models.IntegerField(default=0)
    consecutive_failures = models.IntegerField(default=0)

    def __str__(self):
        return f"Cognitive Profile: {self.user.username} (Mastery: {self.mastery_score}%)"

    class Meta:
        verbose_name = _('Student Cognitive Model')
        verbose_name_plural = _('Student Cognitive Models')
