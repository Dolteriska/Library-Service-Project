from datetime import date

from django.db import models
from django.db.models import CheckConstraint, Q, F

from books.models import Book
from django.conf import settings


class Borrowing(models.Model):
    borrow_date = models.DateField(default=date.today)
    expected_return_date = models.DateField()
    actual_return_date = models.DateField(null=True, blank=True)
    book = models.ForeignKey(
        Book,
        on_delete=models.PROTECT,
        related_name="borrowings"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="borrowings"
    )

    class Meta:
        constraints = [
            CheckConstraint(
                condition=Q(expected_return_date__gt=F("borrow_date")),
                name="expected_return_date_after_borrow_date",
            ),
            CheckConstraint(
                condition=Q(actual_return_date__isnull=True) | Q(actual_return_date__gte=F("borrow_date")),
                name="actual_return_date_after_borrow_date",
            ),
        ]

    def __str__(self):
        return f"{self.user} - {self.book} ({self.borrow_date})"
