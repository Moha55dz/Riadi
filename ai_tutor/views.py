from django.shortcuts import render
from django.http import JsonResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import Conversation, Message
from .services import AITutorService
import json

@method_decorator(csrf_exempt, name='dispatch')
class ChatAPIView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        try:
            data = json.loads(request.body)
            user_message = data.get('message')
            explanation_level = data.get('level', 'step-by-step')
            mentor_mode = data.get('mentor_mode', True)

            if not user_message:
                return JsonResponse({'error': 'Message is required'}, status=400)

            # Get or create active conversation
            conversation, created = Conversation.objects.get_or_create(
                user=request.user,
                is_active=True
            )

            # Store user message
            user_msg_obj = Message.objects.create(
                conversation=conversation,
                role=Message.Role.USER,
                content=user_message
            )

            # Generate AI response
            ai_response_text = AITutorService.generate_response(
                request.user, 
                user_message, 
                conversation, 
                explanation_level, 
                mentor_mode
            )

            # Store AI message
            ai_msg_obj = Message.objects.create(
                conversation=conversation,
                role=Message.Role.ASSISTANT,
                content=ai_response_text
            )
            ai_msg_obj.set_metadata({
                'level': explanation_level,
                'mentor_mode': mentor_mode
            })
            ai_msg_obj.save()

            return JsonResponse({
                'reply': ai_response_text,
                'conversation_id': conversation.id
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

class ChatHistoryView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        conversation = Conversation.objects.filter(user=request.user, is_active=True).first()
        if not conversation:
            return JsonResponse({'messages': []})

        messages = conversation.messages.all().order_by('timestamp')
        history = [
            {
                'role': msg.role,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'metadata': msg.get_metadata()
            }
            for msg in messages
        ]
        return JsonResponse({'messages': history})

class ChatResetView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        # Mark current conversation as inactive
        Conversation.objects.filter(user=request.user, is_active=True).update(is_active=False)
        # Create a new active conversation
        Conversation.objects.create(user=request.user, is_active=True)
        return JsonResponse({'status': 'success', 'message': 'Conversation reset'})
