from datetime import date
from models.library_item_copy import LibraryItemCopy
from models.reader import Reader
from models.enums import LibraryItemType, LibraryItemCopyStatus


class Loan:
    """Represents a Library item loan"""
    def __init__(
            self,
            library_item_copy: LibraryItemCopy,
            reader: Reader,
            loan_date: date,
            loan_due_date: date,
            return_date: date | None = None
    ):
        if not isinstance(library_item_copy, LibraryItemCopy):
            raise TypeError("Library item copy must be a LibraryItemCopy")
        self._library_item_copy = library_item_copy

        if not isinstance(reader, Reader):
            raise TypeError("Reader must be a Reader")
        self._reader = reader

        if not isinstance(loan_date, date):
            raise TypeError("Loan date must be a date")
        if loan_date > date.today():
            raise ValueError("Loan date cannot be in future")
        self._loan_date = loan_date

        self.loan_due_date = loan_due_date
        self._return_date = None
        self.return_date = return_date
        
    @property
    def library_item_copy(self) -> LibraryItemCopy:
        return self._library_item_copy

    @property
    def reader(self) -> Reader:
        return self._reader

    @property
    def loan_date(self) -> date:
        return self._loan_date

    @property
    def loan_due_date(self) -> date:
        return self._loan_due_date

    @loan_due_date.setter
    def loan_due_date(self, value: date):
        if not isinstance(value, date):
            raise TypeError("Loan due date must be a date")
        if value < self.loan_date:
            raise ValueError("Loan due date cannot be smaller than loan date")
        if getattr(self, "_return_date", None) is not None:
            raise ValueError("Loan due date cannot be changed after return")
        self._loan_due_date = value

    @property
    def return_date(self) -> date | None:
        return self._return_date

    @return_date.setter
    def return_date(self, value: date | None):
        if not isinstance(value, date | None):
            raise TypeError("Return date must be a date or None")
        if self._return_date is not None:
            raise ValueError("Return date cannot be changed")
        if value is not None:
            if value < self.loan_date:
                raise ValueError("Return date cannot be earlier than loan date")
            if value > date.today():
                raise ValueError("Return date cannot be in future")
        self._return_date = value

    def can_read_digital(self) -> bool:
        """Allow access only while is valid an active digital loan."""

        copy = self.library_item_copy
        item = copy.library_item
        return (
            self.return_date is None
            and self.loan_date <= date.today() <= self.loan_due_date
            and copy.active
            and item.active
            and copy.status == LibraryItemCopyStatus.LOANED
            and item.library_item_type == LibraryItemType.DIGITAL
            and bool(item.file_data)
            and bool(item.file_name)
            and item.file_name.lower().endswith(".pdf")
        )
