from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RoomViewSet,
    WhiteboardViewSet,
    RoomMessageViewSet,
    ParticipantViewSet
)

router = DefaultRouter()
router.register(r'rooms', RoomViewSet, basename='room')
router.register(r'whiteboards', WhiteboardViewSet, basename='whiteboard')
router.register(r'rooms/(?P<room_pk>[^/.]+)/messages', RoomMessageViewSet, basename='room-message')
router.register(r'rooms/(?P<room_pk>[^/.]+)/participants', ParticipantViewSet, basename='room-participant')

urlpatterns = [
    path('', include(router.urls)),
]
