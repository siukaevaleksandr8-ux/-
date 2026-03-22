# core/views_profile.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
import json
from .models import UserProfile

@login_required
def profile_view(request):
    """Страница просмотра и редактирования профиля"""
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    # Константы для настроения
    mood_choices = [
        (1, '😢'), (2, '😔'), (3, '😐'), (4, '🙂'), (5, '😄')
    ]
    
    energy_choices = [
        (1, '😴'), (2, '😪'), (3, '😐'), (4, '😊'), (5, '🔥')
    ]
    
    if request.method == 'POST':
        # Обработка настроения
        if 'mood' in request.POST:
            mood = int(request.POST.get('mood', 3))
            energy = int(request.POST.get('energy', 3))
            
            profile.daily_mood = mood
            profile.daily_energy = energy
            profile.mood_updated = timezone.now()
            profile.save()
            
            messages.success(request, 'Настроение сохранено!')
            return redirect('profile_view')
        
        # Обработка общих настроек
        profile.grade = int(request.POST.get('grade', 11))
        profile.study_hours = int(request.POST.get('study_hours', 10))
        profile.notifications_enabled = 'notifications' in request.POST
        profile.dark_mode = 'dark_mode' in request.POST
        
        # Время напоминаний
        reminder_time = request.POST.get('reminder_time')
        if reminder_time:
            profile.daily_reminder_time = reminder_time
        
        profile.save()
        messages.success(request, 'Настройки профиля сохранены!')
        return redirect('profile_view')
    
    # Получаем список всех предметов для выбора
    all_subjects = [
        'Математика', 'Русский язык', 'Физика', 'Химия', 'Биология',
        'История', 'Обществознание', 'Информатика', 'Английский язык',
        'Литература', 'География'
    ]
    
    context = {
        'profile': profile,
        'all_subjects': all_subjects,
        'selected_subjects': profile.get_selected_subjects(),
        'target_scores': profile.get_target_scores(),
        'mood_choices': mood_choices,
        'energy_choices': energy_choices,
    }
    
    return render(request, 'core/profile.html', context)

@login_required
def update_subjects(request):
    """Обновление выбранных предметов"""
    if request.method == 'POST':
        profile = get_object_or_404(UserProfile, user=request.user)
        selected = request.POST.getlist('subjects')
        
        profile.set_selected_subjects(selected)
        profile.save()
        
        messages.success(request, f'Выбрано {len(selected)} предметов')
        return redirect('profile_view')
    
    return redirect('profile_view')

@login_required
def update_target_scores(request):
    """Обновление целевых баллов"""
    if request.method == 'POST':
        profile = get_object_or_404(UserProfile, user=request.user)
        
        scores = {}
        for subject in profile.get_selected_subjects():
            # Преобразуем название предмета для ключа
            score_key = f'score_{subject.lower().replace(" ", "_")}'
            if score_key in request.POST:
                try:
                    scores[subject] = int(request.POST[score_key])
                except:
                    scores[subject] = 80  # значение по умолчанию
        
        profile.set_target_scores(scores)
        profile.save()
        
        messages.success(request, 'Целевые баллы обновлены')
        return redirect('profile_view')
    
    return redirect('profile_view')

@login_required
def profile_stats(request):
    """Страница статистики профиля"""
    profile = get_object_or_404(UserProfile, user=request.user)
    
    # Рассчитываем статистику
    total_days = (timezone.now().date() - request.user.date_joined.date()).days
    avg_hours_per_day = profile.total_study_hours / max(total_days, 1)
    
    context = {
        'profile': profile,
        'total_days': total_days,
        'avg_hours_per_day': round(avg_hours_per_day, 1),
        'account_age': total_days,
    }
    
    return render(request, 'core/profile_stats.html', context)

@login_required
def save_mood_api(request):
    """API для сохранения настроения (для AJAX)"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            mood = data.get('mood', 3)
            energy = data.get('energy', 3)
            
            profile, created = UserProfile.objects.get_or_create(user=request.user)
            profile.daily_mood = mood
            profile.daily_energy = energy
            profile.mood_updated = timezone.now()
            profile.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Настроение сохранено',
                'mood_emoji': profile.get_mood_emoji(),
                'energy_emoji': profile.get_energy_emoji(),
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})