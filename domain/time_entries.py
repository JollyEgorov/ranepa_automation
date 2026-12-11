# domain/time_entries.py
"""Трудозатраты: получение, агрегация, форматирование."""

import requests
from collections import defaultdict
from datetime import datetime


def get_time_entries(base_url, token, employee_id, limit=500):
    url = f"{base_url}/rest/v1/table/wtm_time_entry"
    params = {
        "sysparm_query": f"employee_id={employee_id}",
        "sysparm_fields": "time_spent,date,task_id",
        "sysparm_limit": limit,
    }
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    r = requests.get(url, headers=headers, params=params, timeout=15)
    r.raise_for_status()
    return r.json().get("data", [])


def aggregate_by_task(time_entries):
    totals = defaultdict(int)
    for entry in time_entries:
        raw = entry.get("task_id")
        sys_id = raw.get("value") if isinstance(raw, dict) else raw
        if not sys_id:
            continue
        try:
            totals[sys_id] += int(entry.get("time_spent", 0))
        except (ValueError, TypeError):
            continue
    return dict(totals)


def attach_time_spent(tasks, totals):
    for task in tasks:
        task["_time_spent_min"] = totals.get(task.get("sys_id"), 0) / 60000
    return tasks


def total_time_spent_today(time_entries, today=None):
    if today is None:
        today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    total_ms = 0
    for entry in time_entries:
        if entry.get("date") != today_str:
            continue
        try:
            total_ms += int(entry.get("time_spent", 0))
        except (ValueError, TypeError):
            continue
    return total_ms / 60000


def format_minutes(minutes):
    if minutes is None:
        return "—"
    total = int(round(minutes))
    sign = "-" if total < 0 else ""
    total = abs(total)
    h, m = divmod(total, 60)
    return f"{sign}{h} ч {m} мин" if h else f"{sign}{m} мин"