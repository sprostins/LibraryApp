from datetime import date, timedelta
from models.library_item_copy import LibraryItemCopy
from models.reader import Reader
from models.enums import LibraryItemCopyStatus


class Reservation:
    """Represents a Library item reservation"""
    def __init__(
            self,
            library_item_copy: LibraryItemCopy,
            reader: Reader,
            reservation_date: date,
            reservation_due_date: date,
            active: bool = True
    ):
        if not isinstance(library_item_copy, LibraryItemCopy):
            raise TypeError("Library item copy must be a LibraryItemCopy")
        self._library_item_copy = library_item_copy

        if not isinstance(reader, Reader):
            raise TypeError("Reader must be a Reader")
        self._reader = reader

        if not isinstance(reservation_date, date):
            raise TypeError("Reservation date must be a date")
        if reservation_date > date.today():
            raise ValueError("Reservation date cannot be in future")
        self._reservation_date = reservation_date

        if not isinstance(reservation_due_date, date):
            raise TypeError("Reservation due date must be a date")
        if reservation_due_date < reservation_date:
            raise ValueError("Reservation due date cannot be earlier than reservation date")
        if reservation_due_date > reservation_date + timedelta(days=7):
            raise ValueError("Reservation time cannot be longer than one week")
        self._reservation_due_date = reservation_due_date

        if not isinstance(active, bool):
            raise TypeError("Active must be a bool")
        self._active = active
        
    @property
    def library_item_copy(self) -> LibraryItemCopy:
        return self._library_item_copy

    @property
    def reader(self) -> Reader:
        return self._reader

    @property
    def reservation_date(self) -> date:
        return self._reservation_date

    @property
    def reservation_due_date(self) -> date:
        return self._reservation_due_date

    @property
    def active(self) -> bool:
        return self._active


    def cancel_or_finish_reservation(self):
        if not self._active:
            raise ValueError("Reservation is already inactive")
        self._active = False

        if self.library_item_copy.status == LibraryItemCopyStatus.RESERVED:
            self.library_item_copy.status = LibraryItemCopyStatus.AVAILABLE