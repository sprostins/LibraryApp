from abc import ABC, abstractmethod
from models.enums import LibraryItemType, LibraryItemCategory
from datetime import date


class LibraryItem(ABC):
    """Represents unique item from library"""
    def __init__(
            self,
            title: str,
            publisher: str,
            publication_year: int,
            library_item_type: LibraryItemType,
            category: LibraryItemCategory,
            file_name: str | None = None,
            file_data: bytes | None = None,
            active: bool = True
    ):
        self.title = title
        self.publisher = publisher
        self.publication_year = publication_year

        if not isinstance(library_item_type, LibraryItemType):
            raise TypeError("Library item type must be a LibraryItemType")
        self._library_item_type = library_item_type

        self.category = category

        if not isinstance(file_name, str | None):
            raise TypeError("File name must be a string or None")
        if self.library_item_type == LibraryItemType.DIGITAL and not file_name:
            raise ValueError("File name cannot be empty")
        if self.library_item_type == LibraryItemType.PHYSICAL and file_name is not None:
            raise ValueError("Physical item cannot have file name")
        self._file_name = file_name
        

        if not isinstance(file_data, bytes | None):
            raise TypeError("File data must be bytes or None")
        if self.library_item_type == LibraryItemType.DIGITAL and file_data is None:
            raise ValueError("File data cannot be empty")
        if self.library_item_type == LibraryItemType.PHYSICAL and file_data is not None:
            raise ValueError("Physical item cannot have file data")
        self._file_data = file_data

        if not isinstance(active, bool):
            raise TypeError("Active must be a bool")
        self._active = active


    @property
    def title(self) -> str:
        return self._title
    
    @title.setter
    def title(self, value: str):
        if not isinstance(value, str):
            raise TypeError("Title must be a string")
        if not value:
            raise ValueError("Title cannot be empty")
        self._title = value

    @property
    def publisher(self) -> str:
        return self._publisher

    @publisher.setter
    def publisher(self, value: str):
        if not isinstance(value, str):
            raise TypeError("Publisher must be a string")
        if not value:
            raise ValueError("Publisher cannot be empty")
        self._publisher = value

    @property
    def publication_year(self) -> int:
        return self._publication_year

    @publication_year.setter
    def publication_year(self, value: int):
        if not isinstance(value, int):
            raise TypeError("Publication year must be an integer")
        if not 0 < value <= date.today().year:
            raise ValueError(f"Publication year must be between 1 and {date.today().year}")
        self._publication_year = value

    @property
    def library_item_type(self) -> LibraryItemType:
        return self._library_item_type
    
    @property
    def category(self) -> LibraryItemCategory:
        return self._category
    
    @category.setter
    def category(self, value: LibraryItemCategory):
        if not isinstance(value, LibraryItemCategory):
            raise TypeError("Category must be a LibraryItemCategory")
        self._category = value

    @property
    def file_name(self) -> str | None:
        return self._file_name
    
    @property
    def file_data(self) -> bytes | None:
        return self._file_data
    
    @property
    def active(self) -> bool:
        return self._active

    @abstractmethod
    def get_details(self) -> str:
        pass

    def deactivate(self) -> None:
        if not self._active:
            raise ValueError("Library item is already inactive")
        self._active = False

    def activate(self) -> None:
        if self._active:
            raise ValueError("Library item is already active")
        self._active = True