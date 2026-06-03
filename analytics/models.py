from django.db import models
from django.conf import settings
from curriculum.models import Skill
from questions.models import Question, AnswerOption
from django.utils.translation import gettext_lazy as _

class StudentSkillMastery(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='skill_masteries')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='student_masteries')
    mastery_level = models.FloatField(default=0.0) # 0 to 100
    last_practiced = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'skill')
        verbose_name = _('Skill Mastery')
        verbose_name_plural = _('Skill Masteries')

    def __str__(self):
        return f"{self.user} - {self.skill}: {self.mastery_level}%"

class DiagnosticSession(models.Model):
    class SessionType(models.TextChoices):
        DIAGNOSTIC = 'diagnostic', _('Diagnostic')
        PRACTICE = 'practice', _('Practice')

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='diagnostic_sessions')
    session_type = models.CharField(max_length=20, choices=SessionType.choices, default=SessionType.DIAGNOSTIC)
    started_at = models.DateTimeField(auto_now_add=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    score = models.FloatField(default=0.0)
    is_completed = models.BooleanField(default=False, db_index=True)

    def __str__(self):
        return f"Diagnostic - {self.user} - {self.started_at.date()}"

class QuestionResponse(models.Model):
    session = models.ForeignKey(DiagnosticSession, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(AnswerOption, on_delete=models.SET_NULL, null=True, blank=True)
    is_correct = models.BooleanField(default=False)
    time_taken_seconds = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f"{self.session} - {self.question} - {'Correct' if self.is_correct else 'Wrong'}"

class AssessmentSession(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='assessment_sessions')
    started_at = models.DateTimeField(auto_now_add=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    score = models.FloatField(default=0.0)
    is_completed = models.BooleanField(default=False, db_index=True)

    def __str__(self):
        return f"Assessment - {self.user} - {self.started_at.date()}"

class AssessmentResponse(models.Model):
    session = models.ForeignKey(AssessmentSession, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(AnswerOption, on_delete=models.SET_NULL, null=True, blank=True)
    is_correct = models.BooleanField(default=False)
    time_taken_seconds = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f"{self.session} - {self.question} - {'Correct' if self.is_correct else 'Wrong'}"

class StudentErrorProfile(models.Model):
    """
    Tracks how often a student commits specific validation errors.
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='error_profile')
    error_pattern = models.ForeignKey('questions.ErrorPattern', on_delete=models.CASCADE)
    frequency = models.IntegerField(default=0, help_text=_("Total times this error was committed"))
    last_detected = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('user', 'error_pattern')
        
    def __str__(self):
        return f"{self.user} - {self.error_pattern}: {self.frequency}"

class Badge(models.Model):
    """Achievements that users can earn"""
    BADGE_TYPES = [
        ('first_steps', _('First Steps')),
        ('week_warrior', _('Week Warrior')),
        ('skill_master', _('Skill Master')),
        ('perfect_score', _('Perfect Score')),
        ('streak_champion', _('Streak Champion')),
    ]
    
    name = models.CharField(max_length=100, verbose_name=_('Badge Name'))
    badge_type = models.CharField(max_length=20, choices=BADGE_TYPES, unique=True)
    description = models.TextField(verbose_name=_('Description'))
    icon = models.CharField(max_length=50, default='🏆', verbose_name=_('Icon'))
    
    def __str__(self):
        return self.name

class UserBadge(models.Model):
    """Tracks badges earned by users"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='badges')
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'badge')
    
    def __str__(self):
        return f"{self.user} - {self.badge.name}"

class Streak(models.Model):
    """Tracks daily practice streaks"""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='streak')
    current_streak = models.IntegerField(default=0, verbose_name=_('Current Streak'))
    longest_streak = models.IntegerField(default=0, verbose_name=_('Longest Streak'))
    last_practice_date = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.user} - {self.current_streak} days"

class UserLevel(models.Model):
    """XP-based progression system"""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='level')
    xp = models.IntegerField(default=0, verbose_name=_('Experience Points'))
    level = models.IntegerField(default=1, verbose_name=_('Level'))
    
    def calculate_level(self):
        """Calculate level based on XP (100 XP per level)"""
        return (self.xp // 100) + 1
    
    def xp_to_next_level(self):
        """XP needed for next level"""
        return (self.level * 100) - self.xp
    
    def __str__(self):
        return f"{self.user} - Level {self.level} ({self.xp} XP)"

class WeeklyReport(models.Model):
    """
    Auto-generated weekly summary of student progress.
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='weekly_reports')
    start_date = models.DateField()
    end_date = models.DateField()
    
    # Metrics
    questions_answered = models.IntegerField(default=0)
    questions_correct = models.IntegerField(default=0)
    time_spent_minutes = models.IntegerField(default=0)
    skills_improved_count = models.IntegerField(default=0)
    
    # JSON fields for detailed breakdown (requires PostgreSQL or SQLite JSON1 ext, using TextField for MVP compatibility)
    weak_areas = models.TextField(help_text="JSON list of weak skills", default="[]") 
    strong_areas = models.TextField(help_text="JSON list of mastered skills", default="[]")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-end_date']
        
    def __str__(self):
        return f"Weekly Report: {self.user} ({self.start_date} - {self.end_date})"
