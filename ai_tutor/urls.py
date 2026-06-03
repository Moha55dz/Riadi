from django.urls import path
from .views import ChatAPIView, ChatHistoryView, ChatResetView

urlpatterns = [
    path('chat/', ChatAPIView.as_view(), name='ai_chat_api'),
    path('history/', ChatHistoryView.as_view(), name='ai_chat_history'),
    path('reset/', ChatResetView.as_view(), name='ai_chat_reset'),
]
