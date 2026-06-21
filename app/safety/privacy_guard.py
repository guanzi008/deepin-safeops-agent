"""Privacy sanitization helpers."""
from __future__ import annotations

import getpass
import os
import re
from typing import Any


_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"1[3-9]\d{9}")
_HOME_RE = re.compile(r"/home/[A-Za-z0-9._-]+")


def sanitize_text(value: str) -> str:
    if not value:
        return value
    user = getpass.getuser()
    value = _EMAIL_RE.sub("<email>", value)
    value = _PHONE_RE.sub("<phone>", value)
    value = value.replace(f"/home/{user}", "/home/<user>")
    value = _HOME_RE.sub("/home/<user>", value)
    return value


def sanitize_dict(data: Any, *, redact_local: bool = True) -> Any:
    if isinstance(data, dict):
        return {k: sanitize_dict(v, redact_local=redact_local) for k, v in data.items()}
    if isinstance(data, list):
        return [sanitize_dict(v, redact_local=redact_local) for v in data]
    if isinstance(data, str):
        return sanitize_text(data)
    return data
