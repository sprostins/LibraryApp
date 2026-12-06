from models.library_item import LibraryItem
from models.enums import LibraryItemType, LibraryItemCategory


class Book(LibraryItem):
    """Represents a book in the library system"""
    def __init__(
            self,
            title: str,
            publisher: str,
            publication_year: int,
            library_item_type: LibraryItemType,
            category: LibraryItemCategory,
            author: str,
            isbn: str,
            file_name: str | None = None,
            file_data: bytes | None = None,
            active: bool = True
    ):
        super().__init__(
            title,
            publisher,
            publication_year,
            library_item_type,
            category,
            file_name,
            file_data,
            active
        )
        self.author = author
        self.isbn = isbn  
    

    @property
    def author(self) -> str:
        return self._author

    @author.setter
    def author(self, value: str):
        if not isinstance(value, str):
            raise TypeError("Author must be a string")
        if not value:
            raise ValueError("Author cannot be empty")
        self._author = value

    @property
    def isbn(self) -> str:
        return self._isbn

    @isbn.setter
    def isbn(self, value: str):
        if not isinstance(value, str):
            raise TypeError("ISBN must be a string")
        if not value:
            raise ValueError("ISBN cannot be empty")
        self._isbn = value


    def get_details(self) -> str:
        if self.library_item_type == LibraryItemType.PHYSICAL:
            return (f"Grāmata:\n"
                    f"Autors: {self.author}\n"
                    f"Nosaukums: {self.title}\n"
                    f"ISBN: {self.isbn}\n"
                    f"Izdevējs: {self.publisher}\n"
                    f"Gads: {self.publication_year}\n"
                    f"Nozare: {self.category.value}")
        if self.library_item_type == LibraryItemType.DIGITAL:
            return (f"E-Grāmata:\n"
                    f"Autors: {self.author}\n"
                    f"Nosaukums: {self.title}\n"
                    f"ISBN: {self.isbn}\n"
                    f"Izdevējs: {self.publisher}\n"
                    f"Gads: {self.publication_year}\n"
                    f"Nozare: {self.category.value}\n"
                    f"Datnes nosaukums: {self.file_name}")