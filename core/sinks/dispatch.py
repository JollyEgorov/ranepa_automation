# core/sinks/dispatch.py
"""Выбор приёмника вывода."""


def get_sink(use_stdout=False, use_ntfy=False):
    modules = []
    if use_stdout:
        from core.sinks import stdout as m
        modules.append(m)
    if use_ntfy:
        from core.sinks import ntfy as m
        modules.append(m)
    if not modules:
        raise ValueError("Не выбран ни один приёмник вывода.")
    if len(modules) == 1:
        return modules[0]

    class MultiSink:
        def __init__(self, mods):
            self._mods = mods

        def debug(self, message, end="\n"):
            for m in self._mods:
                m.debug(message, end=end)

        def send_error(self, exc, context=None):
            for m in self._mods:
                m.send_error(exc, context=context)

        def send_summary(self, tasks, time_entries):
            for m in self._mods:
                m.send_summary(tasks, time_entries)

    return MultiSink(modules)