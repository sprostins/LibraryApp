from pathlib import Path

from django.core.files.base import ContentFile

from library.models import Book as ORMBook
from library.models import LibraryItem as ORMLibraryItem
from library.models import LibraryItemCopy as ORMCopy
from library.models import Loan as ORMLoan
from library.models import Magazine as ORMMagazine
from library.models import Reader as ORMReader
from library.models import Reservation as ORMReservation
from models.book import Book as OOPBook
from models.enums import LibraryItemCategory, LibraryItemCopyStatus, LibraryItemType
from models.library_item import LibraryItem as OOPLibraryItem
from models.library_item_copy import LibraryItemCopy as OOPCopy
from models.loan import Loan as OOPLoan
from models.magazine import Magazine as OOPMagazine
from models.reader import Reader as OOPReader
from models.reservation import Reservation as OOPReservation


# Library items (Book, Magazine)

def _common_to_domain(orm_item: ORMLibraryItem) -> dict:
    file_name, file_data = None, None

    if orm_item.library_item_type == LibraryItemType.DIGITAL.value:
        file_name = Path(orm_item.file.name).name
        with orm_item.file.open("rb") as file:
            file_data = file.read()

    return {
        "title": orm_item.title,
        "publisher": orm_item.publisher,
        "publication_year": orm_item.publication_year,
        "library_item_type": LibraryItemType(orm_item.library_item_type),
        "category": LibraryItemCategory(orm_item.category),
        "file_name": file_name,
        "file_data": file_data,
        "active": orm_item.active,
    }


def _common_to_orm(oop_item: OOPLibraryItem, orm_item: ORMLibraryItem) -> None:
    orm_item.title = oop_item.title
    orm_item.publisher = oop_item.publisher
    orm_item.publication_year = oop_item.publication_year
    orm_item.library_item_type = oop_item.library_item_type.value
    orm_item.category = oop_item.category.value
    orm_item.active = oop_item.active

    # The file is stored only once, when the item is created.
    if orm_item.pk is None and oop_item.file_data is not None:
        orm_item.file = ContentFile(oop_item.file_data, name=oop_item.file_name)


def book_to_domain(orm_book: ORMBook) -> OOPBook:
    return OOPBook(
        **_common_to_domain(orm_book),
        author=orm_book.author,
        isbn=orm_book.isbn
    )


def book_to_orm(oop_book: OOPBook, orm_book: ORMBook) -> ORMBook:
    _common_to_orm(oop_book, orm_book)
    orm_book.author = oop_book.author
    orm_book.isbn = oop_book.isbn
    return orm_book


def magazine_to_domain(orm_magazine: ORMMagazine) -> OOPMagazine:
    return OOPMagazine(
        **_common_to_domain(orm_magazine),
        issue_number=int(orm_magazine.issue_number),
        issn=orm_magazine.issn
    )


def magazine_to_orm(oop_magazine: OOPMagazine, orm_magazine: ORMMagazine) -> ORMMagazine:
    _common_to_orm(oop_magazine, orm_magazine)
    orm_magazine.issue_number = str(oop_magazine.issue_number)
    orm_magazine.issn = oop_magazine.issn
    return orm_magazine


# Reader

def reader_to_domain(orm_reader: ORMReader) -> OOPReader:
    return OOPReader(
        first_name=orm_reader.first_name,
        last_name=orm_reader.last_name,
        email=orm_reader.email,
        phone=orm_reader.phone,
        registration_date=orm_reader.registration_date,
        active=orm_reader.active
    )


def reader_to_orm(oop_reader: OOPReader, orm_reader: ORMReader) -> ORMReader:
    orm_reader.first_name = oop_reader.first_name
    orm_reader.last_name = oop_reader.last_name
    orm_reader.email = oop_reader.email
    orm_reader.phone = oop_reader.phone
    orm_reader.registration_date = oop_reader.registration_date
    orm_reader.active = oop_reader.active
    return orm_reader


# Copy

def copy_to_domain(orm_copy: ORMCopy, oop_item: OOPLibraryItem) -> OOPCopy:
    return OOPCopy(
        library_item=oop_item,
        status=LibraryItemCopyStatus(orm_copy.status),
        active=orm_copy.active
    )


def copy_to_orm(oop_copy: OOPCopy, orm_copy: ORMCopy, item_id: int) -> ORMCopy:
    orm_copy.library_item_id = item_id
    orm_copy.status = oop_copy.status.value
    orm_copy.active = oop_copy.active
    return orm_copy


# Loan

def loan_to_domain(orm_loan: ORMLoan, oop_copy: OOPCopy, oop_reader: OOPReader) -> OOPLoan:
    return OOPLoan(
        library_item_copy=oop_copy,
        reader=oop_reader,
        loan_date=orm_loan.loan_date,
        loan_due_date=orm_loan.loan_due_date,
        return_date=orm_loan.return_date
    )


def loan_to_orm(oop_loan: OOPLoan, orm_loan: ORMLoan, copy_id: int, reader_id: int) -> ORMLoan:
    orm_loan.library_item_copy_id = copy_id
    orm_loan.reader_id = reader_id
    orm_loan.loan_date = oop_loan.loan_date
    orm_loan.loan_due_date = oop_loan.loan_due_date
    orm_loan.return_date = oop_loan.return_date
    return orm_loan


# Reservation

def reservation_to_domain(
    orm_reservation: ORMReservation,
    oop_copy: OOPCopy,
    oop_reader: OOPReader
) -> OOPReservation:
    return OOPReservation(
        library_item_copy=oop_copy,
        reader=oop_reader,
        reservation_date=orm_reservation.reservation_date,
        reservation_due_date=orm_reservation.reservation_due_date,
        active=orm_reservation.active
    )


def reservation_to_orm(
    oop_reservation: OOPReservation,
    orm_reservation: ORMReservation,
    copy_id: int,
    reader_id: int
) -> ORMReservation:
    orm_reservation.library_item_copy_id = copy_id
    orm_reservation.reader_id = reader_id
    orm_reservation.reservation_date = oop_reservation.reservation_date
    orm_reservation.reservation_due_date = oop_reservation.reservation_due_date
    orm_reservation.active = oop_reservation.active
    return orm_reservation
