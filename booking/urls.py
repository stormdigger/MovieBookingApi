from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

app_name = 'booking'

urlpatterns = [
    # Authentication
    path('signup/', views.signup, name='signup'),
    path('login/', views.login, name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Movies & Shows
    path('movies/', views.MovieListView.as_view(), name='movie-list'),
    path('movies/<int:movie_id>/shows/', views.ShowListView.as_view(), name='show-list'),
    
    # Bookings
    path('shows/<int:show_id>/book/', views.book_seat, name='book-seat'),
    path('bookings/<int:booking_id>/cancel/', views.cancel_booking, name='cancel-booking'),
    path('my-bookings/', views.MyBookingsView.as_view(), name='my-bookings'),
]
