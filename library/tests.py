import pytest
from datetime import date, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from library.models import Book, LibraryItemCopy, Loan, Magazine, Reader, Reservation


@pytest.mark.django_db
class TestLibraryFlow:

    @pytest.fixture(autouse=True)
    def setup(self, client, settings, tmp_path):
        self.client = client
        settings.MEDIA_ROOT = tmp_path

    def add_book(self, title, year=2020, author="Autors", publisher="Zvaigzne",
                 category="history", item_type="physical", isbn=None, file=None):
        data = {
            "kind": "book",
            "title": title,
            "author": author,
            "publisher": publisher,
            "publication_year": year,
            "isbn": isbn or title[:13],
            "category": category,
            "library_item_type": item_type,
        }
        if file:
            data["file"] = file
        self.client.post(reverse("add_item"), data)
        return Book.objects.get(title=title)

    def add_reader(self, first_name="Katrīna", last_name="Bērziņa", email="katrina@example.com"):
        self.client.post(reverse("readers"), {
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": "+37120000000",
        })
        return Reader.objects.get(email=email)

    def test_add_loan_return_and_summary(self):
        book = self.add_book("Mērnieku laiki")
        reader = self.add_reader()
        self.client.post(reverse("add_copy", args=[book.pk]))
        copy = LibraryItemCopy.objects.get(library_item=book)

        self.client.post(reverse("item_detail", args=[book.pk]), {
            "copy": copy.pk,
            "reader": reader.pk,
            "loan_due_date": date.today() + timedelta(days=14),
        })
        copy.refresh_from_db()
        assert copy.status == 'loaned'

        response = self.client.get(reverse("dashboard"))
        assert response.context['statistics'] == {'items': 1, 'loaned': 1, 'readers': 1}

        # Lasītājs ar izsniegumu nevar tiks dzēsts
        self.client.post(reverse("deactivate_reader", args=[reader.pk]))
        reader.refresh_from_db()
        assert reader.active

        loan = Loan.objects.get()
        self.client.post(reverse("return_loan", args=[loan.pk]))
        loan.refresh_from_db()
        copy.refresh_from_db()
        assert loan.return_date == date.today()
        assert copy.status == 'available'

        self.client.post(reverse("deactivate_reader", args=[reader.pk]))
        reader.refresh_from_db()
        assert not reader.active

    def test_duplicate_isbn_is_rejected_by_oop(self):
        self.add_book("Pirmā", isbn="123")
        response = self.client.post(reverse("add_item"), {
            "kind": "book", "title": "Otrā", "author": "A", "publisher": "B", "publication_year": 2000,
            "isbn": "123", "category": "history", "library_item_type": "physical",
        })
        assert response.status_code == 200
        assert b'same ISBN' in response.content
        assert Book.objects.count() == 1

    def test_search_filter_and_sort(self):
        self.add_book("Bērnības zeme", year=1990, author="Brigadere", publisher="Liesma")
        self.add_book("Ceļojums", year=2010, author="Brigadere", category="science")
        file = SimpleUploadedFile("e.pdf", b"%PDF-1.4")
        ebook = self.add_book("E-grāmata", year=2000, author="Cits", item_type="digital", file=file)
        self.client.post(reverse("add_copy", args=[ebook.pk]))

        def titles(**params):
            response = self.client.get(reverse("catalog"), params)
            return [book.title for book in response.context["items"]]

        assert titles(search='zeme') == ['Bērnības zeme']
        assert titles(author='Brigadere') == ['Bērnības zeme', 'Ceļojums']
        assert titles(publisher='Liesma') == ['Bērnības zeme']
        assert titles(category='science') == ['Ceļojums']
        assert titles(type='digital') == ['E-grāmata']
        assert titles(available='1') == ['E-grāmata']
        assert titles(sort='year') == ['Ceļojums', 'E-grāmata', 'Bērnības zeme']

    def test_reader_search_and_book_delete(self):
        self.add_reader("Anna", "Kalniņa", "anna@example.com")
        self.add_reader("Pēteris", "Bedrītis", "peteris@example.com")
        response = self.client.get(reverse("readers"), {"search": "anna kal"})
        assert [r.first_name for r in response.context['readers']] == ['Anna']

        book = self.add_book("Dzēšamā")
        self.client.post(reverse("add_copy", args=[book.pk]))
        self.client.post(reverse("deactivate_item", args=[book.pk]))
        book.refresh_from_db()
        assert not book.active
        assert not LibraryItemCopy.objects.get(library_item=book).active
        assert self.client.get(reverse('item_detail', args=[book.pk])).status_code == 404

    def add_magazine(self, title="Ilustrētā Zinātne", issue=1):
        self.client.post(reverse("add_item"), {
            "kind": "magazine", "title": title, "publisher": "Žurnāls", "publication_year": 2024,
            "issue_number": issue, "issn": "1234-5678", "category": "science",
            "library_item_type": "physical",
        })
        return Magazine.objects.get(title=title, issue_number=str(issue))

    def test_magazine_reservation_loan_and_cancel(self):
        magazine = self.add_magazine()
        response = self.client.get(reverse('item_detail', args=[magazine.pk]))
        assert response.status_code == 200
        assert 'Žurnāls:'.encode('utf-8') in response.content
        reader = self.add_reader()
        other = self.add_reader("Anna", "Kalniņa", "anna@example.com")
        self.client.post(reverse("add_copy", args=[magazine.pk]))
        copy = LibraryItemCopy.objects.get(library_item=magazine)

        def act(action, who):
            return self.client.post(reverse("item_detail", args=[magazine.pk]), {
                "action": action, "copy": copy.pk, "reader": who.pk,
                "loan_due_date": date.today() + timedelta(days=14),
            })

        act("reserve", reader)
        copy.refresh_from_db()
        assert copy.status == 'reserved'

        # Rezervētā kopija nevar tikt izsniegta citam lasītājam
        response = act('loan', other)
        assert response.status_code == 200
        assert b'reserved for another reader' in response.content

        # Atceļ rezervāciju, izveido jaunu rezervāciju, izsniedz kopiju
        reservation = Reservation.objects.get()
        self.client.post(reverse("cancel_reservation", args=[reservation.pk]))
        copy.refresh_from_db()
        assert copy.status == 'available'

        act("reserve", reader)
        reservation = Reservation.objects.get(active=True)
        self.client.post(reverse("loan_reservation", args=[reservation.pk]))
        reservation.refresh_from_db()
        copy.refresh_from_db()
        assert not reservation.active
        assert copy.status == 'loaned'
        assert Loan.objects.get().reader == reader

    def test_expired_reservation_is_released(self):
        magazine = self.add_magazine()
        reader = self.add_reader()
        self.client.post(reverse("add_copy", args=[magazine.pk]))
        copy = LibraryItemCopy.objects.get(library_item=magazine)
        copy.status = "reserved"
        copy.save()
        Reservation.objects.create(
            library_item_copy=copy, reader=reader,
            reservation_date=date.today() - timedelta(days=10),
            reservation_due_date=date.today() - timedelta(days=3),
        )
        self.client.get(reverse("reservations"))
        copy.refresh_from_db()
        assert copy.status == 'available'
        assert not Reservation.objects.get().active

    def test_deleting_reader_cancels_reservations(self):
        magazine = self.add_magazine()
        reader = self.add_reader()
        self.client.post(reverse("add_copy", args=[magazine.pk]))
        copy = LibraryItemCopy.objects.get(library_item=magazine)
        self.client.post(reverse("item_detail", args=[magazine.pk]), {
            "action": "reserve", "copy": copy.pk, "reader": reader.pk,
            "loan_due_date": date.today(),
        })
        self.client.post(reverse("deactivate_reader", args=[reader.pk]))
        copy.refresh_from_db()
        assert not Reservation.objects.get().active
        assert copy.status == 'available'
