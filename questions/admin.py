from django.contrib import admin
from .models import Question, AnswerOption

class AnswerOptionInline(admin.TabularInline):
    model = AnswerOption
    extra = 4

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    inlines = [AnswerOptionInline]
    list_filter = ('skill', 'difficulty', 'question_type')
    search_fields = ('text', 'skill__name')
