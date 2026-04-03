import requests
import datetime
import os
from io import BytesIO
from PIL import Image

from django.conf import settings
from django.core.files.base import ContentFile
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.shortcuts import render, get_object_or_404, redirect
from django.views import generic
from django.views.generic.edit import CreateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .forms import LoanBookForm
from .models import Book, Author, BookInstance, Genre



def index(request):
    num_books = Book.objects.count()
    num_instances = BookInstance.objects.count()
    num_instances_available = BookInstance.objects.filter(status='a').count()
    num_authors = Author.objects.count()

    num_visits = request.session.get('num_visits', 0)
    request.session['num_visits'] = num_visits + 1

    context = {
        'num_books': num_books,
        'num_instances': num_instances,
        'num_instances_available': num_instances_available,
        'num_authors': num_authors,
        'num_visits': num_visits,
    }

    return render(request, 'catalog/index.html', context)



class BookListView(LoginRequiredMixin, generic.ListView):
    model = Book
    template_name = 'catalog/book_list.html'
    paginate_by = 10


class BookDetailView(LoginRequiredMixin, generic.DetailView):
    model = Book
    template_name = 'catalog/book_detail.html'


class LoanedBooksByUserListView(LoginRequiredMixin, generic.ListView):
    model = BookInstance
    template_name = 'catalog/my_books.html'
    paginate_by = 10

    def get_queryset(self):
        return BookInstance.objects.filter(
            borrower=self.request.user,
            status='o'
        ).order_by('due_back')


@login_required
def author_list(request):
    authors = Author.objects.all()
    return render(request, 'catalog/author_list.html', {'authors': authors})


@login_required
def author_detail(request, pk):
    author = get_object_or_404(Author, pk=pk)
    return render(request, 'catalog/author_detail.html', {'author': author})


class AuthorCreate(CreateView):
    model = Author
    fields = ['first_name', 'last_name', 'date_of_birth', 'date_of_death', 'author_image']

    def form_valid(self, form):
        post = form.save(commit=False)
        # Add stock image if no author image provided
        if not post.author_image:
            file_name = f"{post.last_name}{post.first_name}.jpg"
            stock_path = os.path.join(settings.MEDIA_ROOT, 'images', 'StockAuthor.jpg')
            with open(stock_path, 'rb') as f:
                stock_content = f.read()
            post.author_image.save(file_name, ContentFile(stock_content), save=False)
        post.save()
        return HttpResponseRedirect(reverse('author_list'))


class AuthorUpdate(UpdateView):
    model = Author
    fields = ['first_name', 'last_name', 'date_of_birth', 'date_of_death', 'author_image']

    def form_valid(self, form):
        post = form.save(commit=False)
        # Add stock image if no author image provided
        if not post.author_image:
            file_name = f"{post.last_name}{post.first_name}.jpg"
            stock_path = os.path.join(settings.MEDIA_ROOT, 'images', 'StockAuthor.jpg')
            with open(stock_path, 'rb') as f:
                stock_content = f.read()
            post.author_image.save(file_name, ContentFile(stock_content), save=False)
        post.save()
        return HttpResponseRedirect(reverse('author_list'))


@login_required
def author_delete(request, pk):
    author = get_object_or_404(Author, pk=pk)
    try:
        author.delete()
        messages.success(request, f"{author.first_name} {author.last_name} deleted.")
    except Exception:
        messages.error(request, "Cannot delete author with existing books.")
    return redirect('author_list')


class AvailBooksListView(generic.ListView):
    model = BookInstance
    template_name = 'catalog/bookinstance_list_available.html'
    paginate_by = 10

    def get_queryset(self):
        return BookInstance.objects.filter(status='a').order_by('book__title')



def loan_book_librarian(request, pk):
    book_instance = get_object_or_404(BookInstance, pk=pk)
    if request.method == 'POST':
        form = LoanBookForm(request.POST, instance=book_instance)
        if form.is_valid():
            book_instance = form.save(commit=False)
            book_instance.due_back = datetime.date.today() + datetime.timedelta(weeks=4)
            book_instance.status = 'o'
            book_instance.save()
            return redirect('all_available')
    else:
        form = LoanBookForm(
            instance=book_instance,
            initial={'book_title': book_instance.book.title}
        )
    return render(request, 'catalog/loan_book_librarian.html', {'form': form})



def validateImage(image):
    img = Image.open(BytesIO(image)).convert('RGB')
    pixels = list(img.getdata())
    if all(p == (0, 0, 0) for p in pixels) or all(p == (255, 255, 255) for p in pixels):
        return False
    return True



def bookImageFromAPI(book, form):
    my_api_key = settings.GOOGLEBOOKS_API_KEY
    URL = f"https://www.googleapis.com/books/v1/volumes?q={form.cleaned_data['isbn']}&key={my_api_key}"
    bookInfo_json = requests.get(URL).json()

    file_name = f"{form.cleaned_data['isbn']}.jpg"
    imageFound = False

    if bookInfo_json.get('totalItems', 0) != 0:
        imageURL = bookInfo_json['items'][0]['volumeInfo'].get('imageLinks', {}).get('smallThumbnail')
        if imageURL:
            response = requests.get(imageURL)
            if response.status_code == 200 and validateImage(response.content):
                book.book_image.save(file_name, ContentFile(response.content), save=True)
                imageFound = True

    if not imageFound:
        stock_path = os.path.join(settings.MEDIA_ROOT, 'images', 'StockBook.jpg')
        with open(stock_path, 'rb') as f:
            book.book_image.save(file_name, ContentFile(f.read()), save=True)

    return book


class BookCopyCreate(CreateView):
    model = BookInstance
    fields = ['imprint']  # all the imprint type to be set for the book copy

    def get_initial(self):
        initial = super().get_initial()
        # Get the book object based on the pk in the URL
        book = get_object_or_404(Book, pk=self.kwargs.get('pk'))
        initial['book'] = book
        return initial

    def form_valid(self, form):
        # Assign book to the instance
        book = get_object_or_404(Book, pk=self.kwargs.get('pk'))
        form.instance.book = book
        form.instance.status = 'a'  # set the book copy to available

        copy = form.save(commit=False)

        # If the book has no image, fetch from API
        if not book.book_image:
            book = bookImageFromAPI(book, form)

        copy.save()
        return redirect('book_detail', pk=book.pk)