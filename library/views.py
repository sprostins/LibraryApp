from datetime import date, timedelta
from io import BytesIO

from django.contrib import messages
from django.core import signing
from django.http import FileResponse, Http404
from django.urls import reverse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from library.forms import CopyActionForm, LibraryItemForm, ReaderForm
from library.models import LibraryItem as ORMLibraryItem
from library.models import Loan as ORMLoan
from library.models import Reader as ORMReader
from library.models import Reservation as ORMReservation
from library.models import Book as ORMBook
from library.models import Magazine as ORMMagazine
from library.repository import LibraryRepository
from models.book import Book
from models.enums import LibraryItemCategory, LibraryItemCopyStatus, LibraryItemType
from models.library_item_copy import LibraryItemCopy
from models.magazine import Magazine
from models.reader import Reader


# Kārtošana ir vienīgā lieta, ko izpilda Django pusē (ORM order_by).
ITEM_SORTING = {
    "title": ("title", "-publication_year"),
    "year": ("-publication_year", "title"),
}

DEFAULT_LOAN_DAYS = 14


def _common(items, other):
    """Keep only items that also appear in the other OOP result."""
    return [item for item in items if item in other]

def _not_found():
    raise Http404()

def _get_or_404(storage: dict, pk: int):
    obj = storage.get(pk)
    if obj is None or not getattr(obj, "active", True):
        raise Http404()
    return obj


# Kopsavilkums

def dashboard(request):
    library = LibraryRepository().library
    statistics = {
        "items": library.count_items(),
        "loaned": library.loaned_copies(),
        "readers": library.count_active_readers(),
    }
    return render(request, "library/dashboard.html", {"statistics": statistics})


# Izdevumi (Grāmatas un Žurnāli)

def catalog(request):
    repository = LibraryRepository()
    library = repository.library

    search = request.GET.get("search", "").strip()
    author = request.GET.get("author", "")
    publisher = request.GET.get("publisher", "")
    category = request.GET.get("category", "")
    item_type = request.GET.get("type", "")
    available = request.GET.get("available") == "1"
    sort = request.GET.get("sort", "title")

    found = library.search_items(search)

    if author:
        found = _common(found, library.filter_books_by_author(author))
    if publisher:
        found = _common(found, library.filter_items_by_publisher(publisher))
    if category in [item.value for item in LibraryItemCategory]:
        found = _common(found, library.filter_items_by_category(LibraryItemCategory(category)))
    if item_type in [item.value for item in LibraryItemType]:
        found = _common(found, library.filter_items_by_type(LibraryItemType(item_type)))
    if available:
        found = _common(found, library.get_available_items())

    item_list = ORMLibraryItem.objects.filter(
        pk__in=repository.ids_of(found)
    ).select_related("book", "magazine").order_by(
        *ITEM_SORTING.get(sort, ITEM_SORTING["title"])
    )

    all_items = library.search_items("")

    return render(request, "library/catalog.html", {
        "items": item_list,
        "authors": sorted({item.author for item in all_items if isinstance(item, Book)}),
        "publishers": sorted({item.publisher for item in all_items}),
        "categories": [item.value for item in LibraryItemCategory],
        "search": search,
        "author": author,
        "publisher": publisher,
        "category": category,
        "item_type": item_type,
        "available": available,
        "sort": sort,
    })


def add_item(request):
    form = LibraryItemForm(request.POST or None, request.FILES or None)
    error = None

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        uploaded_file = data["file"]
        common = {
            "title": data["title"],
            "publisher": data["publisher"],
            "publication_year": data["publication_year"],
            "library_item_type": LibraryItemType(data["library_item_type"]),
            "category": LibraryItemCategory(data["category"]),
            "file_name": uploaded_file.name if uploaded_file else None,
            "file_data": uploaded_file.read() if uploaded_file else None,
        }
        try:
            repository = LibraryRepository()
            if data["kind"] == "book":
                item = Book(**common, author=data["author"], isbn=data["isbn"])
                repository.library.add_book(item)
            else:
                item = Magazine(**common, issue_number=data["issue_number"], issn=data["issn"])
                repository.library.add_magazine(item)
            item_id = repository.save_item(item)
            return redirect("item_detail", item_id=item_id)
        except (ValueError, TypeError) as exc:
            error = str(exc)

    return render(request, "library/add_item.html", {"form": form, "error": error})


def edit_item(request, item_id: int):
    repository = LibraryRepository()
    item = _get_or_404(repository.items, item_id)
    initial = {
        "kind": "book" if isinstance(item, Book) else "magazine",
        "title": item.title,
        "publisher": item.publisher,
        "publication_year": item.publication_year,
        "category": item.category.value,
        "library_item_type": item.library_item_type.value,
    }
    if isinstance(item, Book):
        initial.update(author=item.author, isbn=item.isbn)
    else:
        initial.update(issue_number=item.issue_number, issn=item.issn)

    form = LibraryItemForm(request.POST or None, initial=initial)
    for field in ("kind", "library_item_type", "file"):
        form.fields[field].disabled = True

    error = None
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            if isinstance(item, Book):
                if ORMBook.objects.filter(isbn=data["isbn"]).exclude(pk=item_id).exists():
                    raise ValueError("Grāmata ar šādu ISBN jau eksistē.")
            if isinstance(item, Magazine):
                if ORMMagazine.objects.filter(
                    issn=data["issn"]
                ).exclude(title__iexact=data["title"]).exists():
                    raise ValueError("Šis ISSN jau pieder citam žurnālam.")

                if ORMMagazine.objects.filter(
                    issn=data["issn"],
                    issue_number=data["issue_number"],
                    publication_year=data["publication_year"]
                ).exclude(pk=item_id).exists():
                    raise ValueError("Šāds žurnāla numurs jau eksistē.")
            item.title = data["title"]
            item.publisher = data["publisher"]
            item.publication_year = data["publication_year"]
            item.category = LibraryItemCategory(data["category"])
            if isinstance(item, Book):
                item.author = data["author"]
                item.isbn = data["isbn"]
            else:
                item.issue_number = data["issue_number"]
                item.issn = data["issn"]
            repository.save_item(item)
            messages.success(request, "Izdevums atjaunināts.")
            return redirect("item_detail", item_id=item_id)
        except (ValueError, TypeError) as exc:
            error = str(exc)

    return render(request, "library/edit_item.html", {
        "form": form,
        "item_id": item_id,
        "is_book": isinstance(item, Book),
        "error": error,
    })


def item_detail(request, item_id: int):
    repository = LibraryRepository()
    library = repository.library
    item = _get_or_404(repository.items, item_id)

    copies = [
        (pk, copy) for pk, copy in repository.copies.items()
        if copy.library_item is item
    ]
    copy_choices = [
        (pk, f"#{pk} ({'rezervēts' if copy.status == LibraryItemCopyStatus.RESERVED else 'pieejams'})")
        for pk, copy in copies
        if copy.active
        and copy.status in (LibraryItemCopyStatus.AVAILABLE, LibraryItemCopyStatus.RESERVED)
    ]
    reader_choices = [
        (repository.id_of(reader), f"{reader.first_name} {reader.last_name}")
        for reader in library.search_readers("")
    ]

    form = CopyActionForm(
        request.POST or None,
        copies=copy_choices,
        readers=reader_choices,
        initial={"loan_due_date": date.today() + timedelta(days=DEFAULT_LOAN_DAYS)},
    )
    error = None

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        copy = repository.copies[data["copy"]]
        reader = repository.readers[data["reader"]]
        try:
            if request.POST.get("action") == "reserve":
                reservation = library.reserve_item(copy, reader)
                repository.save_reservations([reservation])
                messages.success(request, "Eksemplārs rezervēts.")
            else:
                loan = library.loan_item(copy, reader, date.today(), data["loan_due_date"])
                repository.save_loan_with_copy(loan)
                messages.success(request, "Izdevums izsniegts.")
            return redirect("item_detail", item_id=item_id)
        except (ValueError, TypeError) as exc:
            error = str(exc)

    return render(request, "library/item_detail.html", {
        "item_id": item_id,
        "item": item,
        "is_book": isinstance(item, Book),
        "details": item.get_details(),
        "copies": copies,
        "form": form,
        "error": error,
    })


@require_POST
def add_copy(request, item_id: int):
    repository = LibraryRepository()
    item = _get_or_404(repository.items, item_id)
    try:
        copy = LibraryItemCopy(item, LibraryItemCopyStatus.AVAILABLE)
        repository.library.add_copy(copy)
        repository.save_copy(copy)
        messages.success(request, "Eksemplārs pievienots.")
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
    return redirect("item_detail", item_id=item_id)


@require_POST
def deactivate_item(request, item_id: int):
    repository = LibraryRepository()
    item = _get_or_404(repository.items, item_id)
    try:
        repository.library.delete_item(item)
        repository.save_deactivated_item(item)
        messages.success(request, "Izdevums deaktivēts.")
        return redirect("catalog")
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
        return redirect("item_detail", item_id=item_id)


@require_POST
def activate_item(request, item_id: int):
    repository = LibraryRepository()
    item = repository.items.get(item_id) or _not_found()
    try:
        repository.library.activate_item(item)
        repository.save_item(item)
        messages.success(request, "Izdevums aktivēts. Eksemplāri jāaktivē atsevišķi.")
        return redirect("item_detail", item_id=item_id)
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
        return redirect("inactive_items")


def inactive_items(request):
    repository = LibraryRepository()
    found = repository.library.get_inactive_items()
    item_list = ORMLibraryItem.objects.filter(
        pk__in=repository.ids_of(found)
    ).select_related("book", "magazine").order_by("title")
    return render(request, "library/inactive_items.html", {"items": item_list})


@require_POST
def deactivate_copy(request, copy_id: int):
    repository = LibraryRepository()
    copy = _get_or_404(repository.copies, copy_id)
    try:
        repository.library.delete_copy(copy)
        repository.save_copy(copy)
        messages.success(request, "Eksemplārs deaktivēts.")
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
    return redirect("item_detail", item_id=repository.id_of(copy.library_item))


@require_POST
def activate_copy(request, copy_id: int):
    repository = LibraryRepository()
    copy = repository.copies.get(copy_id) or _not_found()
    try:
        repository.library.activate_copy(copy)
        repository.save_copy(copy)
        messages.success(request, "Eksemplārs aktivēts.")
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
    return redirect("item_detail", item_id=repository.id_of(copy.library_item))


# Lasītāji

def readers(request):
    repository = LibraryRepository()
    library = repository.library
    form = ReaderForm(request.POST or None)
    error = None

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            reader = Reader(
                first_name=data["first_name"],
                last_name=data["last_name"],
                email=data["email"],
                phone=data["phone"],
            )
            library.add_reader(reader)
            repository.save_reader(reader)
            messages.success(request, "Lasītājs pievienots.")
            return redirect("readers")
        except (ValueError, TypeError) as exc:
            error = str(exc)

    search = request.GET.get("search", "").strip()
    found = library.search_readers(search)
    reader_list = ORMReader.objects.filter(
        pk__in=repository.ids_of(found)
    ).order_by("last_name", "first_name")

    return render(request, "library/readers.html", {
        "readers": reader_list,
        "search": search,
        "form": form,
        "error": error,
    })


def reader_detail(request, reader_id: int):
    repository = LibraryRepository()
    library = repository.library
    reader = _get_or_404(repository.readers, reader_id)

    active_loans = [
        loan for loan in library.loans
        if loan.reader is reader and loan.return_date is None
    ]
    active_reservations = [
        reservation for reservation in library.reservations
        if reservation.reader is reader and reservation.active
    ]

    return render(request, "library/reader_detail.html", {
        "reader_id": reader_id,
        "reader": reader,
        "loans": ORMLoan.objects.filter(
            pk__in=repository.ids_of(active_loans)
        ).select_related("library_item_copy__library_item").order_by("loan_due_date"),
        "reservations": ORMReservation.objects.filter(
            pk__in=repository.ids_of(active_reservations)
        ).select_related("library_item_copy__library_item").order_by("reservation_due_date"),
        "today": date.today(),
    })


def edit_reader(request, reader_id: int):
    repository = LibraryRepository()
    reader = _get_or_404(repository.readers, reader_id)
    form = ReaderForm(request.POST or None, initial={
        "first_name": reader.first_name,
        "last_name": reader.last_name,
        "email": reader.email,
        "phone": reader.phone,
    })
    error = None
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            if ORMReader.objects.filter(
                email__iexact=data["email"]
            ).exclude(pk=reader_id).exists():
                raise ValueError("Lasītājs ar šādu e-pastu jau eksistē.")
            reader.first_name = data["first_name"]
            reader.last_name = data["last_name"]
            reader.email = data["email"]
            reader.phone = data["phone"]
            repository.save_reader(reader)
            messages.success(request, "Lasītājs atjaunināts.")
            return redirect("reader_detail", reader_id=reader_id)
        except (ValueError, TypeError) as exc:
            error = str(exc)

    return render(request, "library/edit_reader.html", {
        "form": form,
        "reader_id": reader_id,
        "error": error,
    })


@require_POST
def deactivate_reader(request, reader_id: int):
    repository = LibraryRepository()
    reader = _get_or_404(repository.readers, reader_id)
    try:
        repository.library.delete_reader(reader)
        repository.save_deactivated_reader(reader)
        messages.success(request, "Lasītājs deaktivēts.")
        return redirect("readers")
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
        return redirect("reader_detail", reader_id=reader_id)


@require_POST
def activate_reader(request, reader_id: int):
    repository = LibraryRepository()
    reader = repository.readers.get(reader_id) or _not_found()
    try:
        repository.library.activate_reader(reader)
        repository.save_reader(reader)
        messages.success(request, "Lasītājs aktivēts.")
        return redirect("reader_detail", reader_id=reader_id)
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
        return redirect("inactive_readers")


def inactive_readers(request):
    repository = LibraryRepository()
    found = repository.library.get_inactive_readers()
    reader_list = ORMReader.objects.filter(
        pk__in=repository.ids_of(found)
    ).order_by("last_name", "first_name")
    return render(request, "library/inactive_readers.html", {"readers": reader_list})


# Izsniegumi

def loans(request):
    repository = LibraryRepository()
    active_loans = [loan for loan in repository.library.loans if loan.return_date is None]
    loan_list = list(
        ORMLoan.objects.filter(
            pk__in=repository.ids_of(active_loans)
        ).select_related("reader", "library_item_copy__library_item").order_by("loan_due_date")
    )

    for orm_loan in loan_list:
        orm_loan.digital_url = None
        if repository.loans[orm_loan.pk].can_read_digital():
            token = signing.dumps(orm_loan.pk, salt="digital-loan")
            orm_loan.digital_url = request.build_absolute_uri(
                reverse("read_digital", args=[token])
            )

    return render(request, "library/loans.html", {"loans": loan_list, "today": date.today()})


@require_POST
def return_loan(request, loan_id: int):
    repository = LibraryRepository()
    loan = _get_or_404(repository.loans, loan_id)
    try:
        repository.library.return_item(loan)
        repository.save_loan_with_copy(loan)
        messages.success(request, "Izdevums atgriezts.")
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
    return redirect("loans")


@require_POST
def extend_loan(request, loan_id: int):
    repository = LibraryRepository()
    loan = _get_or_404(repository.loans, loan_id)
    try:
        new_due_date = date.fromisoformat(request.POST.get("loan_due_date", ""))
        repository.library.extend_loan(loan, new_due_date)
        repository.save_loan(loan)
        messages.success(request, "Izsnieguma termiņš pagarināts.")
    except (ValueError, TypeError):
        messages.error(request, "Norādi vēlāku atgriešanas datumu.")
    return redirect("loans")


@require_GET
def read_digital(request, token: str):
    try:
        loan_id = signing.loads(token, salt="digital-loan")
    except signing.BadSignature:
        raise Http404("Nederīga saite")

    if type(loan_id) is not int:
        raise Http404("Nederīga saite")

    repository = LibraryRepository()
    loan = repository.loans.get(loan_id)
    if loan is None or not loan.can_read_digital():
        raise Http404("Piekļuve nav derīga")

    response = FileResponse(
        BytesIO(loan.library_item_copy.library_item.file_data),
        content_type="application/pdf",
        filename="izdevums.pdf",
    )
    response["Cache-Control"] = "no-store"
    return response


# Rezervācijas

def reservations(request):
    repository = LibraryRepository()
    active = [r for r in repository.library.reservations if r.active]
    reservation_list = ORMReservation.objects.filter(
        pk__in=repository.ids_of(active)
    ).select_related("reader", "library_item_copy__library_item").order_by("reservation_due_date")

    return render(request, "library/reservations.html", {"reservations": reservation_list})


@require_POST
def loan_reservation(request, reservation_id: int):
    repository = LibraryRepository()
    reservation = _get_or_404(repository.reservations, reservation_id)
    try:
        loan = repository.library.loan_item(
            reservation.library_item_copy,
            reservation.reader,
            date.today(),
            date.today() + timedelta(days=DEFAULT_LOAN_DAYS),
        )
        repository.save_loan_with_copy(loan)
        messages.success(request, "Rezervētais izdevums izsniegts.")
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
    return redirect("reservations")


@require_POST
def cancel_reservation(request, reservation_id: int):
    repository = LibraryRepository()
    reservation = _get_or_404(repository.reservations, reservation_id)
    try:
        reservation.cancel_or_finish_reservation()
        repository.save_reservations([reservation])
        messages.success(request, "Rezervācija atcelta.")
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
    return redirect("reservations")
