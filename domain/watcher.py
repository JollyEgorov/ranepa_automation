# domain/watcher.py
"""Отслеживание назначенных заявок в статусах «В работе» / «Требуется обработка»."""

import time
from datetime import datetime, timedelta
from domain.tasks import get_assigned_tasks
from domain.statuses import _extract_state


WATCHED_STATES = {"В работе", "Требуется обработка"}
NOTIFY_INTERVAL = timedelta(minutes=5)
POLL_INTERVAL = 60  # секунд


def _task_url(task):
    sys_id = task.get("sys_id")
    number = task.get("number", "")
    if not sys_id:
        return None
    if number.startswith("PTSK"):
        table = "itsm_spb_personal_task"
    elif number.startswith("REQ"):
        table = "itsm_request"
    else:
        table = "task"
    return f"https://help.ranepa.ru/record/{table}/{sys_id}"


def _filter_watched(tasks):
    """Оставляет только заявки в WATCHED_STATES."""
    result = []
    for task in tasks:
        state = _extract_state(task)
        if state in WATCHED_STATES:
            result.append(task)
    return result


def _format_notification(task):
    number = task.get("number", "N/A")
    state = _extract_state(task)
    url = _task_url(task)
    subject = task.get("subject") or task.get("short_description") or ""
    lines = [f"🔔 {number} — {state}"]
    if subject:
        lines.append(f"Тема: {subject}")
    if url:
        lines.append(url)
    return "\n".join(lines)


def watch(sink, base_url, token, employee_sys_id, login,
          poll_interval=POLL_INTERVAL,
          notify_interval=NOTIFY_INTERVAL,
          once=False):
    """
    Бесконечный цикл (или один проход при once=True).
    Каждые poll_interval секунд проверяет заявки; если заявка в WATCHED_STATES
    и с прошлого уведомления прошло >= notify_interval — отправляет уведомление.
    """
    last_notified = {}  # sys_id -> datetime последнего уведомления

    while True:
        try:
            tasks = get_assigned_tasks(base_url, token, employee_sys_id, limit=200)
        except Exception as e:
            sink.send_error(e, context="watcher: получение задач")
            if once:
                return
            time.sleep(poll_interval)
            continue

        watched = _filter_watched(tasks)
        now = datetime.now()

        for task in watched:
            sys_id = task.get("sys_id")
            if not sys_id:
                continue
            last = last_notified.get(sys_id)
            if last is None or (now - last) >= notify_interval:
                sink.debug(_format_notification(task))
                last_notified[sys_id] = now

        # Чистим устаревшие записи (заявки, которых больше нет в watched)
        watched_ids = {t.get("sys_id") for t in watched}
        last_notified = {k: v for k, v in last_notified.items() if k in watched_ids}

        if once:
            return
        time.sleep(poll_interval)