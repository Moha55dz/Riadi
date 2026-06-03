from django.db import models
from django.utils.translation import gettext_lazy as _

class Subject(models.Model):
    name = models.CharField(max_length=100, verbose_name=_('Name'))
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True, verbose_name=_('Description'))

    def __str__(self): 
        return self.name

class Unit(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='units')
    name = models.CharField(max_length=200, verbose_name=_('Name'))
    order = models.PositiveIntegerField(default=0, verbose_name=_('Order'))
    
    class Meta: 
        ordering = ['order']
        verbose_name = _('Unit')
        verbose_name_plural = _('Units')

    def __str__(self): 
        return f"{self.subject} - {self.name}"

class Topic(models.Model):
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='topics')
    name = models.CharField(max_length=200, verbose_name=_('Name'))
    order = models.PositiveIntegerField(default=0, verbose_name=_('Order'))
    
    class Meta: 
        ordering = ['order']
        verbose_name = _('Topic')
        verbose_name_plural = _('Topics')

    def __str__(self): 
        return self.name

class Skill(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='skills')
    name = models.CharField(max_length=200, verbose_name=_('Name'))
    description = models.TextField(blank=True, verbose_name=_('Description'))
    slug = models.SlugField(unique=True)
    
    class Meta:
        verbose_name = _('Skill')
        verbose_name_plural = _('Skills')

    def __str__(self): 
        return self.name

class SubSkill(models.Model): 
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='subskills')
    name = models.CharField(max_length=200, verbose_name=_('Name'))

    class Meta:
        verbose_name = _('Sub-skill')
        verbose_name_plural = _('Sub-skills')

    def __str__(self): 
        return self.name

class Lesson(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=200, verbose_name=_('Title'))
    content = models.TextField(verbose_name=_('Content')) # Rich text HTML
    video_url = models.URLField(blank=True, verbose_name=_('Video URL'))
    order = models.PositiveIntegerField(default=0, verbose_name=_('Order'))

    class Meta: 
        ordering = ['order']
        verbose_name = _('Lesson')
        verbose_name_plural = _('Lessons')

    def __str__(self): 
        return self.title

class Example(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='examples')
    problem_text = models.TextField(verbose_name=_('Problem Text'))
    solution_text = models.TextField(verbose_name=_('Solution Text'))
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _('Example')
        verbose_name_plural = _('Examples')
