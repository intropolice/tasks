# Система управления задачами

Учебный проект на Django: пользователь регистрируется, входит в систему и
управляет только собственными задачами. Для каждой задачи хранятся название,
описание, срок выполнения, приоритет и состояние выполнения.

## Стек

- Python 3.12;
- Django 5.2 LTS;
- `django-bootstrap4` (Bootstrap 4);
- SQLite;
- Gunicorn и WhiteNoise для запуска в Docker;
- Docker Compose для развёртывания.

## Возможности

- регистрация, вход и выход (выход только POST-запросом);
- создание, редактирование и удаление задач с подтверждением;
- отметка задачи выполненной и возврат в работу;
- срок выполнения через HTML-виджет `datetime-local`;
- приоритеты «Высокий», «Обычный», «Низкий»;
- список только собственных задач;
- фильтры «Все», «Активные», «Выполненные», «Просроченные»;
- поиск по названию и описанию;
- визуальное выделение просроченных и выполненных задач;
- адаптивная вёрстка на Bootstrap 4;
- административная панель для модели `Task`;
- автоматические тесты.

## Структура проекта

```text
.
├── manage.py
├── requirements.txt
├── Dockerfile
├── compose.yaml
├── .env.example
├── .gitignore
├── .dockerignore
├── README.md
├── task_manager/          # настройки проекта
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── tasks/                 # приложение задач
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   ├── views.py
│   ├── tests.py
│   └── migrations/
├── users/                 # регистрация, вход, выход
│   ├── forms.py
│   ├── urls.py
│   ├── views.py
│   └── tests.py
└── templates/
    ├── base.html
    ├── home.html
    ├── 404.html
    ├── tasks/
    └── users/
```

## Локальный запуск

Нужен Python 3.12. Виртуальное окружение создаётся внутри проекта и не
добавляется в Git.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Приложение откроется по адресу <http://127.0.0.1:8000/>.

Для локального запуска переменные окружения не обязательны: используются
`DEBUG=True`, SQLite-файл `db.sqlite3` и разрешённые хосты `localhost`,
`127.0.0.1`. Секретный ключ по умолчанию подходит только для разработки.

Проверка проекта и тесты:

```bash
python manage.py check
python manage.py test
```

## Переменные окружения

Файл `.env` создаётся на сервере и **не загружается в Git**. Пример находится
в `.env.example`.

| Переменная | Назначение | Пример |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | секретный ключ Django | длинная случайная строка |
| `DJANGO_DEBUG` | режим отладки | `False` на сервере |
| `DJANGO_ALLOWED_HOSTS` | разрешённые хосты через запятую | `192.168.1.11,localhost,127.0.0.1` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | доверенные адреса с портом или `https://` | `http://192.168.1.11:20010` |
| `DJANGO_USE_HTTPS` | включить защищённые cookie при HTTPS | `False` или `True` |
| `SQLITE_PATH` | путь к файлу базы в контейнере | `/app/data/db.sqlite3` |
| `APP_BIND_IP` | интерфейс публикации порта | `0.0.0.0` |
| `APP_PORT` | внешний порт приложения | `20010` |

`DJANGO_ALLOWED_HOSTS` должен содержать адрес, по которому открывается сайт.
`DJANGO_CSRF_TRUSTED_ORIGINS` должен точно совпадать со схемой, хостом и портом
приложения, иначе формы завершатся ошибкой CSRF.

## Запуск через Docker Compose

```bash
cp .env.example .env
# откройте .env и задайте DJANGO_SECRET_KEY, APP_PORT,
# DJANGO_ALLOWED_HOSTS и DJANGO_CSRF_TRUSTED_ORIGINS

docker compose up -d --build
docker compose exec web python manage.py createsuperuser
docker compose ps
```

При старте контейнер автоматически применяет миграции и собирает статические
файлы, затем запускает Gunicorn на одном рабочем процессе. Приложение
открывается по адресу `http://<IP-сервера>:<APP_PORT>/`.

База данных SQLite хранится в Docker volume `task_data`, поэтому данные
сохраняются при перезапуске и пересборке контейнера. Команда
`docker compose down -v` удаляет volume вместе с данными.

Полезные команды:

```bash
docker compose logs -f web        # журнал приложения
docker compose restart web        # перезапуск
docker compose exec web python manage.py showmigrations
docker compose exec web python manage.py createsuperuser
```

## Развёртывание на учебном сервере

1. На сервере создайте каталог проекта:

   ```bash
   newproject ivanov-task-manager
   ```

   Запишите первый порт из выданного диапазона — это `APP_PORT`.

2. Загрузите код из GitHub:

   ```bash
   ssh student@192.168.1.11
   cd ~/projects/ivanov-task-manager
   git init -q
   git remote add origin https://github.com/ivanov/task_manager.git
   git pull origin HEAD
   ```

3. Откройте `.env` (`nano .env`) и добавьте значения:

   ```dotenv
   DJANGO_SECRET_KEY=длинный-уникальный-секретный-ключ
   DJANGO_DEBUG=False
   DJANGO_ALLOWED_HOSTS=192.168.1.11,localhost,127.0.0.1
   DJANGO_CSRF_TRUSTED_ORIGINS=http://192.168.1.11:20010
   DJANGO_USE_HTTPS=False
   SQLITE_PATH=/app/data/db.sqlite3
   APP_BIND_IP=0.0.0.0
   APP_PORT=20010
   ```

   Замените `20010` на выданный порт. Строки `COMPOSE_PROJECT_NAME`, `PORT1` и
   другие значения, созданные `newproject`, удалять не нужно.

4. Запустите проект:

   ```bash
   docker compose up -d --build
   docker compose ps
   docker compose exec web python manage.py createsuperuser
   ```

5. Откройте `http://192.168.1.11:<APP_PORT>/`.

После обновления кода на сервере достаточно выполнить `git pull origin HEAD`
и `docker compose up -d --build`. Миграции применятся автоматически.

При публикации через HTTPS установите `DJANGO_USE_HTTPS=True`, добавьте домен
в `DJANGO_ALLOWED_HOSTS` и укажите `https://домен` в
`DJANGO_CSRF_TRUSTED_ORIGINS`.

## Маршруты

| URL | Назначение | Доступ |
| --- | --- | --- |
| `/` | главная страница | всем |
| `/tasks/` | список задач | после входа |
| `/tasks/new/` | создание задачи | после входа |
| `/tasks/<id>/edit/` | редактирование | только владельцу |
| `/tasks/<id>/delete/` | подтверждение и удаление | только владельцу |
| `/tasks/<id>/toggle/` | смена состояния | только владельцу |
| `/users/login/` | вход | всем |
| `/users/register/` | регистрация | всем |
| `/users/logout/` | выход | после входа, только POST |
| `/admin/` | административная панель | персоналу |

## Порядок задач в списке

Сортировка выполняется в `TaskQuerySet.ordered()`:

1. невыполненные задачи раньше выполненных;
2. высокий приоритет раньше обычного и низкого;
3. внутри одинакового приоритета — ближайший срок выполнения;
4. задачи без срока выполнения — в конце;
5. при равных условиях — сначала более новые задачи.

Порядок одинаково работает после перезагрузки страницы.

## Безопасность

- все страницы с задачами защищены `login_required`;
- объект всегда получается так:
  `get_object_or_404(Task, id=task_id, owner=request.user)`;
- подстановка чужого или несуществующего ID возвращает 404;
- владелец при создании назначается из `request.user`, поля `owner` и
  `date_added` отсутствуют в `TaskForm`;
- удаление и переключение состояния выполняются только POST-запросом;
- удаление требует отдельного подтверждения;
- выход выполняется только POST-запросом;
- во всех POST-формах используется `{% csrf_token %}`;
- анонимный пользователь перенаправляется на страницу входа.

## Тесты

```bash
python manage.py test
```

Тесты находятся в `tasks/tests.py` и `users/tests.py` (39 проверок).
Они подтверждают:

- необходимость авторизации для страниц задач;
- что список содержит только задачи владельца;
- автоматическое назначение владельца при создании;
- невозможность редактировать, удалять и переключать чужую задачу;
- ответ 404 для несуществующего ID;
- переключение состояния задачи в обе стороны;
- невозможность удаления через GET;
- показ ошибки формы при некорректной дате вместо ошибки 500;
- регистрацию, вход и POST-выход.

## Принятые дополнительные решения

- кроме обязательных страниц добавлены фильтры по состоянию и поиск;
- цвета приоритетов и состояний всегда сопровождаются текстом, поэтому цвет
  не является единственным признаком;
- для даты и времени используется виджет `datetime-local` с явным списком
  поддерживаемых форматов;
- в репозиторий не входят `.venv`, `.env`, `db.sqlite3` и `staticfiles/`.
