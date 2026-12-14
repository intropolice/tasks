"""Формы приложения задач."""

from django import forms

from .models import Task


class TaskForm(forms.ModelForm):
    """Форма создания и редактирования задачи.

    Поля owner и date_added намеренно отсутствуют: владельца назначает
    представление, а дата создания заполняется автоматически.
    """

    class Meta:
        model = Task
        fields = (
            'title',
            'description',
            'due_date',
            'priority',
            'completed',
        )
        widgets = {
            'due_date': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'description': forms.Textarea(attrs={'rows': 4}),
        }
        labels = {
            'title': 'Название',
            'description': 'Описание',
            'due_date': 'Срок выполнения',
            'priority': 'Приоритет',
            'completed': 'Задача выполнена',
        }
        help_texts = {
            'due_date': 'Необязательное поле. Укажите дату и время.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Браузер отправляет значение datetime-local в формате ISO 8601
        # с буквой T. Добавляем поддерживаемые варианты явно.
        self.fields['due_date'].input_formats = [
            '%Y-%m-%dT%H:%M',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%d',
        ]

    def clean_title(self):
        """Убирает лишние пробелы и не разрешает пустое название."""
        title = self.cleaned_data['title'].strip()
        if not title:
            raise forms.ValidationError('Название задачи не может быть пустым.')
        return title
