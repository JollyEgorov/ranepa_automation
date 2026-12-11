# core/api.py
"""HTTP-клиент SimpleOne: единая точка для GET/POST/PATCH."""

import requests


class SimpleOneClient:
    def __init__(self, base_url, token=None, timeout=15):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _headers(self):
        h = {"Accept": "application/json"}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def get(self, path, params=None):
        url = f"{self.base_url}{path}"
        return requests.get(url, headers=self._headers(), params=params, timeout=self.timeout)

    def post(self, path, json=None, params=None, cookies=None):
        url = f"{self.base_url}{path}"
        return requests.post(
            url, headers=self._headers(), json=json, params=params,
            cookies=cookies, timeout=self.timeout,
        )

    def patch(self, path, json=None):
        url = f"{self.base_url}{path}"
        return requests.patch(url, headers=self._headers(), json=json, timeout=self.timeout)

    def table_get(self, table, sys_id=None, params=None):
        path = f"/rest/v1/table/{table}"
        if sys_id:
            path += f"/{sys_id}"
        return self.get(path, params=params)

    def table_patch(self, table, sys_id, json):
        return self.patch(f"/rest/v1/table/{table}/{sys_id}", json=json)