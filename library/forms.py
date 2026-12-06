from django import forms

from models.enums import LibraryItemCategory, LibraryItemType


class LibraryItemForm(forms.Form):
    kind = forms.ChoiceField(
        label="Izdevums",
        choices=[("book", "Grāmata"), ("magazine", "Žurnāls")]
    )
    title = forms.CharField(label="Nosaukums", max_length=255)
    publisher = forms.CharField(label="Izdevējs", max_length=255)
    publication_year = forms.IntegerField(label="Izdošanas gads")
    category = forms.ChoiceField(
        label="Nozare",
        choices=[(item.value, item.name.title()) for item in LibraryItemCategory]
    )
    library_item_type = forms.ChoiceField(
        label="Veids",
        choices=[
            (LibraryItemType.PHYSICAL.value, "Fizisks"),
            (LibraryItemType.DIGITAL.value, "Elektronisks"),
        ]
    )
    author = forms.CharField(label="Autors", max_length=255, required=False)
    isbn = forms.CharField(label="ISBN", max_length=13, required=False)
    issue_number = forms.IntegerField(label="Žurnāla numurs", required=False)
    issn = forms.CharField(label="ISSN", max_length=9, required=False)
    file = forms.FileField(label="Elektroniskā izdevuma fails", required=False)

    def clean_file(self):
        file = self.cleaned_data.get("file")

        if file:
            if not file.name.lower().endswith(".pdf"):
                raise forms.ValidationError(
                    "Elektroniskajiem izdevumiem atļauti tikai PDF faili."
                )

            if file.read(5) != b"%PDF-":
                raise forms.ValidationError(
                    "Augšupielādētais fails nav derīgs PDF fails."
                )

            file.seek(0)

        return file


class ReaderForm(forms.Form):
    first_name = forms.CharField(label="Vārds", max_length=100)
    last_name = forms.CharField(label="Uzvārds", max_length=100)
    email = forms.CharField(label="E-pasts", max_length=254)
    phone = forms.CharField(label="Tālrunis", max_length=20, help_text="Jāsākas ar +")


class CopyActionForm(forms.Form):
    """Issue or reserve a copy. Due date is used only when issuing."""
    copy = forms.TypedChoiceField(label="Eksemplārs", coerce=int)
    reader = forms.TypedChoiceField(label="Lasītājs", coerce=int)
    loan_due_date = forms.DateField(
        label="Atgriešanas termiņš (izsniedzot)",
        widget=forms.DateInput(attrs={"type": "date"})
    )

    def __init__(self, *args, copies, readers, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["copy"].choices = copies
        self.fields["reader"].choices = readers
