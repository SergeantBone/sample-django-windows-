from django.shortcuts import render

# Create your views here.
import httpx
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Book, BookImage
from .serializers import BookSerializer
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
import json

class BookList(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    def get(self, request):
        books = Book.objects.all()
        serializer = BookSerializer(books, many=True)
        return Response(serializer.data)

    def post(self, request):
        data = request.data.copy()
        if 'book_genre' in data and not data.getlist('book_genre'):
            data.pop('book_genre')

        serializer = BookSerializer(data=data)

        if serializer.is_valid():
            book = serializer.save()
            images = request.FILES.getlist("images") if request.FILES else []

            if len(images) > 5:
                book.delete()  # rollback book create
                return Response(
                    {"error": "You can upload a maximum of 5 images."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            for img in images:
                if img.size > 5 * 1024 * 1024:  # 5 MB in bytes
                    book.delete()  # rollback book create
                    return Response(
                        {"error": f"File {img.name} exceeds the 5MB limit."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            for img in images:
                BookImage.objects.create(book=book, image=img)

            return Response(BookSerializer(book).data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BookDetail(APIView):
    def get(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = BookSerializer(book)
        return Response(serializer.data)

    def put(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = BookSerializer(book, data=request.data)
        if serializer.is_valid():
            serializer.save()
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)
        book.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
