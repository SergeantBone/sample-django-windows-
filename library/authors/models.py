from django.db import models

# Create your models here.
from django.db import models

class Author(models.Model):
    name = models.CharField(max_length=200)
    birthdate = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.name
