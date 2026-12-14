"""Тесты регистрации, входа и выхода."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class PublicPagesTests(TestCase):
    """Публичные страницы доступны без входа."""

    def test_home_page_is_available(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Менеджер задач')

    def test_login_page_is_available(self):
        response = self.client.get(reverse('users:login'))
        self.assertEqual(response.status_code, 200)

    def test_register_page_is_available(self):
        response = self.client.get(reverse('users:register'))
        self.assertEqual(response.status_code, 200)


class RegistrationTests(TestCase):
    """Регистрация пользователя."""

    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse('users:register'),
            {
                'username': 'new_user',
                'password1': 'StrongPass!2345',
                'password2': 'StrongPass!2345',
            },
        )

        self.assertRedirects(response, reverse('tasks:list'))
        self.assertTrue(User.objects.filter(username='new_user').exists())
        self.assertIn('_auth_user_id', self.client.session)

    def test_register_with_mismatched_passwords_shows_errors(self):
        response = self.client.post(
            reverse('users:register'),
            {
                'username': 'bad_user',
                'password1': 'StrongPass!2345',
                'password2': 'AnotherPass!2345',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='bad_user').exists())
        self.assertIn('password2', response.context['form'].errors)


class LoginLogoutTests(TestCase):
    """Вход и POST-выход."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='alice',
            password='AlicePass!2345',
        )

    def test_login_success(self):
        response = self.client.post(
            reverse('users:login'),
            {
                'username': 'alice',
                'password': 'AlicePass!2345',
            },
        )

        self.assertRedirects(response, reverse('tasks:list'))
        self.assertIn('_auth_user_id', self.client.session)

    def test_login_failure_shows_error(self):
        response = self.client.post(
            reverse('users:login'),
            {
                'username': 'alice',
                'password': 'wrong-password',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_by_get_is_not_allowed(self):
        self.client.login(username='alice', password='AlicePass!2345')
        response = self.client.get(reverse('users:logout'))

        self.assertEqual(response.status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)

    def test_logout_by_post_ends_session(self):
        self.client.login(username='alice', password='AlicePass!2345')
        response = self.client.post(reverse('users:logout'))

        self.assertRedirects(response, reverse('home'))
        self.assertNotIn('_auth_user_id', self.client.session)
