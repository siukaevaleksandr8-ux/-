from django.contrib import admin
from .models import Section, Subtopic, UserTimeBlock, TopicStudySession

@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'order']
    list_filter = ['subject']
    search_fields = ['name']
    ordering = ['subject', 'order']

@admin.register(Subtopic)
class SubtopicAdmin(admin.ModelAdmin):
    list_display = ['title', 'section', 'theory_hours', 'practice_hours', 'order']
    list_filter = ['section__subject']
    search_fields = ['title']
    ordering = ['section', 'order']
    filter_horizontal = ['dependencies']

@admin.register(UserTimeBlock)
class UserTimeBlockAdmin(admin.ModelAdmin):
    list_display = ['user', 'get_day_display', 'start', 'end', 'type']
    list_filter = ['type', 'day']
    search_fields = ['user__username']

@admin.register(TopicStudySession)
class TopicStudySessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'start', 'end', 'type', 'completed']
    list_filter = ['type', 'completed', 'date']
    search_fields = ['user__username']