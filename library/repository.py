from django.db import transaction

from library.mappers import (
    book_to_domain, book_to_orm,
    magazine_to_domain, magazine_to_orm,
    reader_to_domain, reader_to_orm,
    copy_to_domain, copy_to_orm,
    loan_to_domain, loan_to_orm,
    reservation_to_domain, reservation_to_orm,
)
from library.models import Book as ORMBook
from library.models import LibraryItemCopy as ORMCopy
from library.models import Loan as ORMLoan
from library.models import Magazine as ORMMagazine
from library.models import Reader as ORMReader
from library.models import Reservation as ORMReservation
from models.book import Book
from models.library_item import LibraryItem
from models.library_item_copy import LibraryItemCopy
from models.loan import Loan
from models.magazine import Magazine
from models.reader import Reader
from models.reservation import Reservation
from services.library import LibraryServices


class LibraryRepository:
    """Loads the library from PostgreSQL into OOP objects and saves them back."""

    def __init__(self):
        self.library = LibraryServices()
        self.items: dict[int, LibraryItem] = {}
        self.readers: dict[int, Reader] = {}
        self.copies: dict[int, LibraryItemCopy] = {}
        self.loans: dict[int, Loan] = {}
        self.reservations: dict[int, Reservation] = {}
        self._ids: dict[object, int] = {}
        self._load()

    def _remember(self, storage: dict, pk: int, obj) -> None:
        storage[pk] = obj
        self._ids[obj] = pk

    def id_of(self, obj) -> int | None:
        return self._ids.get(obj)

    def ids_of(self, objects) -> list[int]:
        return [self._ids[obj] for obj in objects]

    # Loading

    def _load(self) -> None:
        for orm_book in ORMBook.objects.all():
            book = book_to_domain(orm_book)
            self.library.add_book(book)
            self._remember(self.items, orm_book.pk, book)

        for orm_magazine in ORMMagazine.objects.all():
            magazine = magazine_to_domain(orm_magazine)
            self.library.add_magazine(magazine)
            self._remember(self.items, orm_magazine.pk, magazine)

        for orm_reader in ORMReader.objects.all():
            reader = reader_to_domain(orm_reader)
            self.library.add_reader(reader)
            self._remember(self.readers, orm_reader.pk, reader)

        for orm_copy in ORMCopy.objects.all():
            copy = copy_to_domain(orm_copy, self.items[orm_copy.library_item_id])
            self.library.add_copy(copy)
            self._remember(self.copies, orm_copy.pk, copy)

        loans = []
        for orm_loan in ORMLoan.objects.all():
            loan = loan_to_domain(
                orm_loan,
                self.copies[orm_loan.library_item_copy_id],
                self.readers[orm_loan.reader_id]
            )
            loans.append(loan)
            self._remember(self.loans, orm_loan.pk, loan)

        reservations = []
        for orm_reservation in ORMReservation.objects.all():
            reservation = reservation_to_domain(
                orm_reservation,
                self.copies[orm_reservation.library_item_copy_id],
                self.readers[orm_reservation.reader_id]
            )
            reservations.append(reservation)
            self._remember(self.reservations, orm_reservation.pk, reservation)

        self.library.restore_history(loans, reservations)

        # Reservations older than a week are expired by OOP and saved immediately.
        active_before = [r for r in reservations if r.active]
        self.library.expire_reservations()
        self.save_reservations([r for r in active_before if not r.active])

    # Saving single objects

    def save_item(self, item: LibraryItem) -> int:
        pk = self.id_of(item)
        if isinstance(item, Book):
            orm_item = ORMBook.objects.get(pk=pk) if pk else ORMBook()
            book_to_orm(item, orm_item).save()
        elif isinstance(item, Magazine):
            orm_item = ORMMagazine.objects.get(pk=pk) if pk else ORMMagazine()
            magazine_to_orm(item, orm_item).save()
        else:
            raise TypeError("Unknown library item type")
        self._remember(self.items, orm_item.pk, item)
        return orm_item.pk

    def save_reader(self, reader: Reader) -> int:
        pk = self.id_of(reader)
        orm_reader = ORMReader.objects.get(pk=pk) if pk else ORMReader()
        reader_to_orm(reader, orm_reader).save()
        self._remember(self.readers, orm_reader.pk, reader)
        return orm_reader.pk

    def save_copy(self, copy: LibraryItemCopy) -> int:
        pk = self.id_of(copy)
        orm_copy = ORMCopy.objects.get(pk=pk) if pk else ORMCopy()
        copy_to_orm(copy, orm_copy, self.id_of(copy.library_item)).save()
        self._remember(self.copies, orm_copy.pk, copy)
        return orm_copy.pk

    def save_loan(self, loan: Loan) -> int:
        pk = self.id_of(loan)
        orm_loan = ORMLoan.objects.get(pk=pk) if pk else ORMLoan()
        loan_to_orm(
            loan,
            orm_loan,
            self.id_of(loan.library_item_copy),
            self.id_of(loan.reader)
        ).save()
        self._remember(self.loans, orm_loan.pk, loan)
        return orm_loan.pk

    def save_reservation(self, reservation: Reservation) -> int:
        pk = self.id_of(reservation)
        orm_reservation = ORMReservation.objects.get(pk=pk) if pk else ORMReservation()
        reservation_to_orm(
            reservation,
            orm_reservation,
            self.id_of(reservation.library_item_copy),
            self.id_of(reservation.reader)
        ).save()
        self._remember(self.reservations, orm_reservation.pk, reservation)
        return orm_reservation.pk

    # Saving results of business operations

    @transaction.atomic
    def save_reservations(self, reservations) -> None:
        """Reservation and its copy status change together."""
        for reservation in reservations:
            self.save_copy(reservation.library_item_copy)
            self.save_reservation(reservation)

    @transaction.atomic
    def save_loan_with_copy(self, loan: Loan) -> int:
        """Issue or return: loan, copy status and a finished reservation."""
        copy = loan.library_item_copy
        self.save_copy(copy)
        self.save_reservations(
            r for r in self.library.reservations if r.library_item_copy is copy
        )
        return self.save_loan(loan)

    @transaction.atomic
    def save_deactivated_item(self, item: LibraryItem) -> None:
        """Save deactivated item and its copies."""
        self.save_item(item)
        for copy in self.library.copies:
            if copy.library_item is item:
                self.save_copy(copy)
        self.save_reservations(
            r for r in self.library.reservations if r.library_item_copy.library_item is item
        )

    @transaction.atomic
    def save_deactivated_reader(self, reader: Reader) -> None:
        """Reader deletion also cancels the reader's reservations."""
        self.save_reader(reader)
        self.save_reservations(r for r in self.library.reservations if r.reader is reader)
