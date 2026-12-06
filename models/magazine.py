from models.library_item import LibraryItem
from models.enums import LibraryItemType, LibraryItemCategory


class Magazine(LibraryItem):
    """Represents a magazine in library system"""
    def __init__(
            self,
            title: str,
            publisher: str,
            publication_year: int,
            library_item_type: LibraryItemType,
            category: LibraryItemCategory,
            issue_number: int,
            issn: str,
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

        self.issue_number = issue_number
        self.issn = issn  
            
        
    @property
    def issue_number(self) -> int:
        return self._issue_number

    @issue_number.setter
    def issue_number(self, value: int):
        if not isinstance(value, int):
            raise TypeError("Issue number must be an integer")
        if value <= 0:
            raise ValueError("Issue number must be greater than 0")
        self._issue_number = value

    @property
    def issn(self) -> str:
        return self._issn

    @issn.setter
    def issn(self, value: str):
        if not isinstance(value, str):
            raise TypeError("ISSN must be a string")
        if not value:
            raise ValueError("ISSN cannot be empty")
        self._issn = value


    def get_details(self) -> str:
        if self.library_item_type == LibraryItemType.PHYSICAL:
            return (f"Žurnāls:\n"
                    f"Nosaukums: {self.title}\n"
                    f"ISSN: {self.issn}\n"
                    f"Izdevējs: {self.publisher}\n"
                    f"Gads: {self.publication_year}\n"
                    f"Izdevums: {self.issue_number}\n"
                    f"Nozare: {self.category.value}")
        if self.library_item_type == LibraryItemType.DIGITAL:
            return (f"E-Žurnāls:\n"
                    f"Nosaukums: {self.title}\n"
                    f"ISSN: {self.issn}\n"
                    f"Izdevējs: {self.publisher}\n"
                    f"Gads: {self.publication_year}\n"
                    f"Izdevums: {self.issue_number}\n"
                    f"Nozare: {self.category.value}\n"
                    f"Datnes nosaukums: {self.file_name}")