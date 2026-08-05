from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.response import Response


from books.serializers import (BookListSerializer,
                         BookDetailSerializer)
from books.models import Book



class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all()
    serializer_class = None

    def get_serializer_class(self):
        if self.action == "list":
            return BookListSerializer
        return BookDetailSerializer


