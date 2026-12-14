"""Представления регистрации, входа и выхода."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import RegisterForm


class UserLoginView(LoginView):
    """Вход в систему с перенаправлением на список задач."""

    template_name = 'users/login.html'
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(
            self.request,
            f'Вы вошли как {form.get_user().username}.',
        )
        return super().form_valid(form)


def register(request):
    """Регистрирует пользователя и сразу выполняет вход."""
    if request.user.is_authenticated:
        return redirect('tasks:list')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f'Добро пожаловать, {user.username}! Аккаунт создан.',
            )
            return redirect('tasks:list')
        messages.error(request, 'Исправьте ошибки в форме ниже.')
    else:
        form = RegisterForm()

    return render(request, 'users/register.html', {'form': form})


@login_required
@require_POST
def logout_view(request):
    """Завершает сеанс только POST-запросом."""
    logout(request)
    messages.info(request, 'Вы вышли из системы.')
    return redirect('home')
