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
    already hit today), so the caller can skip sending entirely."""
    today = timezone.localdate()
    pending = []
    habits = Habit.objects.filter(user=user, is_active=True, daily_target__isnull=False)
    for habit in habits:
        log = habit.logs.filter(date=today).first()
        today_amount = log.amount if log else 0
        remaining = habit.daily_target - today_amount
        if remaining > 0:
            pending.append(f"{habit.name}: {remaining} {habit.unit} qoldi")

    if not pending:
        return None
    return "📝 Bugungi bajarilmagan vazifalar:\n" + "\n".join(pending)
