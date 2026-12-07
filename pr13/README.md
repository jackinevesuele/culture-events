# ПР13 — представления на основе классов

«Культурный маршрут», вариант 419. Практика развивает общий Django-проект; отдельного приложения для запуска не нужно.

## Файлы и методы

| Файл / класс | Назначение |
| --- | --- |
| `agenda/views.py: HomeView` | `TemplateView`: главная, три ближайших события через `get_context_data()`. |
| `EventListView` | `ListView`: афиша, GET-фильтры и сортировка в `get_queryset()`. |
| `EventDetailView` | `DetailView`: одна карточка по `pk`, 404 при отсутствии объекта. |
| `EventCreateView`, `EventUpdateView` | `CreateView` / `UpdateView`: создание и редактирование мероприятия с проверкой прав. |
| `RecommendationListView` | Подборка по интересам, возрасту и бюджету. |
| `SavedListView`, `RecommendationDetailView`, `RecommendationUpdateView` | Список, просмотр и редактирование собственных записей. |
| `RecommendationCreateView` | Создание записи с заметкой; владелец, событие и оценка назначаются сервером. |
| `StatsView`, `InterestListView` | Статистика через `TemplateView`, интересы через `ListView`. |
| `agenda/mixins.py: DataMixin` | Заголовок `title`, `paginate_by=6`, дополнительный контекст, общий пагинатор. |
| `agenda/urls.py` | Подключение классов через `.as_view()`. |
| `templates/includes/pagination.html` | Тег `{% querystring %}` сохраняет фильтры при переходах. |
| `agenda/tests/test_views.py` | Тесты классов маршрутов, контекста, страниц, фильтров и 404. |

`get_queryset()` выбирает данные; `get_context_data()` дополняет контекст; `form_valid()` дополняет обработку правильной формы. `super()` продолжает цепочку наследования. Примесь ставится перед generic-классом, чтобы участвовать в MRO.

## Запуск

Из корня, где находится `manage.py`:

```sh
python -m pip install -r requirements.txt -r requirements-dev.txt
python tools/upgrade_legacy_users.py
python manage.py migrate
python manage.py load_demo
python manage.py setup_roles
python manage.py runserver
```

На новой базе скрипт подготовки ничего не меняет; для прежней базы ПР11 создаёт резервную копию. Подробности — [ПР14](../pr14/README.md).

## Что показывать на защите

1. `/` — главная; показать `HomeView`, `template_name` и дополнительный контекст.
2. `/events/` — афиша; показать `EventListView` и `DataMixin`. Временно изменить `paginate_by` на 2, проверить навигацию и вернуть 6.
3. Выбрать фильтр и перейти на страницу 2. Показать GET-параметры и тег `querystring`.
4. Открыть карточку события, затем URL с несуществующим `pk`: получить 404.
5. Под редактором добавить/изменить мероприятие; показать `form_class`, `form_valid()` и `get_success_url()`.
6. `/saved/` — собственные записи и их редактирование.
7. В `agenda/urls.py` показать `.as_view()` и имена маршрутов.

Для кнопок редактора зарегистрировать пользователя и выполнить `python manage.py setup_roles --editor ЛОГИН`. Это даёт права на мероприятия; `/admin/` отдельно требует `is_staff` или суперпользователя.

Если учебные даты устарели, `python manage.py load_demo --refresh-dates` переносит даты только известных демонстрационных событий относительно сегодняшнего дня.

```sh
python -m pytest agenda/tests/test_views.py -v
python -m pytest -q
python manage.py check
python manage.py makemigrations --check --dry-run
```

Roomly в методичке — пример. Здесь нет помещений и их занятости: используются мероприятия и рекомендации. Отклонение скрывает событие только из подборки этого пользователя, другим оно остаётся доступно.
