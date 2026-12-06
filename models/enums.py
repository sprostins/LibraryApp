from enum import Enum


class LibraryItemType(Enum):
    """Represents a library item type"""
    PHYSICAL = "physical"
    DIGITAL = "digital"


class LibraryItemCopyStatus(Enum):
    """Represents a library item copy status"""
    AVAILABLE = "available"
    RESERVED = "reserved"
    LOANED = "loaned"
    UNAVAILABLE = "unavailable"

class LibraryItemCategory(Enum):
    """Represents a categories for a library items"""
    HISTORY = "history"
    SCIENCE = "science"
    FANTASY = "fantasy"
    DETECTIVE = "detective"
    ROMANCE = "romance"