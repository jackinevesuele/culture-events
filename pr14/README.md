# ПР14 — пользователи и доступ

Вариант 419: культурные мероприятия. Пользователю принадлежат профиль и записи рекомендаций; общая афиша редактируется по разрешениям.

| Файл | Назначение |
| --- | --- |
| `users/models.py` | `User(AbstractUser)`, свойство `display_name`. |
| `users/forms.py` | Регистрация с проверкой email, профиль без редактирования логина, форма входа и формы админки. |
| `users/views.py` | `RegisterView(CreateView)`, страница успеха, редактирование текущего аккаунта. |
| `users/admin.py` | `UserAdmin`, профиль `Visitor` в inline. |
| `users/context_processors.py` | Доступность общего обзора в навигации. |
| `users/management/commands/setup_roles.py` | Создание групп и назначение прав по логину. |
| `agenda/views.py` | LoginRequiredMixin, PermissionRequiredMixin, фильтрация по владельцу, POST для изменений. |
| `agenda/models.py` | `for_user()`, право `agenda.review_recommendation`, комментарии. |
| `agenda/urls.py` | Вход/выход, смена и восстановление пароля через стандартные представления Django. |
| `templates/registration/` | Формы, страницы успеха и письмо восстановления. |
| `culture_events/settings.py` | AUTH_USER_MODEL, почта в `mail_outbox/`, контекстный процессор, обработчик CSRF. |
| `tools/upgrade_legacy_users.py` | Подготовка старой SQLite без потери записей. |

Пароль хешируется Django. Смена проверяет старый пароль и сохраняет сессию. Восстановление использует одноразовый токен, не раскрывает существование email. Учебная почта сохраняется в файлы `mail_outbox/`, во внешний почтовый ящик не отправляется.

## Запуск

```sh
python -m pip install -r requirements.txt -r requirements-dev.txt
python tools/upgrade_legacy_users.py
python manage.py migrate
python manage.py load_demo
python manage.py setup_roles
python manage.py runserver
```

`/account/signup/` — регистрация; `/account/login/` — вход; `/account/` — аккаунт; `/account/profile/` — возраст, бюджет, интересы; `/account/password/change/` — смена; `/account/password/reset/` — восстановление; `/saved/` — личные записи.

Зарегистрируйте двух пользователей. Первый сохраняет событие с заметкой. Второй не видит запись в своём списке; прямые обращения к чужому `pk` на просмотр, изменение и отклонение дают 404. Владелец назначается сервером, поля владельца нет в форме.

```sh
python manage.py setup_roles --editor ЛОГИН
python manage.py setup_roles --reviewer ЛОГИН
```

Редактор получает `add_event`, `change_event`, `view_event`. Куратор получает собственное право `review_recommendation` и общий обзор `/recommendations/review/`, где чужие личные заметки не раскрываются. Права также назначаются в админке. Прямое назначение `user.user_permissions.add(permission)` проверяется в `users/tests/test_permissions.py`.

## Переход со старой базы

Остановите сервер. Скрипт `python tools/upgrade_legacy_users.py` проверяет таблицы и внешние ключи, делает `db.before_users_ДАТА.sqlite3` и отмечает эквивалентное начальное состояние `users.User`. Модель сохраняет таблицу `auth_user` и все прежние поля/M2M-связи. Затем обычный `migrate` добавляет новые поля/таблицы. `users/0002` сохраняет старые идентификаторы разрешений и журнала админки. Старые миграции и база не удаляются. Повторный запуск ничего не меняет. На новой базе достаточно `migrate`.

```sh
python -m pytest users agenda/tests/test_access.py -v
python manage.py check
python manage.py makemigrations --check --dry-run
```
