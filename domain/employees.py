# domain/employees.py
"""Сотрудники."""

import requests


def get_employee_sys_id(base_url, token, login):
    url = f"{base_url}/rest/v1/table/employee"
    params = {
        "sysparm_query": f"display_nameLIKE{login}",
        "sysparm_fields": "sys_id,display_name",
        "sysparm_limit": 1,
    }
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    r = requests.get(url, headers=headers, params=params, timeout=10)
    r.raise_for_status()
    data = r.json().get("data", [])
    if not data:
        raise RuntimeError(f"Сотрудник с логином '{login}' не найден.")
    return data[0]["sys_id"]