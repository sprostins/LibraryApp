from models.library_item import LibraryItem
from models.enums import LibraryItemCopyStatus


class LibraryItemCopy:
    """Represents a real copy of a library item or a digital licence"""
    def __init__(
            self,
            library_item: LibraryItem,
            status: LibraryItemCopyStatus,            
            active: bool = True
    ):
        if not isinstance(library_item, LibraryItem):
            raise TypeError("Library item must be a LibraryItem")
        self._library_item = library_item

        self.status = status

        if not isinstance(active, bool):
            raise TypeError("Active must be a bool")
        if self.library_item.active is False and active is True:
            raise ValueError("Inactive library item cannot have active copy")
        self._active = active


    @property
    def library_item(self) -> LibraryItem:
        return self._library_item

    @property
    def status(self) -> LibraryItemCopyStatus:
        return self._status

    @status.setter
    def status(self, value: LibraryItemCopyStatus):
        if not isinstance(value, LibraryItemCopyStatus):
            raise TypeError("Status type must be a LibraryItemCopyStatus")
        self._status = value

    @property
    def active(self) -> bool:
        return self._active

    def deactivate(self) -> None:
        if not self._active:
            raise ValueError("Library item copy is already inactive")
        if self._status in (
            LibraryItemCopyStatus.LOANED,
            LibraryItemCopyStatus.RESERVED
        ):
            raise ValueError("Loaned or reserved copy cannot be deactivated")

        self._active = False
        self._status = LibraryItemCopyStatus.UNAVAILABLE

    def activate(self) -> None:
        if self._active:
            raise ValueError("Library item copy is already active")
        if not self.library_item.active:
            raise ValueError("Library item must be activated first")

        self._active = True
        self._status = LibraryItemCopyStatus.AVAILABLE