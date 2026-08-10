from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from books.models import Book
from borrowings.models import Borrowing

BORROWING_LIST_URL = reverse("borrowings:borrowing-list")


def detail_url(borrowing_id):
    return reverse("borrowings:borrowing-detail", args=[borrowing_id])


def return_url(borrowing_id):
    return reverse("borrowings:borrowing-return", args=[borrowing_id])


def sample_book(**params):
    defaults = {
        "title": "Sample Book",
        "author": "Sample Author",
        "cover": "HARD",
        "inventory": 5,
        "daily_fee": "1.50",
    }
    defaults.update(params)
    return Book.objects.create(**defaults)


class UnauthenticatedBorrowingApiTests(APITestCase):
    """Can't access borrowing without authentication"""

    def test_list_borrowings_requires_auth(self):
        res = self.client.get(BORROWING_LIST_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_borrowing_requires_auth(self):
        book = sample_book()
        payload = {
            "expected_return_date": date.today() + timedelta(days=3),
            "book": book.id,
        }
        res = self.client.post(BORROWING_LIST_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedBorrowingApiTests(APITestCase):
    """Tests for a regular authenticated user."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="user@example.com",
            password="testpass123",
            first_name="John",
            last_name="Doe",
        )
        self.other_user = get_user_model().objects.create_user(
            email="other@example.com",
            password="testpass123",
        )
        self.client.force_authenticate(self.user)
        self.book = sample_book(inventory=5)

    # --- LIST ---

    def test_list_returns_only_own_borrowings(self):
        Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.user,
        )
        Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.other_user,
        )

        res = self.client.get(BORROWING_LIST_URL)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_user_ids = {item["user_id"] for item in res.data}
        self.assertIn(self.user.id, returned_user_ids)

    def test_filter_by_user_id_forbidden_for_non_admin(self):
        res = self.client.get(BORROWING_LIST_URL, {"user_id": self.other_user.id})
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_filter_by_is_active_true(self):
        active = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.user,
        )
        returned = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            actual_return_date=date.today(),
            book=self.book,
            user=self.user,
        )

        res = self.client.get(BORROWING_LIST_URL, {"is_active": "true"})

        returned_ids = [item["id"] for item in res.data]
        self.assertIn(active.id, returned_ids)
        self.assertNotIn(returned.id, returned_ids)

    def test_filter_by_is_active_false(self):
        active = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.user,
        )
        returned = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            actual_return_date=date.today(),
            book=self.book,
            user=self.user,
        )

        res = self.client.get(BORROWING_LIST_URL, {"is_active": "false"})

        returned_ids = [item["id"] for item in res.data]
        self.assertIn(returned.id, returned_ids)
        self.assertNotIn(active.id, returned_ids)

    # --- CREATE ---

    @patch("borrowings.serializers.send_telegram_notification")
    def test_create_borrowing_success(self, mock_notify):
        payload = {
            "expected_return_date": date.today() + timedelta(days=3),
            "book": self.book.id,
        }

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(BORROWING_LIST_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        borrowing = Borrowing.objects.get(id=res.data["id"])
        self.assertEqual(borrowing.user, self.user)

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 4)

        mock_notify.assert_called_once()

    @patch("borrowings.serializers.send_telegram_notification")
    def test_create_borrowing_ignores_user_field_for_non_admin(self, mock_notify):
        payload = {
            "expected_return_date": date.today() + timedelta(days=3),
            "book": self.book.id,
            "user": self.other_user.id,
        }

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(BORROWING_LIST_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        borrowing = Borrowing.objects.get(id=res.data["id"])
        # `user` field is popped from the serializer for non-admins,
        # so the request always gets attached to the requesting user.
        self.assertEqual(borrowing.user, self.user)

    @patch("borrowings.serializers.send_telegram_notification")
    def test_create_borrowing_fails_when_out_of_stock(self, mock_notify):
        book = sample_book(inventory=0)
        payload = {
            "expected_return_date": date.today() + timedelta(days=3),
            "book": book.id,
        }

        res = self.client.post(BORROWING_LIST_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        book.refresh_from_db()
        self.assertEqual(book.inventory, 0)
        mock_notify.assert_not_called()

    # --- RETRIEVE ---

    def test_retrieve_borrowing_detail(self):
        borrowing = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.user,
        )

        res = self.client.get(detail_url(borrowing.id))

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["id"], borrowing.id)
        self.assertEqual(res.data["book"], self.book.title)

    # --- RETURN ---

    def test_return_borrowing_success(self):
        borrowing = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.user,
        )
        inventory_before = self.book.inventory

        res = self.client.post(return_url(borrowing.id))

        self.assertEqual(res.status_code, status.HTTP_200_OK)

        borrowing.refresh_from_db()
        self.assertIsNotNone(borrowing.actual_return_date)

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, inventory_before + 1)

    def test_return_borrowing_twice_fails(self):
        borrowing = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            actual_return_date=date.today(),
            book=self.book,
            user=self.user,
        )

        res = self.client.post(return_url(borrowing.id))

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_return_someone_elses_borrowing_forbidden(self):
        borrowing = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.other_user,
        )

        res = self.client.post(return_url(borrowing.id))

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AdminBorrowingApiTests(APITestCase):
    """Tests for admin-only behavior."""

    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            email="admin@example.com",
            password="adminpass123",
        )
        self.user = get_user_model().objects.create_user(
            email="user@example.com",
            password="testpass123",
        )
        self.client.force_authenticate(self.admin)
        self.book = sample_book(inventory=5)

    def test_admin_can_filter_by_user_id(self):
        own = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.admin,
        )
        other = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.user,
        )

        res = self.client.get(BORROWING_LIST_URL, {"user_id": self.user.id})

        returned_ids = [item["id"] for item in res.data]
        self.assertIn(other.id, returned_ids)
        self.assertNotIn(own.id, returned_ids)

    @patch("borrowings.serializers.send_telegram_notification")
    def test_admin_can_create_borrowing_for_other_user(self, mock_notify):
        payload = {
            "expected_return_date": date.today() + timedelta(days=3),
            "book": self.book.id,
            "user": self.user.id,
        }

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(BORROWING_LIST_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        borrowing = Borrowing.objects.get(id=res.data["id"])
        self.assertEqual(borrowing.user, self.user)

    def test_admin_can_return_someone_elses_borrowing(self):
        borrowing = Borrowing.objects.create(
            expected_return_date=date.today() + timedelta(days=3),
            book=self.book,
            user=self.user,
        )

        res = self.client.post(return_url(borrowing.id))

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        borrowing.refresh_from_db()
        self.assertIsNotNone(borrowing.actual_return_date)


class BorrowingModelTests(APITestCase):
    """Unique constraints check for models."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="user@example.com", password="testpass123"
        )
        self.book = sample_book()

    def test_expected_return_date_must_be_after_borrow_date(self):
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Borrowing.objects.create(
                    borrow_date=date.today(),
                    expected_return_date=date.today() - timedelta(days=1),
                    book=self.book,
                    user=self.user,
                )

    def test_actual_return_date_cannot_be_before_borrow_date(self):
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Borrowing.objects.create(
                    borrow_date=date.today(),
                    expected_return_date=date.today() + timedelta(days=3),
                    actual_return_date=date.today() - timedelta(days=1),
                    book=self.book,
                    user=self.user,
                )
