# ranepa.py
"""Единый CLI для автоматизации help.ranepa.ru."""

import argparse
import sys

from core.auth import get_auth_token
from core.configs import load_config
from core.sinks.dispatch import get_sink
from domain.tasks import fetch_tasks
from domain.time_entries import get_time_entries, aggregate_by_task, attach_time_spent

BASE_URL = "https://help.ranepa.ru"
DATA_FILE = "data/data.txt"


def _login():
    config = load_config(DATA_FILE, ["login", "password"])
    return config["login"], config["password"]


def _token():
    login, password = _login()
    token = get_auth_token(BASE_URL, login, password)
    if not token:
        raise RuntimeError("Не удалось получить токен.")
    return token, login


def cmd_get_my_tasks(args, sink):
    token, login = _token()
    tasks, employee_id = fetch_tasks(BASE_URL, token, login, limit=args.limit)
    if not tasks:
        sink.send_error(RuntimeError("Заявок не найдено."), context="get_my_tasks")
        return
    entries = get_time_entries(BASE_URL, token, employee_id)
    attach_time_spent(tasks, aggregate_by_task(entries))
    sink.send_summary(tasks, entries)


def cmd_create(args, sink):
    sink.send_error(NotImplementedError("create не реализован."), context="create")


def cmd_check_tasks(args, sink):
    sink.send_error(NotImplementedError("check_tasks не реализован."), context="check_tasks")


def cmd_close(args, sink):
    sink.send_error(NotImplementedError("close не реализован."), context="close")


def cmd_report(args, sink):
    sink.send_error(NotImplementedError("report не реализован."), context="report")


def build_parser():
    parser = argparse.ArgumentParser(prog="ranepa", description="Автоматизация help.ranepa.ru")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--stdout", action="store_true")
    common.add_argument("--ntfy", action="store_true")
    common.add_argument("--quiet", action="store_true")

    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("get_my_tasks", parents=[common])
    p.add_argument("--limit", type=int, default=100)
    p.set_defaults(func=cmd_get_my_tasks)

    p = sub.add_parser("create", parents=[common])
    p.add_argument("source", choices=["qr", "personal", "basic"])
    p.add_argument("--auditorium")
    p.add_argument("--topic", type=int, choices=[1, 2, 3, 4, 5], default=1)
    p.add_argument("--delay", type=int, default=10)
    p.set_defaults(func=cmd_create)

    p = sub.add_parser("check_tasks", parents=[common])
    p.add_argument("mode", choices=["assigned", "closed", "today"])
    p.set_defaults(func=cmd_check_tasks)

    p = sub.add_parser("close", parents=[common])
    p.add_argument("target")
    p.set_defaults(func=cmd_close)

    p = sub.add_parser("report", parents=[common])
    p.add_argument("kind", choices=["task_complete"])
    p.set_defaults(func=cmd_report)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.stdout and not args.ntfy:
        args.stdout = True
    try:
        sink = get_sink(use_stdout=args.stdout, use_ntfy=args.ntfy)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    try:
        args.func(args, sink)
    except Exception as e:
        sink.send_error(e, context=args.command)
        if not args.quiet:
            import traceback
            traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())