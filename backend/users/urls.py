from django.urls import path
from .views import (
    UserRegistrationView,
    UserLoginView,
    UserProfileView,
    UserListView,
    StudentProfileView,
    TeacherProfileView,
    LogoutView
)

urlpatterns = [
    path('register/', UserRegistrationView.as_view(), name='register'),
    path('login/', UserLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', UserProfileView.as_view(), name='profile'),
    path('student/profile/', StudentProfileView.as_view(), name='student-profile'),
    path('teacher/profile/', TeacherProfileView.as_view(), name='teacher-profile'),
    path('list/', UserListView.as_view(), name='user-list'),
]
