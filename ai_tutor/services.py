from .models import Conversation, Message
from django.utils.translation import gettext as _
from cognitive_model.models import StudentCognitiveModel
from analytics.models import StudentSkillMastery, StudentErrorProfile
from questions.models import ErrorPattern
from predictive_ai.services import PredictiveService
import json

class MemoryService:
    """
    Handles retrieval and storage of conversational context.
    Short-term memory: Last 20 messages.
    Long-term memory: Persistent summary.
    """
    @staticmethod
    def get_conversation_context(conversation):
        # 1. Fetch persistent summary
        summary = conversation.summary or _("New conversation started.")
        
        # 2. Fetch recent messages (Last 20)
        recent_messages = conversation.messages.all().order_by('-timestamp')[:20]
        recent_messages = reversed(recent_messages) # Put in chronological order
        
        history_str = ""
        for msg in recent_messages:
            role_label = "User" if msg.role == Message.Role.USER else "Assistant"
            history_str += f"{role_label}: {msg.content}\n"
            
        return {
            "summary": summary,
            "recent_history": history_str
        }

    @staticmethod
    def should_summarize(conversation):
        """Checks if we should update the summary (approximately every 10 messages)."""
        count = conversation.messages.count()
        return count >= 10 and count % 10 <= 1

class AutoSummarizer:
    """
    Generates/Updates a concise summary of the conversation.
    """
    @staticmethod
    def update_summary(conversation):
        # In a real app, we would send the full history to an LLM to generate a summary.
        # For this MVP, we will simulate a smart summary update.
        recent_msgs = conversation.messages.all().order_by('-timestamp')[:10]
        
        # Simulated logic: Extract key topics
        topics = []
        if any("algebra" in m.content.lower() for m in recent_msgs): topics.append("Algebra basics")
        if any("equation" in m.content.lower() for m in recent_msgs): topics.append("Solving equations")
        
        # Preserve core traits from current summary
        old_summary = conversation.summary
        top_str = ", ".join(topics) if topics else "general math topics"
        
        # Update summary
        new_summary = f"Student is working on {top_str}. "
        if old_summary:
            new_summary += f"Previous context: {old_summary[:200]}..."
            
        conversation.summary = new_summary
        conversation.save()

class ContextBuilder:
    @staticmethod
    def get_student_context(user):
        """
        Builds a comprehensive cognitive and mastery context for the student.
        """
        try:
            cog_model = StudentCognitiveModel.objects.get(user=user)
            masteries = StudentSkillMastery.objects.filter(user=user).select_related('skill')
            errors = StudentErrorProfile.objects.filter(user=user).select_related('error_pattern')
            
            # Integration with Predictive AI
            exam_success_prob = PredictiveService.calculate_exam_success(user)
            
            context = {
                "cognitive_metrics": {
                    "mastery_score": cog_model.mastery_score,
                    "confidence_score": cog_model.confidence_score,
                    "consistency_score": cog_model.consistency_score,
                    "frustration_risk": cog_model.frustration_risk,
                    "learning_velocity": cog_model.learning_velocity,
                    "exam_success_probability": exam_success_prob
                },
                "skills_mastery": [
                    {"skill": m.skill.name, "level": m.mastery_level}
                    for m in masteries if m.mastery_level > 0
                ],
                "weak_areas": [
                    {"skill": m.skill.name, "level": m.mastery_level}
                    for m in masteries if m.mastery_level < 50
                ],
                "error_patterns": [
                    {
                        "pattern": e.error_pattern.name,
                        "frequency": e.frequency,
                        "remediation": e.error_pattern.remediation_strategy if hasattr(e.error_pattern, 'remediation_strategy') else e.error_pattern.remediation_statagy
                    }
                    for e in errors if e.frequency > 0
                ]
            }
            return context
        except StudentCognitiveModel.DoesNotExist:
            return {"error": "Cognitive model not found"}

class ThinkingEngine:
    """
    STEP 1: INTERNAL THINKING
    Deeply analyzes the message before any reasoning or response.
    """
    @staticmethod
    def analyze(message, context):
        message = message.lower()
        cognitive = context.get('cognitive_metrics', {})
        weak_areas = [s['skill'].lower() for s in context.get('weak_areas', [])]
        
        # 1. Intent Detection
        intent = "casual_talk"
        if any(w in message for w in ["solve", "evaluate", "=", "calculate", "+", "-", "*", "/"]):
            intent = "solving_math"
        elif any(w in message for w in ["explain", "why", "how", "what is", "meaning"]):
            intent = "explanation_request"
        elif any(w in message for w in ["don't understand", "clue", "hint", "stuck"]):
            intent = "confusion"
            
        # 2. Emotional State
        emotion = "neutral"
        if any(w in message for w in ["hard", "difficult", "impossible", "hate", "ugh"]):
            emotion = "frustrated"
        elif any(w in message for w in ["interesting", "cool", "aha", "got it"]):
            emotion = "motivated"
            
        # 3. Relation to Student Profile
        is_weak_skill = any(skill in message for skill in weak_areas)
        relation = "weak_skill" if is_weak_skill else "new_concept"
        
        # 4. Concept Difficulty (Inferred from mastery)
        mastery = cognitive.get('mastery_score', 0)
        difficulty = "basic"
        if mastery > 70: difficulty = "advanced"
        elif mastery > 40: difficulty = "intermediate"

        return {
            "intent": intent,
            "emotion": emotion,
            "difficulty": difficulty,
            "relation": relation,
            "frustration_risk": cognitive.get('frustration_risk', 0)
        }

class PedagogicalReasoner:
    """
    STEP 2: REASONING DECISION
    Decides on the strategy based on the initial analysis.
    """
    @staticmethod
    def reason(analysis, mentor_mode):
        strategy = "conceptual_explanation"
        tone = "patient"
        depth = "step-by-step"
        encouragement_needed = False

        # Decide strategy
        if mentor_mode:
            if analysis['intent'] == "solving_math":
                strategy = "hint-based"
            elif analysis['intent'] == "confusion":
                strategy = "scaffolding"
        
        # Decide tone
        if analysis['emotion'] == "frustrated" or analysis['frustration_risk'] > 0.7:
            tone = "empathetic"
            encouragement_needed = True
        elif analysis['emotion'] == "motivated":
            tone = "challenging"

        # Decide depth
        if analysis['difficulty'] == "basic":
            depth = "beginner-analogy"
        elif analysis['difficulty'] == "advanced":
            depth = "fast-track"

        return {
            "strategy": strategy,
            "tone": tone,
            "depth": depth,
            "encouragement_needed": encouragement_needed
        }

class PromptManager:
    @staticmethod
    def get_system_prompt(context, memory, analysis, reasoning, language='en'):
        """
        Ultra-efficient pedagogical prompt. Distills student state into token-sparse markers.
        """
        # Distilled cognitive marker
        cog = context.get('cognitive_metrics', {})
        marker = f"STU|M:{cog.get('mastery_score')}|C:{cog.get('confidence_score')}|F:{cog.get('frustration_risk')}"
        
        lang_prompt = "RESPONSE: ARABIC ONLY" if language == 'ar' else "RESPONSE: ENGLISH ONLY"
        
        prompt = f"""MOALMI AI TUTOR | {marker} | {lang_prompt}
PEDAGOGY: {reasoning['strategy']} | TONE: {reasoning['tone']}
EMOTIVE ANALYSIS: {analysis['emotion']}

HIST_SUMMARY: {memory['summary'][:300]}
RECENT_LOGS:
{memory['recent_history'][-1500:]}

SYSTEM_INVARIANT:
1. Socratic/Scaffolding only. No answers.
2. Brief, human-like, encouraging.
3. Use context to guide, don't repeat it.
"""
        return prompt

class AITutorService:
    @staticmethod
    def generate_response(user, user_message, conversation, explanation_level='step-by-step', mentor_mode=True):
        """
        The Intelligent Memory-Aware Pipeline.
        """
        # 1. Load Cognitive Context
        context = ContextBuilder.get_student_context(user)
        
        # 2. Load Conversational Memory (Summary + Recent)
        memory = MemoryService.get_conversation_context(conversation)
        
        # 3. STEP 1: THINKING (Analyze)
        analysis = ThinkingEngine.analyze(user_message, context)
        
        # 4. STEP 2: REASONING (Pedagogical Choice)
        reasoning = PedagogicalReasoner.reason(analysis, mentor_mode)
        
        # 5. STEP 3: RESPOND (Personalized Answer)
        is_arabic = any('\u0600' <= c <= '\u06FF' for c in user_message)
        language = 'ar' if is_arabic else 'en'
        
        system_prompt = PromptManager.get_system_prompt(context, memory, analysis, reasoning, language)
        
        # Check if we should update the long-term summary
        if MemoryService.should_summarize(conversation):
            AutoSummarizer.update_summary(conversation)
        
        # Simulate final generation based on the enriched context
        return AITutorService._get_reasoned_response(user_message, analysis, reasoning, language)

    @staticmethod
    def _get_reasoned_response(message, analysis, reasoning, language):
        strategy = reasoning['strategy']
        tone = reasoning['tone']
        emotion = analysis['emotion']
        intent = analysis['intent']
        
        # Simulated "Generative" response logic to feel less scripted
        if language == 'ar':
            # Basic empathetic prefixes
            pref = ""
            if reasoning['encouragement_needed']:
                pref = "أهلاً بك! لا تقلق، " if emotion == "frustrated" else "رائع جداً! "
            
            if intent == "solving_math":
                if strategy == "hint-based":
                    return f"{pref}قبل أن نصل للحل النهائي، ما رأيك لو فكرنا في الخطوة الأولى هنا؟ ماذا نفعل حيال الرقم الموجود بجانب 'س'؟"
                return f"{pref}حسناً، دعنا نحل هذه المعادلة معاً خطوة بخطوة."
            
            if intent == "explanation_request":
                return f"{pref}بالتأكيد! تخيل أن الرياضيات مثل بناء بيت، نحتاج لأساس قوي. هذا المفهوم ببساطة هو..."
            
            if intent == "confusion":
                return f"{pref}لا بأس، الطبيعي أن نشعر ببعض الغموض أحياناً. دعنا نبسط الأمر وننظر إليه من زاوية أخرى."
            
            return f"{pref}أنا هنا معك، هل تود أن نتناول موضوعاً معيناً في الرياضيات الآن؟"
        else:
            pref = ""
            if reasoning['encouragement_needed']:
                pref = "Hey there! Don't worry, " if emotion == "frustrated" else "That's the spirit! "
            
            if intent == "solving_math":
                if strategy == "hint-based":
                    return f"{pref}Before we jump to the answer, what do you think should be our first move to isolate the variable?"
                return f"{pref}Got it. Let's break this equation down into simple steps together."
            
            if intent == "explanation_request":
                return f"{pref}I'd love to explain that! Think of it like a game where every rule helps you reach the next level. Basically..."
            
            if intent == "confusion":
                return f"{pref}It's totally fine to feel stuck! Let's take a deep breath and look at it one piece at a time."
            
            return f"{pref}I'm here for you! Ready to dive into some math or have a question about something else?"

    @staticmethod
    def generate_challenge(user, context):
        weak_skills = context.get('weak_areas', [])
        skill_name = weak_skills[0]['skill'] if weak_skills else _("Math Logic")

        challenge = {
            "question": _("Quick challenge on %(skill)s: If 3x = 12, what is x?") % {'skill': skill_name},
            "answer": "4",
            "explanation": _("We divide both sides by 3 to find x = 4.")
        }
        return challenge
