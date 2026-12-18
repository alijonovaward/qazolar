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
    already hit today), so the caller can skip sending entirely. Numbered,
    one blank line apart, each showing progress both as a fraction (today/
    target) and a percent — a bare "qoldi" count didn't say how far along
    the habit already was, only what's left."""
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

    lines = [
        f"{index}. {habit.name} — {today_amount}/{habit.daily_target} {habit.unit} "
        f"({round(today_amount / habit.daily_target * 100)}%)"
        for index, (habit, today_amount) in enumerate(pending, start=1)
    ]
    return "📝 Bugungi bajarilmagan vazifalar:\n\n" + "\n\n".join(lines)
