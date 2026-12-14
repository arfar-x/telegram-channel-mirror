"""Metadata footer appended to mirrored text/captions.

Layout (edit lines only present when the source post was edited)::

    <content>

    ━━━━━━ ✦ ━━━━━━
    📅 2026-12-14 07:27 UTC
    🗓 ۲۳ آذر ۱۴۰۵ · ۱۰:۵۷ تهران
    ✏️ 2026-12-14 09:00 UTC
    🗓 ۲۳ آذر ۱۴۰۵ · ۱۲:۳۰ تهران

The first pair is the original post time and never changes; the ✏️ pair is
the edit time. Everything is derived from the source message's own
``date``/``edit_date``, so retries and replays produce identical footers.
"""

from __future__ import annotations

import datetime
from zoneinfo import ZoneInfo

import jdatetime

DEFAULT_SEPARATOR = "━━━━━━ ✦ ━━━━━━"
_TEHRAN = ZoneInfo("Asia/Tehran")
_UTC = datetime.timezone.utc
_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]
_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def _gregorian(dt: datetime.datetime) -> str:
    return dt.astimezone(_UTC).strftime("%Y-%m-%d %H:%M UTC")


def _jalali(dt: datetime.datetime) -> str:
    local = dt.astimezone(_TEHRAN)
    j = jdatetime.datetime.fromgregorian(datetime=local)
    text = f"{j.day} {_MONTHS[j.month - 1]} {j.year} · {j.hour:02d}:{j.minute:02d} تهران"
    return text.translate(_FA_DIGITS)


def build_footer(
    date: datetime.datetime,
    edit_date: datetime.datetime | None = None,
    separator: str = DEFAULT_SEPARATOR,
) -> str:
    lines = [separator, f"📅 {_gregorian(date)}", f"🗓 {_jalali(date)}"]
    if edit_date:
        lines += [f"✏️ {_gregorian(edit_date)}", f"🗓 {_jalali(edit_date)}"]
    return "\n".join(lines)


def append_footer(text, date, edit_date=None, separator=DEFAULT_SEPARATOR):
    """Append the footer to non-empty text; empty text/captions stay empty."""
    if not text:
        return text
    return f"{text}\n\n{build_footer(date, edit_date, separator)}"
