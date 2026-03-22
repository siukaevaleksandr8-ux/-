# schedule/admin.py
from django.contrib import admin
from .models import WeeklySchedule, DailyTask, PomodoroSession, ScheduleSettings

@admin.register(WeeklySchedule)
class WeeklyScheduleAdmin(admin.ModelAdmin):
    list_display = ('user', 'week_start', 'week_end', 'total_hours', 'is_active', 'generated_at')
    list_filter = ('is_active', 'week_start', 'user')
    search_fields = ('user__username',)
    date_hierarchy = 'week_start'

@admin.register(DailyTask)
class DailyTaskAdmin(admin.ModelAdmin):
    list_display = ('subject', 'title', 'user', 'date', 'start_time', 'duration', 
                    'is_completed', 'priority', 'pomodoro_count')
    list_filter = ('is_completed', 'date', 'subject', 'priority')
    search_fields = ('title', 'subject', 'description', 'user__username')
    date_hierarchy = 'date'
    ordering = ('-date', 'start_time')
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('user', 'weekly_schedule', 'subject', 'title', 'description')
        }),
        ('Время и длительность', {
            'fields': ('date', 'start_time', 'end_time', 'duration')
        }),
        ('Статус и приоритет', {
            'fields': ('priority', 'is_completed', 'completed_at', 'pomodoro_count')
        }),
    )

@admin.register(PomodoroSession)
class PomodoroSessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'start_time', 'work_duration', 'break_duration', 
                    'completed_cycles', 'total_focus_minutes', 'is_active')
    list_filter = ('is_active', 'start_time', 'user')
    search_fields = ('user__username', 'notes')
    date_hierarchy = 'start_time'
    
    readonly_fields = ('end_time', 'is_break_time')

@admin.register(ScheduleSettings)
class ScheduleSettingsAdmin(admin.ModelAdmin):
    list_display = ('user', 'preferred_start_time', 'preferred_end_time', 
                    'max_study_hours_per_day', 'include_weekends')
    search_fields = ('user__username',)