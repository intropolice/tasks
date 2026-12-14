"""Представления приложения задач."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .forms import TaskForm
from .models import Task

STATUS_FILTERS = {'all', 'active', 'completed', 'overdue'}


def home(request):
    """Главная страница, доступная всем пользователям."""
    return render(request, 'home.html')


@login_required
def task_list(request):
    """Список задач текущего пользователя с фильтрами и поиском."""
    now = timezone.now()
    user_tasks = Task.objects.for_user(request.user)

    counts = user_tasks.aggregate(
        total=Count('id'),
        active=Count('id', filter=Q(completed=False)),
        done=Count('id', filter=Q(completed=True)),
        overdue=Count(
            'id',
            filter=Q(completed=False, due_date__lt=now),
        ),
    )

    status = request.GET.get('status', 'all')
    if status not in STATUS_FILTERS:
        status = 'all'

    tasks = user_tasks
    if status == 'active':
        tasks = tasks.filter(completed=False)
    elif status == 'completed':
        tasks = tasks.filter(completed=True)
    elif status == 'overdue':
        tasks = tasks.filter(completed=False, due_date__lt=now)

    query = request.GET.get('q', '').strip()
    if query:
        tasks = tasks.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )

    tasks = tasks.ordered()

    context = {
        'tasks': tasks,
        'counts': counts,
        'status': status,
        'query': query,
    }
    return render(request, 'tasks/task_list.html', context)


@login_required
def task_create(request):
    """Создание задачи, владельцем которой становится текущий пользователь."""
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.owner = request.user
            task.save()
            messages.success(
                request,
                f'Задача «{task.title}» создана.',
            )
            return redirect('tasks:list')
        messages.error(request, 'Исправьте ошибки в форме ниже.')
    else:
        form = TaskForm()

    context = {
        'form': form,
        'title': 'Новая задача',
        'submit_label': 'Создать задачу',
    }
    return render(request, 'tasks/task_form.html', context)


@login_required
def task_edit(request, task_id):
    """Редактирование только собственной задачи."""
    task = get_object_or_404(Task, id=task_id, owner=request.user)

    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f'Задача «{task.title}» обновлена.',
            )
            return redirect('tasks:list')
        messages.error(request, 'Исправьте ошибки в форме ниже.')
    else:
        form = TaskForm(instance=task)

    context = {
        'form': form,
        'task': task,
        'title': 'Редактирование задачи',
        'submit_label': 'Сохранить изменения',
    }
    return render(request, 'tasks/task_form.html', context)


@login_required
@require_http_methods(['GET', 'POST'])
def task_delete(request, task_id):
    """Подтверждение и удаление собственной задачи.

    GET показывает страницу подтверждения, POST выполняет удаление.
    """
    task = get_object_or_404(Task, id=task_id, owner=request.user)

    if request.method == 'POST':
        title = task.title
        task.delete()
        messages.success(request, f'Задача «{title}» удалена.')
        return redirect('tasks:list')

    return render(
        request,
        'tasks/task_confirm_delete.html',
        {'task': task},
    )


@login_required
@require_POST
def task_toggle(request, task_id):
    """Переключает состояние выполнения собственной задачи."""
    task = get_object_or_404(Task, id=task_id, owner=request.user)

    task.completed = not task.completed
    task.save(update_fields=['completed'])

    if task.completed:
        messages.success(
            request,
            f'Задача «{task.title}» отмечена выполненной.',
        )
    else:
        messages.info(
            request,
            f'Задача «{task.title}» возвращена в работу.',
        )

    return redirect('tasks:list')
