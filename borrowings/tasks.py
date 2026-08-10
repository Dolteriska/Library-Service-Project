from datetime import datetime, timezone
from celery import shared_task
from borrowings.notifications import send_telegram_notification
from borrowings.models import Borrowing


@shared_task(name="check_overdue_borrowings")
def check_overdue_borrowings() -> str:
    now_utc = datetime.now(timezone.utc)

    borrowings = Borrowing.objects.filter(expected_return_date__lte=now_utc,
                                          actual_return_date__isnull=True)
    if not borrowings:
        message = "<b>No borrowings overdue today!</b>\n\n"
    else:
        message = (
            f"<b>Overdue Borrowings Report ({now_utc.strftime('%Y-%m-%d %H:%M')})</b>\n\n"
        )
        for borrowing in borrowings:
            message += (
                f"<b>Borrowing #{borrowing.id}</b>\n"
                f"<b>User:</b> {borrowing.user.email}\n"
                f"<b>Book:</b> {borrowing.book.title}\n"
                f"<b>Borrow Date:</b> {borrowing.borrow_date}\n"
                f"<b>Expected Return:</b> {borrowing.expected_return_date}\n\n"
            )
    send_telegram_notification(message)
    return f"Checked {borrowings.count()} overdue borrowings."
