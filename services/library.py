from models.book import Book
from models.magazine import Magazine
from models.reader import Reader
from models.library_item_copy import LibraryItemCopy
from models.loan import Loan
from models.reservation import Reservation
from models.enums import LibraryItemCopyStatus, LibraryItemCategory, LibraryItemType
from datetime import date, timedelta


class LibraryServices:
    """Manage library business operations"""
    def __init__(self):
        self._books: list[Book] = []
        self._magazines: list[Magazine] = []
        self._readers: list[Reader] = []
        self._copies: list[LibraryItemCopy] = []
        self._reservations: list[Reservation] = []
        self._loans: list[Loan] = []

    @property
    def books(self) -> tuple[Book, ...]:
        return tuple(self._books)

    @property
    def magazines(self) -> tuple[Magazine, ...]:
        return tuple(self._magazines)

    @property
    def readers(self) -> tuple[Reader, ...]:
        return tuple(self._readers)

    @property
    def copies(self) -> tuple[LibraryItemCopy, ...]:
        return tuple(self._copies)

    @property
    def reservations(self) -> tuple[Reservation, ...]:
        return tuple(self._reservations)

    @property
    def loans(self) -> tuple[Loan, ...]:
        return tuple(self._loans)
    
    def add_book(self, book: Book) -> None:
        if not isinstance(book, Book):
            raise TypeError("Book must be a Book")

        for existing_book in self._books:
            if existing_book.isbn == book.isbn:
                raise ValueError("Book with the same ISBN already exists")

        self._books.append(book)


    def add_magazine(self, magazine: Magazine) -> None:
        if not isinstance(magazine, Magazine):
            raise TypeError("Magazine must be a Magazine")

        for existing_magazine in self._magazines:
            if existing_magazine.issn == magazine.issn:
                if existing_magazine.title.lower() != magazine.title.lower():
                    raise ValueError("ISSN exists for another magazine.")

                if (
                    existing_magazine.issue_number == magazine.issue_number
                    and existing_magazine.publication_year == magazine.publication_year
                ):
                    raise ValueError("ISSN is already used for another magazine.")

        self._magazines.append(magazine)

    def add_reader(self, reader: Reader) -> None:
        if not isinstance(reader, Reader):
            raise TypeError("Reader must be a Reader")

        for existing_reader in self._readers:
            if existing_reader.email.lower() == reader.email.lower():
                raise ValueError("Reader with the same e-mail already exists in Library")

        self._readers.append(reader)

    def add_copy(self, copy: LibraryItemCopy) -> None:
        if not isinstance(copy, LibraryItemCopy):
            raise TypeError("Library item copy must be a LibraryItemCopy")
        
        if (
            copy.library_item not in self._books
            and copy.library_item not in self._magazines
        ):
            raise ValueError("Library item is not registered in Library yet")
        
        if copy in self._copies:
            raise ValueError("Copy already exists in Library")
        
        if copy.active and not copy.library_item.active:
            raise ValueError("Cannot add active copy to inactive library item")
        
        self._copies.append(copy)

    def reserve_item(
            self,
            copy: LibraryItemCopy,
            reader: Reader,
    ) -> Reservation:

        self.expire_reservations()
        
        if not isinstance(copy, LibraryItemCopy):
            raise TypeError("Library item copy must be a LibraryItemCopy")
        if copy not in self._copies:
            raise ValueError("Copy is not registered in Library yet")
        if not (copy.active and copy.library_item.active):
            raise ValueError("Copy or library item is not active")
        if copy.status != LibraryItemCopyStatus.AVAILABLE:
            raise ValueError("Copy is not available for reservation")
        if not isinstance(reader, Reader):
            raise TypeError("Reader must be a Reader")
        if reader not in self._readers:
            raise ValueError("Reader is not registered in Library yet")
        if not reader.active:
            raise ValueError("Reader is inactive")
        reservation_date = date.today()
        reservation_due_date = reservation_date + timedelta(days=7)

        reservation = Reservation(
            library_item_copy=copy,
            reader=reader,
            reservation_date=reservation_date,
            reservation_due_date=reservation_due_date,
            active=True
        )

        copy.status = LibraryItemCopyStatus.RESERVED
        self._reservations.append(reservation)
        return reservation

    def loan_item(
            self,
            copy: LibraryItemCopy,
            reader: Reader,
            loan_date: date,
            loan_due_date: date
    ) -> Loan:

        if not isinstance(copy, LibraryItemCopy):
            raise TypeError("Library item copy must be a LibraryItemCopy")
        
        self.expire_reservations()

        if copy not in self._copies:
            raise ValueError("Copy is not registered in Library yet")
        if not (copy.active and copy.library_item.active):
            raise ValueError("Copy or library item is not active")
        if not isinstance(reader, Reader):
            raise TypeError("Reader must be a Reader")
        if reader not in self._readers:
            raise ValueError("Reader is not registered in Library yet")
        if not reader.active:
            raise ValueError("Reader is inactive")
        if not isinstance(loan_date, date):
            raise TypeError("Loan date must be a date")
        if not isinstance(loan_due_date, date):
            raise TypeError("Loan due date must be a date")
        if copy.status == LibraryItemCopyStatus.LOANED:
            raise ValueError("Copy is already loaned")
        if copy.status == LibraryItemCopyStatus.UNAVAILABLE:
            raise ValueError("Copy is not available for loan")
        
        matching_reservation = None
        if copy.status == LibraryItemCopyStatus.RESERVED:
            for reservation in self._reservations:
                if (
                    reservation.library_item_copy is copy
                    and reservation.reader is reader
                    and reservation.active
                    and reservation.reservation_date <= loan_date <= reservation.reservation_due_date
                ):
                    matching_reservation = reservation
                    break
            if matching_reservation is None:
                raise ValueError("Copy is reserved for another reader or date")

        loan = Loan(
            library_item_copy=copy,
            reader=reader,
            loan_date=loan_date,
            loan_due_date=loan_due_date,
            return_date=None
        )

        if matching_reservation is not None:
            matching_reservation.cancel_or_finish_reservation()

        copy.status = LibraryItemCopyStatus.LOANED
        self._loans.append(loan)
        return loan

    def expire_reservations(self):
        for reservation in self._reservations:
            if (
                reservation.active
                and date.today() > reservation.reservation_due_date
            ):
                reservation.cancel_or_finish_reservation()

    def return_item(self, loan: Loan) -> None:

        if not isinstance(loan, Loan):
            raise TypeError("Loan must be a Loan")
        if loan not in self._loans:
            raise ValueError("Loan is not registered in Library")
        if loan.return_date is not None:
            raise ValueError("Loan is already returned")
        if loan.library_item_copy.status != LibraryItemCopyStatus.LOANED:
            raise ValueError("Library item is not marked as loaned")

        loan.return_date = date.today()
        loan.library_item_copy.status = LibraryItemCopyStatus.AVAILABLE

    def extend_loan(self, loan: Loan, new_due_date: date) -> None:
        if loan not in self._loans:
            raise ValueError("Loan is not registered in Library")
        if loan.return_date is not None:
            raise ValueError("Loan is already returned")
        if not isinstance(new_due_date, date):
            raise TypeError("Loan due date must be a date")
        if new_due_date <= loan.loan_due_date:
            raise ValueError("New due date must be later than current due date")
        loan.loan_due_date = new_due_date

    def delete_copy(self, copy: LibraryItemCopy) -> None:

        if not isinstance(copy, LibraryItemCopy):
            raise TypeError("Library item copy must be a LibraryItemCopy")
        if copy not in self._copies:
            raise ValueError("Library item copy is not registered in Library")
        if not copy.active:
            raise ValueError("Library item copy is already deleted")
        if copy.status in (
            LibraryItemCopyStatus.LOANED,
            LibraryItemCopyStatus.RESERVED
        ):
            raise ValueError("Loaned or reserved copy cannot be deleted")
        
        copy.deactivate()

    def delete_item(self, item: Book | Magazine) -> None:
        if not isinstance(item, Book | Magazine):
            raise TypeError("Library item must be a Book or Magazine")

        if item not in self._books and item not in self._magazines:
            raise ValueError("Library item is not registered in Library")

        if not item.active:
            raise ValueError("Library item is already inactive")

        for copy in self._copies:
            if (
                copy.library_item is item
                and copy.status in (
                    LibraryItemCopyStatus.LOANED,
                    LibraryItemCopyStatus.RESERVED
                )
            ):
                raise ValueError(
                    "Cannot deactivate item with loaned or reserved copies"
                )

        for copy in self._copies:
            if copy.library_item is item and copy.active:
                copy.deactivate()

        item.deactivate()

    def delete_reader(self, reader: Reader) -> None:
    
        if not isinstance(reader, Reader):
            raise TypeError("Reader must be a Reader")
        if reader not in self._readers:
            raise ValueError("Reader is not registered in Library")
        if not reader.active:
            raise ValueError("Reader is already deleted")
        
        for loan in self._loans:
            if loan.reader is reader and loan.return_date is None:
                raise ValueError("Reader have unreturned loans")
            
        for reservation in self._reservations:
            if reservation.reader is reader and reservation.active:
                reservation.cancel_or_finish_reservation()
            
        reader.deactivate()

    def activate_item(self, item: Book | Magazine) -> None:
        if not isinstance(item, Book | Magazine):
            raise TypeError("Library item must be a Book or Magazine")
        if item not in self._books and item not in self._magazines:
            raise ValueError("Library item is not registered in Library")
        item.activate()

    def activate_copy(self, copy: LibraryItemCopy) -> None:
        if not isinstance(copy, LibraryItemCopy):
            raise TypeError("Library item copy must be a LibraryItemCopy")
        if copy not in self._copies:
            raise ValueError("Library item copy is not registered in Library")
        copy.activate()

    def activate_reader(self, reader: Reader) -> None:
        if not isinstance(reader, Reader):
            raise TypeError("Reader must be a Reader")
        if reader not in self._readers:
            raise ValueError("Reader is not registered in Library")
        reader.activate()

    def get_inactive_items(self) -> tuple[Book | Magazine, ...]:
        return tuple(item for item in self._books + self._magazines if not item.active)

    def get_inactive_readers(self) -> tuple[Reader, ...]:
        return tuple(reader for reader in self._readers if not reader.active)

    def search_items(self, search: str) -> tuple[Book | Magazine, ...]:
        if not isinstance(search, str):
            raise TypeError("Search must be a string")
        
        found_items = []
        for item in self._books + self._magazines:
            if item.active and search.casefold() in item.title.casefold():
                found_items.append(item)
                
        
        return tuple(found_items)

    def search_readers(self, search: str) -> tuple[Reader, ...]:
        if not isinstance(search, str):
            raise TypeError("Search must be a string")

        found_readers = []
        for reader in self._readers:
            full_name = f"{reader.first_name} {reader.last_name}".casefold()
            if reader.active and search.casefold() in full_name:
                found_readers.append(reader)        
        
        return tuple(found_readers)

    def filter_items_by_category(self, category: LibraryItemCategory) -> tuple[Book | Magazine, ...]:
        if not isinstance(category, LibraryItemCategory):
            raise TypeError("Category must be a LibraryItemCategory")

        found_items = []
        for item in self._books + self._magazines:
            if item.active and item.category == category:
                found_items.append(item)

        return tuple(found_items)


    def filter_books_by_author(self, author: str) -> tuple[Book, ...]:
        if not isinstance(author, str):
            raise TypeError("Author must be a string")

        found_books = []
        for book in self._books:
            if book.active and author == book.author:
                found_books.append(book)

        return tuple(found_books)

    def filter_items_by_publisher(self, publisher: str) -> tuple[Book | Magazine, ...]:
        if not isinstance(publisher, str):
            raise TypeError("Publisher must be a string")
        
        found_items = []
        for item in self._books + self._magazines:
            if item.active and publisher == item.publisher:
                found_items.append(item)

        return tuple(found_items)

    def filter_items_by_type(self, item_type: LibraryItemType) -> tuple[Book | Magazine, ...]:
        if not isinstance(item_type, LibraryItemType):
            raise TypeError("Library item type must be a LibraryItemType")

        found_items = []
        for item in self._books + self._magazines:
            if item.active and item_type == item.library_item_type:
                found_items.append(item)

        return tuple(found_items)

    def get_available_items(self) -> tuple[Book | Magazine, ...]:
        active_items = []
        available_items = []

        for item in self._books + self._magazines:
            if item.active:
                active_items.append(item)

        for item in active_items:
            for copy in self._copies:
                if (
                    copy.library_item is item
                    and copy.active
                    and copy.status == LibraryItemCopyStatus.AVAILABLE
                ):
                    available_items.append(item)
                    break

        return tuple(available_items)

    def count_items(self) -> int:
        book_sum = sum(1 for book in self._books if book.active)
        magazine_sum = sum(1 for magazine in self._magazines if magazine.active)
        sum_items = book_sum + magazine_sum
        return sum_items

    def loaned_copies(self) -> int:
        loaned_sum = sum(
            1 for copy in self._copies
            if copy.status is LibraryItemCopyStatus.LOANED
        )
        return loaned_sum

    def count_active_readers(self) -> int:
        readers_sum = sum(1 for reader in self._readers if reader.active)
        return readers_sum

    
    def restore_history(
        self,
        loans: list[Loan],
        reservations: list[Reservation]
    ) -> None:
        if self._loans or self._reservations:
            raise ValueError("Library history is already loaded")

        active_loans = set()
        active_reservations = set()

        for loan in loans:
            if not isinstance(loan, Loan):
                raise TypeError("Loan must be a Loan")

            if loan.library_item_copy not in self._copies:
                raise ValueError("Loan copy is not registered")

            if loan.reader not in self._readers:
                raise ValueError("Loan reader is not registered")

            if loan.return_date is None:
                copy = loan.library_item_copy
                
                if copy in active_loans:
                    raise ValueError("Copy has multiple active loans")

                if copy.status != LibraryItemCopyStatus.LOANED:
                    raise ValueError("Active loan has incorrect copy status")

                if not copy.active or not copy.library_item.active:
                    raise ValueError("Active loan has inactive copy or item")

                active_loans.add(copy)

        for reservation in reservations:
            if not isinstance(reservation, Reservation):
                raise TypeError("Reservation must be a Reservation")

            if reservation.library_item_copy not in self._copies:
                raise ValueError("Reservation copy is not registered")

            if reservation.reader not in self._readers:
                raise ValueError("Reservation reader is not registered")

            if reservation.active:
                copy = reservation.library_item_copy

                if copy in active_reservations:
                    raise ValueError("Copy has multiple active reservations")

                if copy.status != LibraryItemCopyStatus.RESERVED:
                    raise ValueError("Active reservation has incorrect copy status")

                if not copy.active or not copy.library_item.active:
                    raise ValueError("Active reservation has inactive copy or item")

                active_reservations.add(copy)

        if active_loans & active_reservations:
            raise ValueError("Copy cannot be both loaned and reserved")

        for copy in self._copies:
            if (
                copy.status == LibraryItemCopyStatus.LOANED
                and copy not in active_loans
            ):
                raise ValueError("Loaned copy has no active loan")

            if (
                copy.status == LibraryItemCopyStatus.RESERVED
                and copy not in active_reservations
            ):
                raise ValueError("Reserved copy has no active reservation")

        self._loans.extend(loans)
        self._reservations.extend(reservations)