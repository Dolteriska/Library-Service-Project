from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.response import Response
from books.permissions import IsAdminOrReadOnly

from books.serializers import (BookListSerializer,
                         BookDetailSerializer)
from books.models import Book



class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all()
    serializer_class = None
    # permission_classes = [IsAdminOrReadOnly] <- will enable later after JWT auth set up

    def get_serializer_class(self):
        if self.action == "list":
            return BookListSerializer
        return BookDetailSerializer


