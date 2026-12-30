import logging
import uuid

from django.conf import settings
from django.core.mail import send_mail

from logic import days_remaining, doses_per_day_from_frequency, status_for
from django.db.models import Prefetch

from .models import Supplement, User

logger = logging.getLogger(__name__)
NOTIFY_STATUSES = {"low", "critical", "overdue"}


def get_low_stock_supplements(user):
    items = []
    for item in user.supplements.all():
        per_day = doses_per_day_from_frequency(item.dose_amount, item.frequency_count, item.frequency_unit)
        remaining = days_remaining(item.start_date, item.effective_total_doses, per_day) + item.skipped_days_count
        state = status_for(remaining)
        if state in NOTIFY_STATUSES:
            items.append({"name": item.name, "days_remaining": remaining, "status": state})
    return items


def build_email_body(items):
    lines = ["Here's what's running low:\n"]
    for item in sorted(items, key=lambda row: row["days_remaining"]):
        days = item["days_remaining"]
        timing = f"{abs(days)} days overdue" if days < 0 else f"{days} days left"
        lines.append(f"- {item['name']} ({timing})")
    lines.append("\n— Supplement Restock Tracker")
    return "\n".join(lines)


def run_low_stock_check(request_id=None):
    run_id = uuid.uuid4().hex
    sent = 0
    checked = 0
    users_with_alerts = 0
    items_queued = 0
    failures = 0
    users = (
        User.objects.filter(notifications_enabled=True)
        .only("id", "email")
        .prefetch_related(
            Prefetch(
                "supplements",
                queryset=Supplement.objects.defer("notes", "price"),
            )
        )
    )
    logger.info(
        "low_stock_check_started",
        extra={"event": "low_stock_check_started", "run_id": run_id, "request_id": request_id},
    )
    # Chunking keeps the prefetched user and supplement objects bounded in
    # memory during large scheduled notification runs.
    for user in users.iterator(chunk_size=200):
        checked += 1
        items = get_low_stock_supplements(user)
        if not items:
            continue
        users_with_alerts += 1
        items_queued += len(items)
        subject = f"Supplement Tracker: {len(items)} item(s) need restocking"
        try:
            if settings.EMAIL_HOST:
                delivered = send_mail(subject, build_email_body(items), settings.DEFAULT_FROM_EMAIL, [user.email])
            else:
                logger.info("low_stock_email_skipped", extra={"event": "low_stock_email_skipped", "status": "email_unconfigured", "run_id": run_id, "request_id": request_id})
                delivered = 1
        except Exception as exc:
            logger.error(
                "low_stock_email_failed",
                extra={"event": "low_stock_email_failed", "status": "failure", "error_type": type(exc).__name__, "run_id": run_id, "request_id": request_id},
            )
            failures += 1
            continue
        sent += delivered
        if delivered == 0:
            failures += 1
            logger.error(
                "low_stock_email_not_delivered",
                extra={"event": "low_stock_email_not_delivered", "status": "not_delivered", "run_id": run_id, "request_id": request_id},
            )
    logger.info(
        "low_stock_check_completed",
        extra={"event": "low_stock_check_completed", "run_id": run_id, "request_id": request_id,
               "users_checked": checked, "users_with_alerts": users_with_alerts,
               "items_queued": items_queued, "emails_sent": sent, "failures": failures},
    )
    return sent
