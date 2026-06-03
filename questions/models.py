from django.db import models
from django.utils.translation import gettext_lazy as _
from curriculum.models import Skill, SubSkill

class Question(models.Model):
    class Difficulty(models.IntegerChoices):
        VERY_EASY = 1, _('Very Easy')
        EASY = 2, _('Easy')
        MEDIUM = 3, _('Medium')
        HARD = 4, _('Hard')
        VERY_HARD = 5, _('Very Hard')

    class QuestionType(models.TextChoices):
        MCQ = 'MCQ', _('Multiple Choice')
        NUMERIC = 'NUMERIC', _('Numeric Input')
        BOOLEAN = 'BOOLEAN', _('True/False')

    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='questions')
    subskill = models.ForeignKey(SubSkill, on_delete=models.SET_NULL, null=True, blank=True, related_name='questions')
    difficulty = models.IntegerField(choices=Difficulty.choices, default=Difficulty.MEDIUM, db_index=True)
    question_type = models.CharField(max_length=10, choices=QuestionType.choices, default=QuestionType.MCQ)
    
    text = models.TextField(verbose_name=_('Question Text'))
    solution_explanation = models.TextField(blank=True, verbose_name=_('Solution Explanation'))
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.skill.name} - {self.get_difficulty_display()} - {self.text[:50]}"

class AnswerOption(models.Model):
    class ErrorType(models.TextChoices):
        NONE = 'none', _('None (Correct)')
        CALCULATION = 'calculation', _('Calculation Error')
        CONCEPTUAL = 'conceptual', _('Conceptual Misunderstanding')
        PROCEDURAL = 'procedural', _('Procedure Confusion')
        ARITHMETIC = 'arithmetic', _('Arithmetic Slips')
        ATTENTION = 'attention', _('Attention Mistakes')
        GUESSING = 'guessing', _('Guessing Behavior')
        TRANSLATION = 'translation', _('Translation Error (Word Problems)')
        OTHER = 'other', _('Other')

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    text = models.CharField(max_length=255, verbose_name=_('Option Text'))
    is_correct = models.BooleanField(default=False)
    
    # We keep the old choices for backward compatibility or simple errors, 
    # but add the ForeignKey for the advanced system.
    error_pattern = models.ForeignKey('ErrorPattern', on_delete=models.SET_NULL, null=True, blank=True, related_name='associated_options')
    
    error_type = models.CharField(
        max_length=20, 
        choices=ErrorType.choices, 
        default=ErrorType.NONE,
        help_text=_("Legacy category. Use error_pattern for advanced tracking.")
    )
    explanation = models.TextField(blank=True, verbose_name=_('Why is this wrong/right?'))

    def __str__(self):
        return f"{self.text} ({'Correct' if self.is_correct else 'Incorrect'})"

class ErrorPattern(models.Model):
    """
    Represents a specific cognitive error or misconception.
    e.g., 'Sign Inversion', 'Distributing Negative', 'Order of Operations'.
    """
    name = models.CharField(max_length=100, unique=True, verbose_name=_('Pattern Name'))
    description = models.TextField(verbose_name=_('Description of Error'))
    remediation_statagy = models.TextField(verbose_name=_('Remediation Strategy'), help_text=_("Tip to show the student to correct this error."))
    
    # Link to logic? For now, we'll just use the name/ID to map in code.
    
    def __str__(self):
        return self.name

class QuestionHint(models.Model):
    """
    Progressive hints for questions.
    """
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='hints')
    order = models.PositiveIntegerField(default=1, help_text=_("1 = Conceptual, 2 = Procedural, 3 = Near Solution"))
    text = models.TextField(verbose_name=_('Hint Text'))
    
    class Meta:
        ordering = ['order']
        
    def __str__(self):
        return f"Hint {self.order} for {self.question}"
