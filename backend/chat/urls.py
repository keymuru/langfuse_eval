from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r"conversations", views.ConversationViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("agents/", views.list_agents, name="list-agents"),
    path("stream/", views.stream_chat, name="stream-chat"),
]
