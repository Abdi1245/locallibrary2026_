from django import forms
from .models import BookInstance


class LoanBookForm(forms.ModelForm):
    """Form for a librarian to loan books."""

    # Display-only field (not editable)
    book_title = forms.CharField(disabled=True, required=False)

    class Meta:
        model = BookInstance
        fields = ('book_title', 'borrower')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Set initial value for book_title if instance exists
        if self.instance and self.instance.book:
            self.fields['book_title'].initial = self.instance.book.title