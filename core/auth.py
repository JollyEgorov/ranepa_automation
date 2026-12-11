# core/auth.py
"""Получение токена авторизации SimpleOne."""

import requests


def get_auth_token(base_url, username, password):
    """Получает токен через /v1/auth/login."""
    login_url = f"{base_url}/v1/auth/login"
    payload = {"username": username, "password": password}
    try:
        response = requests.post(login_url, json=payload, timeout=10)
        response.raise_for_status()
        data = response.json()
        token = data.get("data", {}).get("auth_key")
        if not token:
            print("Ошибка: не удалось найти auth_key в ответе.")
            return None
        return token
    except requests.exceptions.RequestException as e:
        print(f"Ошибка при авторизации: {e}")
        if e.response is not None:
            print(f"Ответ сервера: {e.response.text}")
        return None