"""Модели приложения задач."""

from django.conf import settings
from django.db import models
from django.db.models import Case, F, Value, When
from django.utils import timezone


class TaskQuerySet(models.QuerySet):
    """Дополнительные операции над набором задач."""

    def for_user(self, user):
        """Возвращает только задачи указанного пользователя."""
        return self.filter(owner=user)

    def ordered(self):
        """Сортирует задачи для страницы списка.

        Сначала невыполненные, затем по убыванию приоритета, затем по
        ближайшему сроку выполнения. Задачи без срока идут в конце.
        """
        return self.annotate(
            priority_rank=Case(
                When(priority=Task.PRIORITY_HIGH, then=Value(0)),
                When(priority=Task.PRIORITY_NORMAL, then=Value(1)),
                When(priority=Task.PRIORITY_LOW, then=Value(2)),
                default=Value(3),
                output_field=models.IntegerField(),
            )
        ).order_by(
            'completed',
            'priority_rank',
            F('due_date').asc(nulls_last=True),
            '-date_added',
        )


class Task(models.Model):
    """Задача, принадлежащая одному пользователю."""

    PRIORITY_LOW = 'low'
    PRIORITY_NORMAL = 'normal'
    PRIORITY_HIGH = 'high'

    PRIORITY_CHOICES = [
        (PRIORITY_HIGH, 'Высокий'),
        (PRIORITY_NORMAL, 'Обычный'),
        (PRIORITY_LOW, 'Низкий'),
    ]

    PRIORITY_BADGES = {
        PRIORITY_HIGH: 'badge-danger',
        PRIORITY_NORMAL: 'badge-primary',
        PRIORITY_LOW: 'badge-success',
    }

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name='Владелец',
    )
    title = models.CharField('Название', max_length=200)
    description = models.TextField('Описание', blank=True)
    date_added = models.DateTimeField('Дата создания', auto_now_add=True)
    due_date = models.DateTimeField('Срок выполнения', null=True, blank=True)
    priority = models.CharField(
        'Приоритет',
        max_length=10,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_NORMAL,
    )
    completed = models.BooleanField('Выполнена', default=False)

    objects = TaskQuerySet.as_manager()

    class Meta:
        verbose_name = 'задача'
        verbose_name_plural = 'задачи'
        ordering = ['completed', '-date_added']

    def __str__(self):
        """Возвращает понятное название задачи."""
        return self.title

    @property
    def is_overdue(self):
        """Просрочена ли невыполненная задача."""
        return bool(
            self.due_date
            and not self.completed
            and self.due_date < timezone.now()
        )

    @property
    def priority_badge_class(self):
        """CSS-класс Bootstrap для значка приоритета."""
        return self.PRIORITY_BADGES.get(
            self.priority,
            'badge-secondary',
        )
