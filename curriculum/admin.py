from django.contrib import admin
from .models import Subject, Unit, Topic, Skill, SubSkill, Lesson, Example

class UnitInline(admin.TabularInline):
    model = Unit
    extra = 1

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    inlines = [UnitInline]
    prepopulated_fields = {'slug': ('name',)}

class TopicInline(admin.TabularInline):
    model = Topic
    extra = 1

@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    inlines = [TopicInline]
    list_filter = ('subject',)

class SkillInline(admin.TabularInline):
    model = Skill
    prepopulated_fields = {'slug': ('name',)}
    extra = 1

@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    inlines = [SkillInline]
    list_filter = ('unit__subject', 'unit')

class SubSkillInline(admin.TabularInline):
    model = SubSkill
    extra = 1

@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    inlines = [SubSkillInline]
    search_fields = ('name',)

class ExampleInline(admin.StackedInline):
    model = Example
    extra = 1

@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    inlines = [ExampleInline]
    list_filter = ('topic',)
