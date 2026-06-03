from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import Question, AnswerOption
from analytics.models import DiagnosticSession, QuestionResponse, AssessmentSession
from curriculum.models import Skill
from adaptive_engine.services import AdaptiveEngine
from analytics.gamification import GamificationService
import random

from .services import QuestionService

@login_required
def diagnostic_start(request):
    """Initializes or resumes a diagnostic session."""
    session = QuestionService.get_or_create_diagnostic_session(request.user)
    return redirect('diagnostic_question', session_id=session.id)

@login_required
def diagnostic_question(request, session_id):
    """Renders the next question in the diagnostic test."""
    session = get_object_or_404(DiagnosticSession, id=session_id, user=request.user)
    
    if session.is_completed:
        return redirect('diagnostic_result', session_id=session.id)
    
    question = QuestionService.get_next_diagnostic_question(session)
    if not question:
        # If no more questions, results are ready (service handles completion status)
        return redirect('diagnostic_result', session_id=session.id)
        
    options = list(question.options.all())
    random.shuffle(options)

    return render(request, 'questions/diagnostic_question.html', {
        'session': session,
        'question': question,
        'options': options,
        'progress': session.responses.count() + 1,
        'total': 20
    })

@login_required
def diagnostic_submit(request, session_id, question_id):
    """Processes a diagnostic answer submission."""
    if request.method != 'POST':
        return redirect('diagnostic_question', session_id=session_id)
        
    session = get_object_or_404(DiagnosticSession, id=session_id, user=request.user)
    question = get_object_or_404(Question, id=question_id)
    
    selected_option_id = request.POST.get('option')
    if not selected_option_id:
        return redirect('diagnostic_question', session_id=session_id)
        
    time_taken = int(request.POST.get('time_taken', 0))
    result = QuestionService.process_diagnostic_answer(session, question, int(selected_option_id), time_taken)
    
    if result['status'] == 'completed':
        return redirect('diagnostic_result', session_id=session.id)
            
    return redirect('diagnostic_question', session_id=session.id)

@login_required
def diagnostic_result(request, session_id):
    """Displays the result of a completed diagnostic session."""
    session = get_object_or_404(DiagnosticSession, id=session_id, user=request.user)
    stats = QuestionService.get_diagnostic_stats(session)
    
    return render(request, 'questions/diagnostic_result.html', {
        'session': session,
        **stats
    })

@login_required
def practice_session(request):
    """Renders a personalized practice session question."""
    question = QuestionService.select_practice_question(request.user)
    
    if question == "BREAK_SUGGESTED":
        return render(request, 'questions/practice_break.html')
    
    if not question:
        return render(request, 'questions/practice_empty.html')
        
    options = list(question.options.all())
    random.shuffle(options)

    return render(request, 'questions/practice.html', {
        'question': question,
        'options': options,
    })

@login_required
def practice_submit(request, question_id):
    """Processes a practice answer submission."""
    if request.method != 'POST':
        return redirect('practice_session')
        
    question = get_object_or_404(Question, id=question_id)
    selected_option_id = request.POST.get('option')
    
    if not selected_option_id:
        return redirect('practice_session')
        
    result = QuestionService.process_practice_answer(request.user, question, int(selected_option_id))
    
    return render(request, 'questions/practice_feedback.html', {
        'question': question,
        'selected_option': result['selected_option'],
        'is_correct': result['is_correct'],
        'explanation': question.text, # Future: Dynamic explanation
        'new_mastery': result['new_mastery_level']
    })

@login_required
def get_hint(request, question_id):
    from cognitive_model.services import CognitiveModelService
    from .models import QuestionHint
    
    question = get_object_or_404(Question, id=question_id)
    cog_model = CognitiveModelService.get_or_create_model(request.user)
    
    # Determine which hint to show next
    hint_order = int(request.GET.get('order', 1))
    
    # Adaptive Rules:
    # If frustration_risk is high, skip to stronger hints (Level 2+) earlier
    if cog_model.frustration_risk > 0.6 and hint_order == 1:
        hint_order = 2 
        
    hint = QuestionHint.objects.filter(question=question, order=hint_order).first()
    
    # If requested hint level doesn't exist, get the last one
    if not hint:
        hint = QuestionHint.objects.filter(question=question).order_by('-order').first()
    
    next_order = hint.order + 1 if hint else None
    has_next = QuestionHint.objects.filter(question=question, order=next_order).exists() if next_order else False
    
    # Update Confidence (asking for hint lowers confidence slightly)
    cog_model.confidence_score = max(0.0, cog_model.confidence_score - 2.0)
    cog_model.save()
    
    return render(request, 'questions/partials/hint_card.html', {
        'hint': hint,
        'next_order': (hint.order + 1) if has_next else None,
        'question': question
    })

# --- Assessment Views ---

@login_required
def assessment_start(request):
    """Initializes or resumes an independent assessment session."""
    session = QuestionService.get_or_create_assessment_session(request.user)
    return redirect('assessment_question', session_id=session.id)

@login_required
def assessment_question(request, session_id):
    """Renders the next question in the assessment test."""
    session = get_object_or_404(AssessmentSession, id=session_id, user=request.user)
    
    if session.is_completed:
        return redirect('assessment_result', session_id=session.id)
    
    question = QuestionService.get_next_assessment_question(session)
    if not question:
        # If no more questions, results are ready (service handles completion status)
        return redirect('assessment_result', session_id=session.id)
        
    options = list(question.options.all())
    random.shuffle(options)

    return render(request, 'questions/assessment_question.html', {
        'session': session,
        'question': question,
        'options': options,
        'progress': session.responses.count() + 1,
        'total': 20
    })

@login_required
def assessment_submit(request, session_id, question_id):
    """Processes an assessment answer submission."""
    if request.method != 'POST':
        return redirect('assessment_question', session_id=session_id)
        
    session = get_object_or_404(AssessmentSession, id=session_id, user=request.user)
    question = get_object_or_404(Question, id=question_id)
    
    selected_option_id = request.POST.get('option')
    if not selected_option_id:
        return redirect('assessment_question', session_id=session_id)
        
    time_taken = int(request.POST.get('time_taken', 0))
    result = QuestionService.process_assessment_answer(session, question, int(selected_option_id), time_taken)
    
    if result['status'] == 'completed':
        return redirect('assessment_result', session_id=session.id)
            
    return redirect('assessment_question', session_id=session.id)

@login_required
def assessment_result(request, session_id):
    """Displays the result of a completed assessment session."""
    session = get_object_or_404(AssessmentSession, id=session_id, user=request.user)
    stats = QuestionService.get_assessment_stats(session)
    
    return render(request, 'questions/assessment_result.html', {
        'session': session,
        **stats
    })
