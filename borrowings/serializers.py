from datetime import date

from django.contrib.auth import get_user_model
from rest_framework import serializers

from books.models import Book
from borrowings.models import Borrowing
from django.db import transaction

from telegram_bot.notifications import send_telegram_notification


class BorrowingListSerializer(serializers.ModelSerializer):
    book_id = serializers.IntegerField(source="book.id", read_only=True)
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Borrowing
        fields = ("id",
                  "borrow_date",
                  "expected_return_date",
                  "book_id",
                  "user_id",
                  "is_active")


    def get_is_active(self, obj):
        return "True" if obj.actual_return_date is None else "returned"




class BorrowingCreateSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(
        queryset=get_user_model().objects.all(),
        required=False
    )

    class Meta:
        model = Borrowing
        fields = ("id", "borrow_date", "expected_return_date", "book", "user")


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and not request.user.is_superuser:
            self.fields.pop("user", None)


    def validate(self, attrs):
        request = self.context["request"]
        target_user = attrs.get("user")

        if target_user and target_user != request.user:
            if not request.user.is_superuser:
                raise serializers.ValidationError(
                    {"user": "Only admins can create borrowings for other users"}
                )
        else:
            attrs["user"] = request.user

        return attrs

    def create(self, validated_data):
        book = validated_data["book"]

        with transaction.atomic():
            book = Book.objects.select_for_update().get(pk=book.pk)

            if book.inventory < 1:
                raise serializers.ValidationError(
                    {"book": "This book is out of stock"}
                )

            book.inventory -= 1
            book.save(update_fields=["inventory"])

            borrowing = Borrowing.objects.create(**validated_data)

        message = (
            f"<b> New Borrowing Created!</b>\n\n"
            f"<b>User:</b> {borrowing.user.email}\n"
            f"<b>Book:</b> {borrowing.book.title}\n"
            f"<b>Borrow Date:</b> {borrowing.borrow_date}\n"
            f"<b>Expected Return:</b> {borrowing.expected_return_date}"
        )

        transaction.on_commit(lambda: send_telegram_notification(message))

        return borrowing

class BorrowingReturnSerializer(serializers.ModelSerializer):

    class Meta:
        model = Borrowing
        fields = ("actual_return_date",)

    def validate(self, attrs):
        borrowing = self.instance

        if borrowing.actual_return_date is not None:
            raise serializers.ValidationError(
                "This borrowing has already been returned."
            )

        return attrs


    def update(self, instance, validated_data):
        with transaction.atomic():
            instance.actual_return_date = validated_data.get(
                "actual_return_date", date.today()
            )
            instance.save(update_fields=["actual_return_date"])

            book = Book.objects.select_for_update().get(pk=instance.book_id)
            book.inventory += 1
            book.save(update_fields=["inventory"])

        return instance


class BorrowingDetailSerializer(serializers.ModelSerializer):
    book = serializers.SlugRelatedField(
        many=False, queryset=Book.objects.all(),
        slug_field="title"
    )
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    user_first_name = serializers.CharField(source="user.first_name", read_only=True)
    user_last_name = serializers.CharField(source="user.last_name", read_only=True)
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Borrowing
        fields = ("id",
                  "borrow_date",
                  "expected_return_date",
                  "actual_return_date",
                  "book",
                  "user_id",
                  "user_first_name",
                  "user_last_name",
                  "is_active")


    def get_is_active(self, obj):
        return "True" if obj.actual_return_date is None else "returned"
