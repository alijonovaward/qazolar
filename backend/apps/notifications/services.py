from django.utils import timezone

from apps.habits.models import Habit
from apps.prayers.models import DailyLog, PrayerType


# A free-text habit name can be arbitrarily long. Left untruncated, one
# such row forces every row's column_width this wide, which then wraps on
# a phone screen and breaks the whole table's alignment, not just its own
# line — so every row is capped to this width before the columns are sized.
_MAX_LINE_WIDTH = 32


def _dot_leader_lines(rows: list[tuple[str, str]]) -> list[str]:
    """Pads each (left, right) pair with dashes so every right side lands
    on the same column, like a table of contents. Only renders aligned in
    a fixed-width font — wrap the result in a ``` code block and send with
    parse_mode="Markdown" for Telegram to render it as one."""
    capped_rows = []
    for left, right in rows:
        # 1 space + at least 1 dash + 1 space between left and right.
        max_left_len = _MAX_LINE_WIDTH - len(right) - 3
        if len(left) > max_left_len:
            left = left[: max(max_left_len - 1, 1)] + "…"
        capped_rows.append((left, right))

    # +3 for a little breathing room past the longest line; the max(..., 1)
    # guards that longest line itself, which would otherwise get 0 dashes.
    column_width = min(
        max(len(left) + len(right) for left, right in capped_rows) + 3, _MAX_LINE_WIDTH
    )
    return [
        f"{left} {'-' * max(column_width - len(left) - len(right) - 2, 1)} {right}"
        for left, right in capped_rows
    ]


def _as_code_block(lines: list[str]) -> str:
    # Code-block content isn't parsed for Markdown entities, but a literal
    # backslash or backtick in a prayer/habit name would still break out of it.
    body = "\n".join(lines).replace("\\", "\\\\").replace("`", "\\`")
    return f"```\n{body}\n```"


def build_qazo_message(user) -> str:
    """Today's completed count per prayer time (hazar + qasr combined) —
    not the remaining debt, which is what the stats page already shows.
    Always returns a message, even if every count is zero, so the hourly
    cadence itself stays a reliable "it's still running" signal."""
    today = timezone.localdate()
    today_logs = {
        log.prayer_type_id: log.hazar_completed_count + log.qasr_completed_count
        for log in DailyLog.objects.filter(user=user, date=today)
    }
    rows = [
        (f"{index}. {prayer.name}", str(today_logs.get(prayer.id, 0)))
        for index, prayer in enumerate(PrayerType.objects.order_by("order"), start=1)
    ]
    lines = _dot_leader_lines(rows)
    return f"📿 Bugungi o'qilgan qazolar:\n\n{_as_code_block(lines)}"


def build_habits_message(user) -> str | None:
    """Personal habits with a daily_target, still short of it today — None
    when there's nothing left to nudge about (no such habit, or all of them
    already hit today), so the caller can skip sending entirely."""
    today = timezone.localdate()
    pending = []
    habits = Habit.objects.filter(user=user, is_active=True, daily_target__isnull=False)
    for habit in habits:
        log = habit.logs.filter(date=today).first()
        today_amount = log.amount if log else 0
        if today_amount < habit.daily_target:
            pending.append((habit, today_amount))

    if not pending:
        return None

    rows = []
    for index, (habit, today_amount) in enumerate(pending, start=1):
        percent = round(today_amount / habit.daily_target * 100)
        left = f"{index}. {habit.name}"
        right = f"{today_amount}/{habit.daily_target} {habit.unit} ({percent}%)"
        rows.append((left, right))

    lines = _dot_leader_lines(rows)
    return f"📝 Bugungi bajarilmagan vazifalar:\n\n{_as_code_block(lines)}"
