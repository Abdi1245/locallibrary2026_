from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),  # Home page

    # Book URLs
    path('books/', views.BookListView.as_view(), name='book_list'),
    path('book/<int:pk>/', views.BookDetailView.as_view(), name='book_detail'),

    # Author URLs
    path('authors/', views.author_list, name='author_list'),
    path('author/<int:pk>/', views.author_detail, name='author_detail'),

    # Loaned books for user
    path('my_books/', views.LoanedBooksByUserListView.as_view(), name='my_books'),
path('author/create/', views.AuthorCreate.as_view(),
name='author_create'),
path('author/<int:pk>/update/', views.AuthorUpdate.as_view(),
name='author_update'),
path('author/<int:pk>/delete/', views.author_delete,
name='author_delete'),
path('book/<uuid:pk>/loan/', views.loan_book_librarian,
name='loan_book_librarian'),
path('available/', views.AvailBooksListView.as_view(),
name='all_available'),

path('author/<int:pk>/get_books_api/', views.author_get_books_api, name='author_get_books_api'),
path('bookcopyadd/<int:pk>/add/', views.BookCopyCreate.as_view(),
name='book_create_copy'),
]
