from rest_framework import generics
from rest_framework.exceptions import PermissionDenied

from borrowings.serializers import (BorrowingDetailSerializer,
                                    BorrowingListSerializer,
                                    BorrowingCreateSerializer,
                                    BorrowingReturnSerializer)
from borrowings.models import Borrowing
from drf_spectacular.utils import (
    extend_schema_view,
    extend_schema,
    OpenApiParameter,
    OpenApiTypes,
    OpenApiExample,
)



@extend_schema_view(
    get=extend_schema(
        summary="List borrowings",
        description=(
            "Returns a list of borrowings."
        ),
        parameters=[
            OpenApiParameter(
                name="user_id",
                type=OpenApiTypes.INT,
                location="query",
                description=(
                    "Filter borrowings by user id. **Admins only** — "
                    "returns 403 if used by a non-admin user."
                ),
                required=False,
            ),
            OpenApiParameter(
                name="is_active",
                type=OpenApiTypes.STR,
                location="query",
                description=(
                    "Filter by borrowing status. Accepts `true`/`1` for borrowings "
                    "not yet returned (actual_return_date is null), or `false`/`0` "
                    "for already returned borrowings."
                ),
                required=False,
            ),
        ],
    ),
    post=extend_schema(
        summary="Create a new borrowing",
        description=(
            "Creates a new borrowing for the authenticated user.\n\n"
            "**Business logic:**\n"
            "- Validates that the selected book has inventory greater than 0 "
            "(rejects the request with a validation error otherwise).\n"
            "- Decreases the book's inventory by 1.\n"
            "- Automatically attaches the currently authenticated user to the "
            "borrowing (the `user` field is not taken from the request body).\n"
            "- Sends a Telegram notification to the library's notification chat "
            "with the borrowing details.\n\n"
            "Requires authentication."
        ),
        examples=[
            OpenApiExample(
                "Create borrowing request",
                value={
                    "expected_return_date": "2026-08-20",
                    "book": 3,
                },
                request_only=True,
            ),
        ],
    ),
)
class ListCreateBorrowingView(generics.ListCreateAPIView):
    queryset = Borrowing.objects.all()



    def get_serializer_class(self):
        if self.request.method == "POST":
            return BorrowingCreateSerializer
        return BorrowingListSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context


    def get_queryset(self):
        queryset = Borrowing.objects.select_related("user", "book")
        user = self.request.user

        user_id = self.request.query_params.get("user_id")
        if user_id is not None:
            if not user.is_superuser:
                raise PermissionDenied(
                    "You do not have permission to use such query parameters"
                )
            queryset = queryset.filter(user_id=user_id)

        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            if is_active.lower() in ("true", "1"):
                queryset = queryset.filter(actual_return_date__isnull=True)
            elif is_active.lower() in ("false", "0"):
                queryset = queryset.filter(actual_return_date__isnull=False)

        return queryset


class RetrieveBorrowingView(generics.RetrieveAPIView):
    queryset = Borrowing.objects.all()
    serializer_class = BorrowingDetailSerializer


@extend_schema(
    summary="Return a borrowed book",
    description="Sets actual_return_date to today and increases book inventory by 1. "
                "Only the borrowing's owner or an admin can call this. Cannot be returned twice.",
)
class ReturnBorrowingView(generics.UpdateAPIView):
    queryset = Borrowing.objects.all()
    serializer_class = BorrowingReturnSerializer
    http_method_names = ["post"]


    def get_object(self):
        obj = super().get_object()

        if obj.user != self.request.user and not self.request.user.is_superuser:
            raise PermissionDenied(
                "You do not have permission to return this borrowing"
            )

        return obj

    def post(self, request, *args, **kwargs):
        return self.partial_update(request, *args, **kwargs)

