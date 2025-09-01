from django.db import models

# Create your models here.
from django.db import models
from authors.models import Author

class Book(models.Model):
    title = models.CharField(max_length=200)
    published_date = models.DateField(null=True, blank=True)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="books")
    book_genre = models.JSONField(default=list, blank=True)  # will store a list

    def __str__(self):
        return self.title

class BookImage(models.Model):
    book = models.ForeignKey(Book, related_name="images", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="book_images/")

    def __str__(self):
        return f"Image for {self.book.title}"