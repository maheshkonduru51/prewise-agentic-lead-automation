"""Ephemeral stage hints for a single-process playground. Never store lead data."""

from collections import OrderedDict
from contextvars import ContextVar
from threading import Lock

request_id = ContextVar("request_id", default=None)
states = OrderedDict()
guard = Lock()


def stage(name, retrying=False):
    key = request_id.get()
    if not key:
        return
    with guard:
        states[key] = {"stage": name, "retrying": retrying}
        if len(states) > 256:
            states.popitem(last=False)
