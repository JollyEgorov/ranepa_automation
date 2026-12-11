# core/sinks/ntfy.py
"""Вывод на ntfy."""

import subprocess
import sys
from domain.statuses import summarize
from domain.time_entries import format_minutes
from core.configs import load_config

NTFY_CONFIG_FILE = "data/ntfy_login_data.txt"
NTFY_HOST = "95.165.85.15:2586"
CURL_TIMEOUT = 10

_cfg = load_config(NTFY_CONFIG_FILE, keys=["login", "password", "topic"], required=False)
if _cfg:
    NTFY_LOGIN, NTFY_PASSWORD, NTFY_TOPIC = _cfg["login"], _cfg["password"], _cfg["topic"]
    NTFY_URL = f"{NTFY_HOST}/{NTFY_TOPIC}"
    _NTFY_READY = True
else:
    NTFY_LOGIN = NTFY_PASSWORD = NTFY_TOPIC = None
    NTFY_URL = None
    _NTFY_READY = False
    print(f"Предупреждение: '{NTFY_CONFIG_FILE}' не найден — вывод в stdout.", file=sys.stderr)


def _send(text):
    if not text:
        return
    if not _NTFY_READY:
        print(text, end="")
        return
    try:
        subprocess.run(
            ["curl", "-sS", "--max-time", str(CURL_TIMEOUT),
             "-u", f"{NTFY_LOGIN}:{NTFY_PASSWORD}",
             "-H", "Content-Type: text/plain", "-d", text, NTFY_URL],
            check=False, capture_output=True,
        )
    except Exception:
        print(text, file=sys.stderr)


def debug(message, end="\n"):
    _send(f"{message}{end}")


def send_error(exc, context=None):
    import traceback
    parts = ["🔴 Ошибка"]
    if context:
        parts.append(f"Шаг: {context}")
    parts.append(f"Тип: {type(exc).__name__}")
    parts.append(f"Сообщение: {exc}")
    tb = traceback.format_exc()
    if tb and tb.strip() != "NoneType: None":
        parts.append("Трейсбек:\n" + tb[-1500:])
    _send("\n".join(parts) + "\n")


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
    _send("\n".join(lines) + "\n")