# nanob0t-dashboard

Дашборд статистики каналов (Gaming / Travel). Сайт — GitHub Pages из папки `docs/`.

- `scripts/fetch_youtube.py` — раз в день забирает публичную статистику YouTube (секрет `YT_API_KEY`).
- `.github/workflows/update.yml` — расписание (06:17 МСК) и ручной запуск.
- `docs/data/insights.json` — выводы и советы (обновляет Claude).
- `docs/data/plan.json` — план выкладки: очередь, что готово, что снять (обновляет Claude). Репозиторий открытый, личного сюда не писать.
