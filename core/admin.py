from django.contrib import admin
from .models import UserProfile, Subject

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'grade', 'study_hours', 'onboarding_completed')
    list_filter = ('grade', 'onboarding_completed', 'dark_mode')
    search_fields = ('user__username', 'user__email')

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'icon')
    search_fields = ('name', 'code')
    list_display_links = ('name',)