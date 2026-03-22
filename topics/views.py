from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, TemplateView
from django.http import JsonResponse
from django.db.models import Count, Q
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.contrib import messages
import json
from datetime import date, datetime, timedelta
import random

from .models import Section, Subtopic, UserTimeBlock, TopicStudySession, UserExam
from core.models import UserProfile, Subject


class TopicListView(LoginRequiredMixin, ListView):
    """Список предметов с прогрессом"""
    model = Subject
    template_name = 'topics/list.html'
    context_object_name = 'subjects'

    def get_queryset(self):
        return Subject.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        subjects_data = []
        for subject in context['subjects']:
            sections = Section.objects.filter(subject=subject)
            total = Subtopic.objects.filter(section__in=sections).count()
            completed = TopicStudySession.objects.filter(
                user=user,
                subtopic__section__in=sections,
                completed=True,
                type='theory'
            ).count()

            subjects_data.append({
                'subject': subject,
                'total': total,
                'completed': completed,
                'progress': int((completed / total * 100)) if total > 0 else 0
            })

        context['subjects_data'] = subjects_data

        total_all = Subtopic.objects.count()
        completed_all = TopicStudySession.objects.filter(
            user=user,
            completed=True,
            type='theory'
        ).count()

        context['total_progress'] = {
            'total': total_all,
            'completed': completed_all,
            'percent': int((completed_all / total_all * 100)) if total_all > 0 else 0
        }

        return context


class ScheduleView(LoginRequiredMixin, TemplateView):
    """Страница с расписанием занятий"""
    template_name = 'schedule/schedule.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Получаем уже сгенерированные занятия
        sessions = TopicStudySession.objects.filter(
            user=user
        ).order_by('date', 'start').select_related('subtopic__section__subject')
        
        context['sessions'] = sessions
        context['has_schedule'] = sessions.exists()
        
        # Получаем информацию об экзаменах
        exams = UserExam.objects.filter(user=user).select_related('subject')
        context['exams'] = exams
        
        return context


class SubjectDetailView(LoginRequiredMixin, DetailView):
    """Детальная страница предмета с разделами и темами"""
    model = Subject
    template_name = 'topics/subject_detail.html'
    context_object_name = 'subject'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        sections = Section.objects.filter(subject=self.object).prefetch_related('subtopics')

        sections_data = []
        total_completed = 0
        total_topics = 0
        
        for section in sections:
            subtopics = section.subtopics.all()
            subtopics_data = []
            section_completed = 0
            
            for subtopic in subtopics:
                completed = TopicStudySession.objects.filter(
                    user=user,
                    subtopic=subtopic,
                    completed=True
                ).exists()
                subtopics_data.append({
                    'subtopic': subtopic,
                    'completed': completed
                })
                if completed:
                    section_completed += 1
            
            section_total = subtopics.count()
            total_topics += section_total
            total_completed += section_completed
            
            sections_data.append({
                'section': section,
                'subtopics': subtopics_data,
                'total': section_total,
                'completed': section_completed,
                'progress': int((section_completed / section_total * 100)) if section_total > 0 else 0
            })

        context['sections'] = sections_data
        
        # Добавляем общий прогресс по предмету
        context['subject_progress'] = {
            'total': total_topics,
            'completed': total_completed,
            'percent': int((total_completed / total_topics * 100)) if total_topics > 0 else 0
        }
        
        return context


class TopicDetailView(LoginRequiredMixin, DetailView):
    """Детальная страница подтемы"""
    model = Subtopic
    template_name = 'topics/topic_detail.html'
    context_object_name = 'subtopic'




class ScheduleOnboardingView(LoginRequiredMixin, TemplateView):
    """Анкета для ввода расписания (больше не используется)"""
    
    def get(self, request, *args, **kwargs):
        messages.info(request, 'Расписание настраивается в онбординге')
        return redirect('topics:schedule')
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        # Очищаем старые блоки
        UserTimeBlock.objects.filter(user=request.user).delete()

        # Сохраняем новые
        blocks = json.loads(request.POST.get('blocks', '[]'))
        for block in blocks:
            UserTimeBlock.objects.create(
                user=request.user,
                day=block['day'],
                start=block['start'],
                end=block['end'],
                type=block['type'],
                description=block.get('description', '')
            )

        messages.success(request, 'Расписание сохранено!')
        return redirect('topics:schedule')


class TopicStatsView(LoginRequiredMixin, TemplateView):
    """Статистика по темам"""
    template_name = 'topics/stats.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        subjects = Subject.objects.all()
        stats = []
        for subject in subjects:
            sections = Section.objects.filter(subject=subject)
            total = Subtopic.objects.filter(section__in=sections).count()
            completed = TopicStudySession.objects.filter(
                user=user,
                subtopic__section__in=sections,
                completed=True
            ).count()

            stats.append({
                'subject': subject,
                'total': total,
                'completed': completed,
                'percent': int((completed / total * 100)) if total > 0 else 0
            })

        context['subject_stats'] = stats
        return context


def get_free_slots(user, start_date, end_date):
    """Получить все свободные слоты пользователя на период"""
    time_blocks = UserTimeBlock.objects.filter(user=user)
    free_slots = []
    
    current_date = start_date
    while current_date <= end_date:
        day = current_date.weekday()  # 0-6 (Пн-Вс)
        
        # Занятые блоки в этот день
        busy_blocks = list(time_blocks.filter(day=day).order_by('start'))
        
        # Рабочее время с 8:00 до 22:00
        day_start = datetime.combine(current_date, datetime.min.time()).replace(hour=8)
        day_end = datetime.combine(current_date, datetime.min.time()).replace(hour=22)
        
        # Если нет занятых блоков — весь день свободен
        if not busy_blocks:
            free_slots.append({
                'date': current_date,
                'start': day_start.time(),
                'end': day_end.time(),
                'duration': (day_end - day_start).seconds / 3600
            })
            current_date += timedelta(days=1)
            continue
        
        # Находим свободные промежутки между занятыми блоками
        last_end = day_start
        for block in busy_blocks:
            block_start = datetime.combine(current_date, block.start)
            block_end = datetime.combine(current_date, block.end)
            
            if last_end < block_start:
                # Есть свободный промежуток
                duration = (block_start - last_end).seconds / 3600
                if duration >= 1.0:  # Минимум 1 час
                    free_slots.append({
                        'date': current_date,
                        'start': last_end.time(),
                        'end': block_start.time(),
                        'duration': duration
                    })
            last_end = max(last_end, block_end)
        
        # После последнего занятого блока до конца дня
        if last_end < day_end:
            duration = (day_end - last_end).seconds / 3600
            if duration >= 1.0:
                free_slots.append({
                    'date': current_date,
                    'start': last_end.time(),
                    'end': day_end.time(),
                    'duration': duration
                })
        
        current_date += timedelta(days=1)
    
    return free_slots


@login_required
def generate_schedule_algorithm(request):
    """Алгоритм генерации расписания"""
    user = request.user
    
    # Проверяем наличие данных
    if not UserTimeBlock.objects.filter(user=user).exists():
        messages.error(request, 'Сначала заполните расписание в онбординге')
        return redirect('topics:schedule_onboarding')
    
    if not UserExam.objects.filter(user=user).exists():
        messages.error(request, 'Сначала выберите предметы в онбординге')
        return redirect('onboarding')
    
    # Получаем экзамены пользователя
    exams = UserExam.objects.filter(user=user)
    if not exams.exists():
        messages.error(request, 'У вас нет выбранных экзаменов')
        return redirect('onboarding')
    
    # Определяем самую раннюю дату экзамена
    earliest_exam = exams.earliest('exam_date')
    exam_date = earliest_exam.exam_date
    ready_months = earliest_exam.ready_months
    
    # Дата завершения теории (за N месяцев до экзамена)
    theory_deadline = exam_date - timedelta(days=30 * ready_months)
    if theory_deadline < date.today():
        theory_deadline = exam_date - timedelta(days=30)
    
    # Получаем все подтемы
    all_subtopics = list(Subtopic.objects.all().order_by('section__order', 'order'))
    
    if not all_subtopics:
        messages.error(request, 'В системе пока нет тем для изучения')
        return redirect('topics:schedule')
    
    # Очищаем старые занятия
    TopicStudySession.objects.filter(user=user).delete()
    
    # Получаем свободные слоты до дедлайна
    free_slots = get_free_slots(user, date.today(), theory_deadline)
    
    if not free_slots:
        messages.error(request, 'Нет свободного времени для занятий')
        return redirect('topics:schedule')
    
    # Сортируем слоты по дате
    free_slots.sort(key=lambda x: (x['date'], x['start']))
    
    # Распределяем темы по слотам
    sessions_created = 0
    for i, subtopic in enumerate(all_subtopics):
        if i >= len(free_slots):
            break
        
        slot = free_slots[i]
        
        # Создаем занятие
        TopicStudySession.objects.create(
            user=user,
            subtopic=subtopic,
            date=slot['date'],
            start=slot['start'],
            end=slot['end'],
            type='theory',
            completed=False
        )
        sessions_created += 1
    
    # Если остались темы, распределяем по уже использованным дням
    if sessions_created < len(all_subtopics):
        # Группируем слоты по дням
        slots_by_day = {}
        for slot in free_slots:
            day_key = slot['date'].isoformat()
            if day_key not in slots_by_day:
                slots_by_day[day_key] = []
            slots_by_day[day_key].append(slot)
        
        # Добавляем оставшиеся темы в те же дни
        remaining = all_subtopics[sessions_created:]
        for i, subtopic in enumerate(remaining):
            day_key = list(slots_by_day.keys())[i % len(slots_by_day)]
            day_slots = slots_by_day[day_key]
            slot = day_slots[i % len(day_slots)]
            
            TopicStudySession.objects.create(
                user=user,
                subtopic=subtopic,
                date=slot['date'],
                start=slot['start'],
                end=slot['end'],
                type='theory',
                completed=False
            )
    
    messages.success(request, f'Расписание успешно сгенерировано! {len(all_subtopics)} тем распределено.')
    return redirect('topics:schedule')
@login_required
@require_POST
def toggle_topic(request, pk):
    """Отметить тему как изученную/неизученную"""
    try:
        subtopic = get_object_or_404(Subtopic, pk=pk)
        
        # Получаем или создаем запись о прогрессе
        session, created = TopicStudySession.objects.get_or_create(
            user=request.user,
            subtopic=subtopic,
            defaults={
                'completed': True,
                'type': 'theory'
            }
        )
        
        # Если запись уже была, переключаем статус
        if not created:
            session.completed = not session.completed
            session.save()
        
        # Получаем обновленную статистику по разделу
        section = subtopic.section
        section_topics = Subtopic.objects.filter(section=section)
        section_completed = TopicStudySession.objects.filter(
            user=request.user,
            subtopic__in=section_topics,
            completed=True
        ).count()
        section_total = section_topics.count()
        
        # Получаем обновленную статистику по всему предмету
        subject = section.subject
        all_sections = Section.objects.filter(subject=subject)
        all_topics = Subtopic.objects.filter(section__in=all_sections)
        subject_completed = TopicStudySession.objects.filter(
            user=request.user,
            subtopic__in=all_topics,
            completed=True
        ).count()
        subject_total = all_topics.count()
        
        return JsonResponse({
            'success': True,
            'completed': session.completed,
            'section_progress': {
                'completed': section_completed,
                'total': section_total,
                'percent': int((section_completed / section_total * 100)) if section_total > 0 else 0
            },
            'subject_progress': {
                'completed': subject_completed,
                'total': subject_total,
                'percent': int((subject_completed / subject_total * 100)) if subject_total > 0 else 0
            },
            'message': 'Тема отмечена как изученная' if session.completed else 'Тема отмечена как не изученная'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


class GenerateScheduleView(LoginRequiredMixin, TemplateView):
    """Генерация расписания"""
    template_name = 'schedule/generate.html'
    
    def get(self, request, *args, **kwargs):
        return generate_schedule_algorithm(request)