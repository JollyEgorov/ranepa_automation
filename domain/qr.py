# domain/qr.py
"""Чтение и валидация qr_urls.json."""

import json
import os
from urllib.parse import urlparse, parse_qs

DEFAULT_PATH = "data/qr_urls.json"
EXPECTED_HOST = "help.ranepa.ru"


class QRError(Exception):
    pass


def load_qr_file(path=DEFAULT_PATH):
    if not os.path.exists(path):
        raise QRError(f"Файл '{path}' не найден.")
    with open(path, "r", encoding="utf-8") as f:
        try:
            raw = json.load(f)
        except json.JSONDecodeError as e:
            raise QRError(f"Ошибка парсинга JSON: {e}") from e
    if not isinstance(raw, list) or not raw:
        raise QRError("Ожидался непустой список объектов.")
    return raw


def extract_record_id(qr_url):
    try:
        parsed = urlparse(qr_url)
    except ValueError:
        return None
    values = parse_qs(parsed.query).get("record_id")
    return values[0] if values else None


def validate_qr_items(items):
    result, seen = [], set()
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            raise QRError(f"Элемент #{i} не объект.")
        text, url = item.get("text"), item.get("url")
        if not text or not url:
            raise QRError(f"Элемент #{i}: нужны 'text' и 'url'.")
        if not url.startswith("http"):
            raise QRError(f"Элемент #{i}: некорректная ссылка.")
        if urlparse(url).netloc != EXPECTED_HOST:
            raise QRError(f"Элемент #{i}: ожидался {EXPECTED_HOST}.")
        record_id = extract_record_id(url)
        if not record_id:
            raise QRError(f"Элемент #{i}: нет record_id.")
        if record_id in seen:
            raise QRError(f"Элемент #{i}: повтор record_id.")
        seen.add(record_id)
        result.append({"text": text, "url": url, "record_id": record_id})
    return result


def get_qr_items(path=DEFAULT_PATH):
    return validate_qr_items(load_qr_file(path))


def find_by_text(items, text):
    for item in items:
        if item["text"] == text:
            return item
    return None