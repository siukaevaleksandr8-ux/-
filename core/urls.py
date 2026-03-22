from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from . import views_profile  # Добавь этот импорт!

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
    path('onboarding/', views.onboarding, name='onboarding'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Маршруты профиля
    path('profile/', views.profile_view, name='profile_view'),
    path('profile/subjects/', views_profile.update_subjects, name='update_subjects'),
    path('profile/scores/', views_profile.update_target_scores, name='update_target_scores'),
    path('profile/stats/', views_profile.profile_stats, name='profile_stats'),
    path('api/save-mood/', views_profile.save_mood_api, name='save_mood_api'),
]