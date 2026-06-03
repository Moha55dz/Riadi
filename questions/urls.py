from django.urls import path
from . import views

urlpatterns = [
    path('diagnostic/', views.diagnostic_start, name='diagnostic_start'),
    path('diagnostic/<int:session_id>/question/', views.diagnostic_question, name='diagnostic_question'),
    path('diagnostic/<int:session_id>/submit/<int:question_id>/', views.diagnostic_submit, name='diagnostic_submit'),
    path('diagnostic/<int:session_id>/result/', views.diagnostic_result, name='diagnostic_result'),
    # Practice
    path('practice/', views.practice_session, name='practice_session'),
    path('practice/submit/<int:question_id>/', views.practice_submit, name='practice_submit'),
    path('hint/<int:question_id>/', views.get_hint, name='get_hint'),

    # Assessment
    path('assessment/', views.assessment_start, name='assessment_start'),
    path('assessment/<int:session_id>/question/', views.assessment_question, name='assessment_question'),
    path('assessment/<int:session_id>/submit/<int:question_id>/', views.assessment_submit, name='assessment_submit'),
    path('assessment/<int:session_id>/result/', views.assessment_result, name='assessment_result'),
]
