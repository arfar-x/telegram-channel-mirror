"""Metadata footer appended to mirrored text/captions.

Layout (edit line only present when the source post was edited)::

    <content>

    ---
    📅 ۲۳ آذر ۱۴۰۵ · ۱۰:۵۷ تهران
    ✏️ ۲۳ آذر ۱۴۰۵ · ۱۲:۳۰ تهران

The 📅 line is the original post time and never changes; the ✏️ line is the
edit time, and is only written for a real edit — a message that was never
edited gets no ✏️ line at all, and neither does one whose ``edit_date`` is not
later than its post time. Everything is derived from the source message's own
``date``/``edit_date``, so retries and replays produce identical footers.
"""

from __future__ import annotations

import datetime
import re
from zoneinfo import ZoneInfo

import jdatetime

DEFAULT_SEPARATOR = "---"
_TEHRAN = ZoneInfo("Asia/Tehran")
_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]
_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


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
    lines = [separator, f"📅 {_jalali(date)}"]
    # Only a real edit gets the ✏️ line: a message that was never edited has
    # no edit_date at all, and an edit Telegram stamps at (or before) the post
    # time says nothing about the message, so it is not shown either. Compared
    # as timestamps so a naive/aware mix can never raise mid-send.
    if edit_date and edit_date.timestamp() > date.timestamp():
        lines += [f"✏️ {_jalali(edit_date)}"]
    return "\n".join(lines)


def append_footer(text, date, edit_date=None, separator=DEFAULT_SEPARATOR):
    """Append the footer to non-empty text; empty text/captions stay empty."""
    if not text:
        return text
    return f"{text}\n\n{build_footer(date, edit_date, separator)}"


# Machine side -----------------------------------------------------------
# The footer is always: blank line, separator, then one line per event, each
# starting with a fixed marker (📅 post time, ✏️ edit time) and carrying the
# Jalali date. Splitting on the LAST "\n\n<separator>\n" whose remainder has
# exactly this shape is unambiguous even if the content itself contains
# something that looks like a separator.
_FOOTER_RE = re.compile(
    r"\n\n(?P<sep>[^\n]+)\n"
    r"📅 (?P<posted>[^\n]+)"
    r"(?:\n✏️ (?P<edited>[^\n]+))?\Z"
)


def split_footer(text: str, separator: str = DEFAULT_SEPARATOR) -> tuple[str, dict | None]:
    """Return ``(content, meta)``; ``meta`` is None if no footer is present.

    ``meta`` has keys ``posted``/``edited`` (Jalali date strings, ``edited``
    None when never edited).
    """
    for m in reversed(list(_FOOTER_RE.finditer(text))):
        if m.group("sep") == separator:
            return text[: m.start()], m.groupdict(default=None)
    return text, None
