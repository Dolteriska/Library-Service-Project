from rest_framework import generics
from rest_framework.exceptions import PermissionDenied

from borrowings.serializers import (BorrowingDetailSerializer,
                                    BorrowingListSerializer,
                                    BorrowingCreateSerializer,
                                    BorrowingReturnSerializer)
from borrowings.models import Borrowing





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

