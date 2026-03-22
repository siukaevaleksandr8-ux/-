from django.urls import path
from . import views

urlpatterns = [

    # Главная страница расписания - перенаправляем на новое расписание из topics
    path('', views.schedule_dashboard, name='schedule_dashboard'),
    
    # Генератор расписания (перенаправляем)
    path('generate/', views.schedule_generator_redirect, name='schedule_generator'),
    path('generate/api/', views.generate_schedule_api, name='generate_schedule_api'),
    
    # Управление задачами (пока заглушки)
    path('task/complete/<int:task_id>/', views.complete_task, name='complete_task'),
    path('task/edit/<int:task_id>/', views.edit_task, name='edit_task'),
    path('task/delete/<int:task_id>/', views.delete_task, name='delete_task'),
    path('task/reminder/<int:task_id>/', views.set_reminder, name='set_reminder'),
    
    # Помодоро таймер (оставляем как есть)
    path('pomodoro/', views.pomodoro_timer, name='pomodoro_timer'),
    path('pomodoro/start/', views.start_pomodoro, name='start_pomodoro'),
    path('pomodoro/complete/<int:session_id>/', views.complete_pomodoro_cycle, name='complete_pomodoro_cycle'),
    path('pomodoro/stop/<int:session_id>/', views.stop_pomodoro, name='stop_pomodoro'),
    
    # API для фронтенда
    path('api/today/', views.get_todays_schedule, name='get_todays_schedule'),
    path('api/weekly/', views.get_weekly_schedule, name='get_weekly_schedule'),
    path('api/pomodoro/stats/', views.get_pomodoro_stats, name='get_pomodoro_stats'),
]