from datetime import date


class Reader:
    """Represents a registered reader in library system"""
    def __init__(
            self,
            first_name: str,
            last_name: str,
            email: str,
            phone: str,
            active: bool = True,
            registration_date: date | None = None
    ):
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.phone = phone

        if not isinstance(active, bool):
            raise TypeError("Active must be a bool")
        self._active = active

        if registration_date is None:
            registration_date = date.today()

        if not isinstance(registration_date, date):
            raise TypeError("Registration date must be a date")

        if registration_date > date.today():
            raise ValueError("Registration date cannot be in future")

        self._registration_date = registration_date

    @property
    def first_name(self) -> str:
        return self._first_name

    @first_name.setter
    def first_name(self, value: str):
        if not isinstance(value, str):
            raise TypeError("First name must be a string")
        if not value:
            raise ValueError("First name cannot be empty")
        self._first_name = value

    @property
    def last_name(self) -> str:
        return self._last_name

    @last_name.setter
    def last_name(self, value: str):
        if not isinstance(value, str):
            raise TypeError("Last name must be string")
        if not value:
            raise ValueError("Last name cannot be empty")
        self._last_name = value

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str):
        if not isinstance(value, str):
            raise TypeError("Email must be a string")
        if not value:
            raise ValueError("E-mail cannot be empty")
        if value.count("@") != 1:
            raise ValueError("Wrong email format")
        name, domain = value.split("@", 1)
        if not name or not "." in domain:
            raise ValueError("Wrong email format")
        domain_name, tld = domain.split(".", 1)
        if not domain_name or not tld:
            raise ValueError("Wrong email format")
        self._email = value

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str):
        if not isinstance(value, str):
            raise TypeError("Phone must be a string")
        if not value:
            raise ValueError("Phone cannot be empty")
        if not value.startswith("+"):
            raise ValueError("Phone must start with '+'")
        self._phone = value

    @property
    def registration_date(self) -> date:
        return self._registration_date

    @property
    def active(self) -> bool:
        return self._active

    def deactivate(self) -> None:
        if not self._active:
            raise ValueError("Reader is already inactive")
        self._active = False

    def activate(self) -> None:
        if self._active:
            raise ValueError("Reader is already active")
        self._active = True