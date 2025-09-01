from rest_framework import serializers
from .models import Book, BookImage

class BookImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookImage
        fields = ["id", "image"]

class BookSerializer(serializers.ModelSerializer):
    images = BookImageSerializer(many=True, read_only=True)
    book_genre = serializers.ListField(child=serializers.CharField(), required=False, default=[])

    def to_internal_value(self, data):
        # Only transform book_genre if it exists
        book_genre = data.getlist('book_genre') if hasattr(data, 'getlist') else data.get('book_genre')
        if book_genre and isinstance(book_genre, list):
            data._mutable = True  # if QueryDict is immutable
            data.setlist('book_genre', book_genre)
        return super().to_internal_value(data)
    class Meta:
        model = Book
        fields = ["id", "title", "author", "published_date", "book_genre", "images"]