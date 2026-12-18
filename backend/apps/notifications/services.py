from django.utils import timezone

from apps.habits.models import Habit
from apps.prayers.models import DailyLog, PrayerType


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
    lines = [
        f"{prayer.name}: {today_logs.get(prayer.id, 0)}"
        for prayer in PrayerType.objects.order_by("order")
    ]
    return "📿 Bugungi o'qilgan qazolar:\n" + "\n".join(lines)


def build_habits_message(user) -> str | None:
    """Personal habits with a daily_target, still short of it today — None
    when there's nothing left to nudge about (no such habit, or all of them
    already hit today), so the caller can skip sending entirely.

    Numbered, dot-leader style (name left, today/target + percent right,
    dashes filling the gap so every right side lands on the same column —
    like a table of contents). That alignment only holds in a fixed-width
    font, so the list is wrapped in a ``` code block; the caller must send
    it with parse_mode="Markdown" for Telegram to render it as one."""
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

    # +3 for a little breathing room past the longest line; the max(..., 1)
    # guards the longest line itself, which would otherwise get 0 dashes.
    column_width = max(len(left) + len(right) for left, right in rows) + 3
    lines = [
        f"{left} {'-' * max(column_width - len(left) - len(right) - 2, 1)} {right}"
        for left, right in rows
    ]

    # Code-block content isn't parsed for Markdown entities, but a literal
    # backslash or backtick in a habit name would still break out of it.
    body = "\n".join(lines).replace("\\", "\\\\").replace("`", "\\`")
    return f"📝 Bugungi bajarilmagan vazifalar:\n\n```\n{body}\n```"
