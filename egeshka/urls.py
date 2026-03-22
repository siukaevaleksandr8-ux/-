from django.contrib import admin
from django.urls import path, include
from core import views
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(
        template_name='registration/login.html',
        redirect_authenticated_user=True
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
    path('onboarding/', views.onboarding, name='onboarding'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # МАРШРУТЫ ПРОФИЛЯ
    path('profile/', views.profile_view, name='profile'),
    path('profile/update-mood/', views.update_mood, name='update_mood'),
    path('profile/update-settings/', views.update_settings, name='update_settings'),
    path('profile/update-subjects/', views.update_subjects, name='update_subjects'),
    path('profile/update-scores/', views.update_target_scores, name='update_target_scores'),
    path('profile/stats/', views.profile_stats, name='profile_stats'),
    
    # Расписание
    path('schedule/', include('schedule.urls')),
    
    # 👇 ДОБАВЛЕНО: Трекер тем
    path('topics/', include('topics.urls')),
]

# Добавляем маршруты для медиафайлов в режиме отладки
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)