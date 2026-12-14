"""Настройки административного интерфейса задач."""

from django.contrib import admin

from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Отображение задач в административной панели."""

    list_display = (
        'title',
        'owner',
        'priority',
        'due_date',
        'completed',
        'date_added',
    )
    list_filter = ('completed', 'priority', 'owner')
    search_fields = ('title', 'description', 'owner__username')
    date_hierarchy = 'date_added'
    list_editable = ('completed',)
    ordering = ('completed', '-date_added')
