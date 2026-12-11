# domain/tasks.py
"""Заявки: получение, дозапрос resubmission, имена."""

import requests
from concurrent.futures import ThreadPoolExecutor
from domain.employees import get_employee_sys_id

TABLE_RESUME_FIELD = {
    "174775632393102382": ("itsm_spb_personal_task", "resuming_work"),
    "156950616617772294": ("itsm_request", "resubmission"),
}


def get_assigned_tasks(base_url, token, employee_sys_id, limit=100):
    url = f"{base_url}/rest/v1/table/task"
    params = {
        "sysparm_query": f"assigned_user={employee_sys_id}",
        "sysparm_fields": "number,state,assigned_user,closed_at,state_changed_at,sys_id,sys_db_table_id",
        "sysparm_limit": limit,
    }
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    r = requests.get(url, headers=headers, params=params, timeout=10)
    r.raise_for_status()
    return r.json().get("data", [])


def enrich_resubmission_parallel(base_url, token, tasks, max_workers=10):
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}

    def fetch(task):
        tid = task.get("sys_db_table_id")
        tid = tid.get("value") if isinstance(tid, dict) else tid
        entry = TABLE_RESUME_FIELD.get(tid)
        sys_id = task.get("sys_id")
        if not entry or not sys_id:
            task["resubmission"] = None
            return
        table, field = entry
        try:
            r = requests.get(f"{base_url}/rest/v1/table/{table}/{sys_id}",
                             headers=headers, timeout=10)
            if r.status_code == 404:
                task["resubmission"] = None
                return
            r.raise_for_status()
            data = r.json().get("data", [])
            record = data[0] if isinstance(data, list) else data
            task["resubmission"] = record.get(field)
        except requests.exceptions.RequestException:
            task["resubmission"] = None

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        list(ex.map(fetch, tasks))
    return tasks


def resolve_assigned_names(tasks, employee_id, login):
    for task in tasks:
        au = task.get("assigned_user")
        au_value = au.get("value") if isinstance(au, dict) else au
        task["_assigned_display"] = (
            f"{login} (вы)" if au_value == employee_id else (au_value or "(пусто)")
        )
    return tasks


def fetch_tasks(base_url, token, login, limit=100):
    employee_id = get_employee_sys_id(base_url, token, login)
    tasks = get_assigned_tasks(base_url, token, employee_id, limit=limit)
    tasks = enrich_resubmission_parallel(base_url, token, tasks)
    resolve_assigned_names(tasks, employee_id, login)
    return tasks, employee_id