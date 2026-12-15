"""Metadata footer appended to mirrored text/captions.

Layout (edit lines only present when the source post was edited)::

    <content>

    ---
    📅 2026-12-14 07:27 UTC
    🗓 ۲۳ آذر ۱۴۰۵ · ۱۰:۵۷ تهران
    ✏️ 2026-12-14 09:00 UTC
    🗓 ۲۳ آذر ۱۴۰۵ · ۱۲:۳۰ تهران

The first pair is the original post time and never changes; the ✏️ pair is
the edit time, and is only written for a real edit — a message that was never
edited gets no ✏️ pair at all, and neither does one whose ``edit_date`` is not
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
    # Only a real edit gets the ✏️ pair: a message that was never edited has
    # no edit_date at all, and an edit Telegram stamps at (or before) the post
    # time says nothing about the message, so it is not shown either. Compared
    # as timestamps so a naive/aware mix can never raise mid-send.
    if edit_date and edit_date.timestamp() > date.timestamp():
        lines += [f"✏️ {_gregorian(edit_date)}", f"🗓 {_jalali(edit_date)}"]
    return "\n".join(lines)


def append_footer(text, date, edit_date=None, separator=DEFAULT_SEPARATOR):
    """Append the footer to non-empty text; empty text/captions stay empty."""
    if not text:
        return text
    return f"{text}\n\n{build_footer(date, edit_date, separator)}"


# Machine side -----------------------------------------------------------
# The footer is always: blank line, separator, then lines that start with a
# fixed marker (📅 post time, ✏️ edit time, 🗓 Jalali rendering of the line
# above it). Splitting on the LAST "\n\n<separator>\n" whose remainder has
# exactly this shape is unambiguous even if the content itself contains
# something that looks like a separator.
_FOOTER_RE = re.compile(
    r"\n\n(?P<sep>[^\n]+)\n"
    r"📅 (?P<posted>\d{4}-\d{2}-\d{2} \d{2}:\d{2}) UTC\n"
    r"🗓 (?P<posted_fa>[^\n]+)"
    r"(?:\n✏️ (?P<edited>\d{4}-\d{2}-\d{2} \d{2}:\d{2}) UTC\n🗓 (?P<edited_fa>[^\n]+))?\Z"
)


def split_footer(text: str, separator: str = DEFAULT_SEPARATOR) -> tuple[str, dict | None]:
    """Return ``(content, meta)``; ``meta`` is None if no footer is present.

    ``meta`` has keys ``posted``/``edited`` (``YYYY-MM-DD HH:MM`` UTC strings,
    ``edited`` None when never edited) and ``posted_fa``/``edited_fa``.
    """
    for m in reversed(list(_FOOTER_RE.finditer(text))):
        if m.group("sep") == separator:
            return text[: m.start()], m.groupdict(default=None)
    return text, None
