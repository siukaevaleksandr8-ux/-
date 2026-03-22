from django.urls import path
from . import views

app_name = 'topics'

urlpatterns = [
    path('', views.TopicListView.as_view(), name='list'),
    path('subject/<int:pk>/', views.SubjectDetailView.as_view(), name='subject_detail'),
    path('subtopic/<int:pk>/', views.TopicDetailView.as_view(), name='topic_detail'),
    path('subtopic/<int:pk>/toggle/', views.toggle_topic, name='toggle_topic'),  # ДОБАВЛЕНО!
    path('schedule/onboarding/', views.ScheduleOnboardingView.as_view(), name='schedule_onboarding'),
    path('schedule/', views.ScheduleView.as_view(), name='schedule'),
    path('generate/', views.GenerateScheduleView.as_view(), name='generate_schedule'),
    path('stats/', views.TopicStatsView.as_view(), name='stats'),
]