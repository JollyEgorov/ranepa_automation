# core/configs.py
"""Общая логика чтения конфигов формата «ключ - значение»."""

import os
import sys


def load_config(path, keys=None, required=True):
    """Читает файл 'ключ - значение'. Возвращает dict."""
    if not os.path.exists(path):
        print(f"Ошибка: файл конфигурации '{path}' не найден.", file=sys.stderr)
        if required:
            sys.exit(1)
        return None

    config = {}
    with open(path, "r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if " - " not in line:
                print(
                    f"Предупреждение: строка {line_number} в '{path}' "
                    f"не содержит ' - ', пропущена: {line!r}",
                    file=sys.stderr,
                )
                continue
            key, value = line.split(" - ", 1)
            config[key.strip()] = value.strip()

    if keys:
        missing = [k for k in keys if k not in config]
        if missing:
            print(
                f"Ошибка: в '{path}' отсутствуют ключи: {', '.join(missing)}",
                file=sys.stderr,
            )
            if required:
                sys.exit(1)
            return None

    return config