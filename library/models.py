from datetime import date
from django.db import models
from models.enums import LibraryItemType, LibraryItemCategory, LibraryItemCopyStatus


class LibraryItem(models.Model):
    title = models.CharField(max_length=255)
    publisher = models.CharField(max_length=255)
    publication_year = models.PositiveIntegerField()
    library_item_type = models.CharField(
        max_length=20,
        choices=[(item.value, item.name) for item in LibraryItemType]
    )
    category = models.CharField(
        max_length=20,
        choices=[(item.value, item.name) for item in LibraryItemCategory]
    )
    file = models.FileField(upload_to="library_items/", blank=True, null=True)
    active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.title


class Book(LibraryItem):
    author = models.CharField(max_length=255)
    isbn = models.CharField(max_length=13)


class LibraryItemCopy(models.Model):
    library_item = models.ForeignKey(
        LibraryItem,
        on_delete=models.PROTECT,
        related_name="copies"
    )
    status = models.CharField(
        max_length=20,
        choices=[(item.value, item.name) for item in LibraryItemCopyStatus]
    )
    active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.library_item.title} - {self.status}"


class Reader(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    registration_date = models.DateField(default=date.today)
    active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Loan(models.Model):
    library_item_copy = models.ForeignKey(
        LibraryItemCopy,
        on_delete=models.PROTECT,
        related_name="loans"
    )
    reader = models.ForeignKey(
        Reader,
        on_delete=models.PROTECT,
        related_name="loans"
    )
    loan_date = models.DateField()
    loan_due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.reader} - {self.library_item_copy}"


class Magazine(LibraryItem):
    issue_number = models.CharField(max_length=10)
    issn = models.CharField(max_length=9)


class Reservation(models.Model):
    library_item_copy = models.ForeignKey(
        LibraryItemCopy,
        on_delete=models.PROTECT,
        related_name="reservations"
    )
    reader = models.ForeignKey(
        Reader,
        on_delete=models.PROTECT,
        related_name="reservations"
    )
    reservation_date = models.DateField()
    reservation_due_date = models.DateField()
    active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.reader} - {self.library_item_copy}"
