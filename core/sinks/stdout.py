# core/sinks/stdout.py
"""Вывод в stdout."""

import sys
import traceback
from domain.statuses import summarize
from domain.time_entries import format_minutes


def debug(message, end="\n"):
    print(message, end=end)


def send_error(exc, context=None):
    parts = ["🔴 Ошибка"]
    if context:
        parts.append(f"Шаг: {context}")
    parts.append(f"Тип: {type(exc).__name__}")
    parts.append(f"Сообщение: {exc}")
    tb = traceback.format_exc()
    if tb and tb.strip() != "NoneType: None":
        parts.append("Трейсбек:\n" + tb[-1500:])
    print("\n".join(parts), file=sys.stderr)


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


def send_summary(tasks, time_entries):
    data = summarize(tasks, time_entries)
    lines = [f"🟡 В работе: {len(data['in_progress'])}"]
    for task in data["in_progress"]:
        url = _task_url(task)
        number = task.get("number", "N/A")
        lines.append(f"  {number} — {url}" if url else f"  {number}")
    lines.append(f"\n⏸ Отложено: {data['postponed_count']}")
    lines.append(f"⏰ Отложено до завтра: {data['postponed_until_tomorrow_count']}")
    for task in data["postponed_until_tomorrow"]:
        url = _task_url(task)
        number = task.get("number", "N/A")
        lines.append(f"  {number} — {url}" if url else f"  {number}")
    lines.append(f"\n✅ Завершено сегодня: {data['completed_today_count']}")
    lines.append(f"⏱ Отработано сегодня: {format_minutes(data['time_spent_today_min'])}")
    print("\n".join(lines))