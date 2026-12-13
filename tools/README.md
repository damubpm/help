# Сборка help из навыка

Источник текста — markdown в репозитории [damubpm/skills](https://github.com/damubpm/skills), папка `references/`. Часть страниц help собирается из него автоматически, чтобы HTML и md не расходились.

## Как обновить страницу

1. Правите `references/<файл>.md` в `damubpm/skills`.
2. Рядом с `help` должна лежать копия `skills` (или укажите путь в `--skills`).
3. Запускаете:

```bash
pip install markdown
python3 tools/build_help.py --skills ../skills/references
```

Скрипт пересобирает страницы из `tools/pages.json` и общий поисковый индекс `search-index.js` по всем страницам сайта.

Проверить, что HTML не отстал от md (например перед коммитом):

```bash
python3 tools/build_help.py --skills ../skills/references --check
```

## Что где

| Файл | Назначение |
|---|---|
| `tools/pages.json` | Какие md собираются в какие HTML, короткие названия, группы навигации в шапке. |
| `tools/template_style.html`, `tools/template_script.html` | Общий стиль и скрипт поиска собранных страниц. |
| `tools/build_help.py` | Сборка страниц и `search-index.js`. |

Страницы, которых нет в `pages.json` (`lua_api.html`, `lua_modules_api.html`, `damu_environment_variables.html`, `damubpm_query_guide.html`, `damubpm_websocket_guide.html` и др.), сделаны вручную: правки в них и в соответствующий md вносятся отдельно. Новую страницу из md добавляйте в `pages.json`, а карточку — в `index.html`.

Упоминание файла в виде `` `имя.md` `` в тексте превращается в ссылку на HTML-страницу help, если такая страница есть.
