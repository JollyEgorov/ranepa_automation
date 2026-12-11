# domain/statuses.py
"""Статусы, группировка, summarize, сортировки."""

from datetime import datetime, timedelta

STATE_MAP_NUMERIC = {
    "-2": "Зарегистрирован", "-1": "Авторизация", "0": "Назначен",
    "1": "Требуется обработка", "2": "В работе", "3": "Отложен",
    "4": "Требуются уточнения", "5": "Передано в разработку",
    "6": "Внешняя обработка", "7": "Завершен", "8": "Отклонено пользователем",
    "10": "Закрыт", "11": "Не решено (неактуально)", "12": "Решено 3 линией",
}

STATE_MAP_STRING = {
    "in_progress": "В работе", "completed": "Завершен", "postponed": "Отложен",
    "cancelled": "Отменен", "closed": "Закрыт", "registered": "Зарегистрирован",
    "draft": "Черновик", "Доступна": "Доступна", "Зарегистрирована": "Зарегистрирован",
    "В процессе": "В работе", "Отменена": "Отменен", "Черновик": "Черновик",
}


def _extract_state(task):
    state_raw = task.get("state")
    value = state_raw.get("value") if isinstance(state_raw, dict) else state_raw
    if value is None:
        return "Неизвестный (None)"
    value_str = str(value)
    return STATE_MAP_STRING.get(value_str) or STATE_MAP_NUMERIC.get(value_str) or value_str


def group_by_status(tasks):
    grouped = {}
    for task in tasks:
        grouped.setdefault(_extract_state(task), []).append(task)
    return grouped


def filter_completed_today(tasks, today=None):
    if today is None:
        today = datetime.now()
    today_start = today.replace(hour=0, minute=0, second=0, microsecond=0)
    result = []
    for task in tasks:
        if _extract_state(task) not in ("Завершен", "Закрыт"):
            continue
        raw = task.get("closed_at") or task.get("state_changed_at")
        if not raw:
            continue
        try:
            if datetime.strptime(raw, "%Y-%m-%d %H:%M:%S") >= today_start:
                result.append(task)
        except ValueError:
            continue
    return result


def sort_by_time_spent(tasks, descending=True):
    return sorted(tasks, key=lambda t: t.get("_time_spent_min", 0), reverse=descending)


def sort_by_number(tasks, descending=False):
    return sorted(tasks, key=lambda t: t.get("number", ""), reverse=descending)


def group_by_status_sorted(tasks):
    return {s: sort_by_number(items) for s, items in sorted(group_by_status(tasks).items())}


def summarize(tasks, time_entries):
    from domain.time_entries import total_time_spent_today
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow_start = today_start + timedelta(days=1)
    in_progress, postponed, postponed_until_tomorrow, completed_today = [], [], [], []
    for task in tasks:
        state = _extract_state(task)
        if state == "В работе":
            in_progress.append(task)
        elif state == "Отложен":
            postponed.append(task)
            raw = task.get("resubmission")
            if raw:
                try:
                    if datetime.strptime(raw, "%Y-%m-%d %H:%M:%S") < tomorrow_start:
                        postponed_until_tomorrow.append(task)
                except ValueError:
                    pass
        elif state in ("Завершен", "Закрыт"):
            raw = task.get("closed_at") or task.get("state_changed_at")
            if raw:
                try:
                    if datetime.strptime(raw, "%Y-%m-%d %H:%M:%S") >= today_start:
                        completed_today.append(task)
                except ValueError:
                    pass
    return {
        "in_progress": in_progress,
        "postponed_count": len(postponed),
        "postponed_until_tomorrow": postponed_until_tomorrow,
        "postponed_until_tomorrow_count": len(postponed_until_tomorrow),
        "completed_today_count": len(completed_today),
        "time_spent_today_min": total_time_spent_today(time_entries),
    }