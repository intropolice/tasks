"""Автоматические тесты приложения задач."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Task

User = get_user_model()


class TaskTestBase(TestCase):
    """Общие данные для тестов задач."""

    def setUp(self):
        self.alice = User.objects.create_user(
            username='alice',
            password='AlicePass!2345',
        )
        self.bob = User.objects.create_user(
            username='bob',
            password='BobPass!2345',
        )
        self.alice_task = Task.objects.create(
            owner=self.alice,
            title='Задача Алисы',
            description='Описание задачи Алисы',
            priority=Task.PRIORITY_NORMAL,
        )
        self.bob_task = Task.objects.create(
            owner=self.bob,
            title='Задача Боба',
            description='Описание задачи Боба',
            priority=Task.PRIORITY_HIGH,
        )

    def login_alice(self):
        self.client.login(username='alice', password='AlicePass!2345')

    def login_bob(self):
        self.client.login(username='bob', password='BobPass!2345')


class AuthenticationRequiredTests(TaskTestBase):
    """Страницы с данными требуют входа."""

    def test_task_list_redirects_anonymous_user(self):
        response = self.client.get(reverse('tasks:list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('users:login'), response.url)

    def test_create_page_redirects_anonymous_user(self):
        response = self.client.get(reverse('tasks:create'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('users:login'), response.url)

    def test_edit_page_redirects_anonymous_user(self):
        response = self.client.get(
            reverse('tasks:edit', args=[self.alice_task.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('users:login'), response.url)

    def test_delete_page_redirects_anonymous_user(self):
        response = self.client.get(
            reverse('tasks:delete', args=[self.alice_task.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('users:login'), response.url)

    def test_toggle_redirects_anonymous_user(self):
        response = self.client.post(
            reverse('tasks:toggle', args=[self.alice_task.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('users:login'), response.url)

    def test_anonymous_post_cannot_create_task(self):
        response = self.client.post(
            reverse('tasks:create'),
            {'title': 'Анонимная задача'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Task.objects.filter(title='Анонимная задача').exists()
        )


class TaskListTests(TaskTestBase):
    """Список показывает только задачи владельца."""

    def test_list_contains_only_own_tasks(self):
        self.login_alice()
        response = self.client.get(reverse('tasks:list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Задача Алисы')
        self.assertNotContains(response, 'Задача Боба')
        self.assertEqual(
            list(response.context['tasks']),
            [self.alice_task],
        )

    def test_second_user_sees_only_his_tasks(self):
        self.login_bob()
        response = self.client.get(reverse('tasks:list'))

        self.assertContains(response, 'Задача Боба')
        self.assertNotContains(response, 'Задача Алисы')

    def test_ordering_puts_unfinished_high_priority_first(self):
        order_user = User.objects.create_user(
            username='order_user',
            password='OrderPass!2345',
        )
        now = timezone.now()
        normal_task = Task.objects.create(
            owner=order_user,
            title='Обычная',
            priority=Task.PRIORITY_NORMAL,
            due_date=now + timedelta(days=1),
        )
        low_task = Task.objects.create(
            owner=order_user,
            title='Низкая',
            priority=Task.PRIORITY_LOW,
        )
        high_later = Task.objects.create(
            owner=order_user,
            title='Высокая позже',
            priority=Task.PRIORITY_HIGH,
            due_date=now + timedelta(days=3),
        )
        high_soon = Task.objects.create(
            owner=order_user,
            title='Высокая скоро',
            priority=Task.PRIORITY_HIGH,
            due_date=now + timedelta(days=1),
        )
        high_without_due = Task.objects.create(
            owner=order_user,
            title='Высокая без срока',
            priority=Task.PRIORITY_HIGH,
        )
        completed_task = Task.objects.create(
            owner=order_user,
            title='Выполненная',
            priority=Task.PRIORITY_HIGH,
            completed=True,
            due_date=now - timedelta(days=1),
        )

        ordered = list(Task.objects.for_user(order_user).ordered())

        self.assertEqual(
            ordered,
            [
                high_soon,
                high_later,
                high_without_due,
                normal_task,
                low_task,
                completed_task,
            ],
        )

    def test_overdue_task_is_visually_marked(self):
        overdue_task = Task.objects.create(
            owner=self.alice,
            title='Просроченная задача',
            due_date=timezone.now() - timedelta(hours=1),
        )
        self.login_alice()
        response = self.client.get(reverse('tasks:list'))

        self.assertContains(response, 'Просроченная задача')
        self.assertContains(response, 'Просрочено')
        self.assertTrue(overdue_task.is_overdue)

    def test_completed_overdue_task_is_not_flagged_as_overdue(self):
        task = Task.objects.create(
            owner=self.alice,
            title='Старая выполненная задача',
            due_date=timezone.now() - timedelta(days=1),
            completed=True,
        )
        self.assertFalse(task.is_overdue)


class TaskCreateTests(TaskTestBase):
    """Создание задачи и назначение владельца."""

    def test_create_assigns_current_user_as_owner(self):
        self.login_alice()
        response = self.client.post(
            reverse('tasks:create'),
            {
                'title': 'Новая задача Алисы',
                'description': 'Подробное описание',
                'due_date': '2030-01-15T10:30',
                'priority': Task.PRIORITY_HIGH,
                'completed': '',
            },
        )

        self.assertRedirects(response, reverse('tasks:list'))
        task = Task.objects.get(title='Новая задача Алисы')
        self.assertEqual(task.owner, self.alice)
        self.assertEqual(task.priority, Task.PRIORITY_HIGH)
        self.assertIsNotNone(task.due_date)
        self.assertFalse(task.completed)

    def test_owner_and_date_added_cannot_be_set_from_form(self):
        self.login_alice()
        self.client.post(
            reverse('tasks:create'),
            {
                'title': 'Задача с подменой владельца',
                'description': '',
                'due_date': '',
                'priority': Task.PRIORITY_NORMAL,
                'owner': self.bob.id,
                'date_added': '2000-01-01T00:00',
            },
        )

        task = Task.objects.get(title='Задача с подменой владельца')
        self.assertEqual(task.owner, self.alice)
        self.assertNotEqual(task.date_added.year, 2000)

    def test_create_form_contains_csrf_token(self):
        self.login_alice()
        response = self.client.get(reverse('tasks:create'))
        self.assertContains(response, 'csrfmiddlewaretoken')

    def test_invalid_due_date_shows_form_error_instead_of_500(self):
        self.login_alice()
        tasks_before = Task.objects.count()

        response = self.client.post(
            reverse('tasks:create'),
            {
                'title': 'Задача с плохой датой',
                'description': '',
                'due_date': 'это-не-дата',
                'priority': Task.PRIORITY_NORMAL,
                'completed': '',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('due_date', response.context['form'].errors)
        self.assertEqual(Task.objects.count(), tasks_before)
        self.assertFalse(
            Task.objects.filter(title='Задача с плохой датой').exists()
        )

    def test_empty_title_is_rejected(self):
        self.login_alice()
        response = self.client.post(
            reverse('tasks:create'),
            {
                'title': '   ',
                'description': '',
                'due_date': '',
                'priority': Task.PRIORITY_NORMAL,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('title', response.context['form'].errors)


class TaskEditTests(TaskTestBase):
    """Редактирование и разграничение доступа."""

    def test_owner_can_edit_task(self):
        self.login_alice()
        response = self.client.post(
            reverse('tasks:edit', args=[self.alice_task.id]),
            {
                'title': 'Обновлённая задача',
                'description': 'Новое описание',
                'due_date': '2030-02-20T18:45',
                'priority': Task.PRIORITY_HIGH,
                'completed': 'on',
            },
        )

        self.assertRedirects(response, reverse('tasks:list'))
        self.alice_task.refresh_from_db()
        self.assertEqual(self.alice_task.title, 'Обновлённая задача')
        self.assertEqual(self.alice_task.priority, Task.PRIORITY_HIGH)
        self.assertTrue(self.alice_task.completed)
        self.assertIsNotNone(self.alice_task.due_date)

    def test_owner_can_open_edit_form(self):
        self.login_alice()
        response = self.client.get(
            reverse('tasks:edit', args=[self.alice_task.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Задача Алисы')

    def test_other_user_cannot_edit_task(self):
        self.login_bob()
        response = self.client.post(
            reverse('tasks:edit', args=[self.alice_task.id]),
            {
                'title': 'Взломанная задача',
                'description': '',
                'due_date': '',
                'priority': Task.PRIORITY_LOW,
            },
        )

        self.assertEqual(response.status_code, 404)
        self.alice_task.refresh_from_db()
        self.assertEqual(self.alice_task.title, 'Задача Алисы')

    def test_other_user_cannot_open_edit_form(self):
        self.login_bob()
        response = self.client.get(
            reverse('tasks:edit', args=[self.alice_task.id])
        )
        self.assertEqual(response.status_code, 404)

    def test_missing_task_returns_404(self):
        self.login_alice()
        response = self.client.get(
            reverse('tasks:edit', args=[999999])
        )
        self.assertEqual(response.status_code, 404)


class TaskDeleteTests(TaskTestBase):
    """Безопасное удаление задачи."""

    def test_owner_can_delete_task_by_post(self):
        self.login_alice()
        response = self.client.post(
            reverse('tasks:delete', args=[self.alice_task.id])
        )

        self.assertRedirects(response, reverse('tasks:list'))
        self.assertFalse(
            Task.objects.filter(id=self.alice_task.id).exists()
        )

    def test_get_request_does_not_delete_task(self):
        self.login_alice()
        response = self.client.get(
            reverse('tasks:delete', args=[self.alice_task.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Удалить задачу?')
        self.assertTrue(
            Task.objects.filter(id=self.alice_task.id).exists()
        )

    def test_delete_confirmation_contains_csrf_token(self):
        self.login_alice()
        response = self.client.get(
            reverse('tasks:delete', args=[self.alice_task.id])
        )
        self.assertContains(response, 'csrfmiddlewaretoken')

    def test_other_user_cannot_delete_task(self):
        self.login_bob()
        response = self.client.post(
            reverse('tasks:delete', args=[self.alice_task.id])
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Task.objects.filter(id=self.alice_task.id).exists()
        )

    def test_missing_task_returns_404(self):
        self.login_alice()
        response = self.client.post(
            reverse('tasks:delete', args=[999999])
        )
        self.assertEqual(response.status_code, 404)


class TaskToggleTests(TaskTestBase):
    """Переключение состояния выполнения."""

    def test_owner_can_toggle_task_state(self):
        self.login_alice()

        response = self.client.post(
            reverse('tasks:toggle', args=[self.alice_task.id])
        )
        self.assertRedirects(response, reverse('tasks:list'))
        self.alice_task.refresh_from_db()
        self.assertTrue(self.alice_task.completed)

        response = self.client.post(
            reverse('tasks:toggle', args=[self.alice_task.id])
        )
        self.assertRedirects(response, reverse('tasks:list'))
        self.alice_task.refresh_from_db()
        self.assertFalse(self.alice_task.completed)

    def test_toggle_requires_post(self):
        self.login_alice()
        response = self.client.get(
            reverse('tasks:toggle', args=[self.alice_task.id])
        )

        self.assertEqual(response.status_code, 405)
        self.alice_task.refresh_from_db()
        self.assertFalse(self.alice_task.completed)

    def test_other_user_cannot_toggle_task(self):
        self.login_bob()
        response = self.client.post(
            reverse('tasks:toggle', args=[self.alice_task.id])
        )

        self.assertEqual(response.status_code, 404)
        self.alice_task.refresh_from_db()
        self.assertFalse(self.alice_task.completed)

    def test_missing_task_returns_404(self):
        self.login_alice()
        response = self.client.post(
            reverse('tasks:toggle', args=[999999])
        )
        self.assertEqual(response.status_code, 404)
