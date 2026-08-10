from django.urls import path
from borrowings.views import (ListCreateBorrowingView,
                              RetrieveBorrowingView,
                              ReturnBorrowingView)

app_name = "borrowings"


urlpatterns = [
    path("", ListCreateBorrowingView.as_view(), name="borrowing-list"),
    path("<int:pk>/", RetrieveBorrowingView.as_view(), name="borrowing-detail"),
    path("<int:pk>/return/", ReturnBorrowingView.as_view(), name="borrowing-return")
]
