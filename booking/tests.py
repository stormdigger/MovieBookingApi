from django.test import TestCase
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from datetime import timedelta
from .models import Movie, Show, Booking
import threading


class BookingTestCase(TestCase):
    """Test cases for booking functionality"""
    
    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create test movie
        self.movie = Movie.objects.create(
            title='Test Movie',
            duration_minutes=120
        )
        
        # Create test show
        self.show = Show.objects.create(
            movie=self.movie,
            screen_name='Screen 1',
            date_time=timezone.now() + timedelta(days=1),
            total_seats=50
        )
    
    def get_auth_token(self):
        """Get JWT token for authentication"""
        response = self.client.post('/api/login/', {
            'username': 'testuser',
            'password': 'testpass123'
        })
        return response.data['access']
    
    def test_signup(self):
        """Test user registration"""
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'newpass123',
            'password2': 'newpass123'
        }
        response = self.client.post('/api/signup/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username='newuser').exists())
    
    def test_login(self):
        """Test user login"""
        response = self.client.post('/api/login/', {
            'username': 'testuser',
            'password': 'testpass123'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
    
    def test_list_movies(self):
        """Test listing movies"""
        token = self.get_auth_token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        response = self.client.get('/api/movies/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
    
    def test_list_shows(self):
        """Test listing shows for a movie"""
        token = self.get_auth_token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        response = self.client.get(f'/api/movies/{self.movie.id}/shows/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
    
    def test_book_seat(self):
        """Test successful seat booking"""
        token = self.get_auth_token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        response = self.client.post(
            f'/api/shows/{self.show.id}/book/',
            {'seat_number': 1}
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Booking.objects.filter(
            user=self.user,
            show=self.show,
            seat_number=1,
            status='booked'
        ).exists())
    
    def test_prevent_double_booking(self):
        """Test prevention of double booking same seat"""
        token = self.get_auth_token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        # First booking should succeed
        response1 = self.client.post(
            f'/api/shows/{self.show.id}/book/',
            {'seat_number': 1}
        )
        self.assertEqual(response1.status_code, status.HTTP_201_CREATED)
        
        # Second booking of same seat should fail
        response2 = self.client.post(
            f'/api/shows/{self.show.id}/book/',
            {'seat_number': 1}
        )
        self.assertEqual(response2.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_prevent_overbooking(self):
        """Test prevention of overbooking"""
        # Create a show with only 2 seats
        small_show = Show.objects.create(
            movie=self.movie,
            screen_name='Small Screen',
            date_time=timezone.now() + timedelta(days=1),
            total_seats=2
        )
        
        token = self.get_auth_token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        # Book 2 seats
        self.client.post(f'/api/shows/{small_show.id}/book/', {'seat_number': 1})
        self.client.post(f'/api/shows/{small_show.id}/book/', {'seat_number': 2})
        
        # Try to book 3rd seat should fail
        response = self.client.post(
            f'/api/shows/{small_show.id}/book/',
            {'seat_number': 3}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_invalid_seat_number(self):
        """Test booking with invalid seat number"""
        token = self.get_auth_token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        # Try to book seat beyond capacity
        response = self.client.post(
            f'/api/shows/{self.show.id}/book/',
            {'seat_number': 100}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_cancel_booking(self):
        """Test booking cancellation"""
        token = self.get_auth_token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        # Create a booking
        booking = Booking.objects.create(
            user=self.user,
            show=self.show,
            seat_number=1,
            status='booked'
        )
        
        # Cancel the booking
        response = self.client.post(f'/api/bookings/{booking.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify booking status
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'cancelled')
    
    def test_cannot_cancel_other_user_booking(self):
        """Test user cannot cancel another user's booking"""
        # Create another user
        other_user = User.objects.create_user(
            username='otheruser',
            password='otherpass123'
        )
        
        # Create booking for other user
        booking = Booking.objects.create(
            user=other_user,
            show=self.show,
            seat_number=1,
            status='booked'
        )
        
        # Try to cancel with first user's token
        token = self.get_auth_token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        response = self.client.post(f'/api/bookings/{booking.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_list_my_bookings(self):
        """Test listing user's bookings"""
        token = self.get_auth_token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        # Create some bookings
        Booking.objects.create(
            user=self.user,
            show=self.show,
            seat_number=1,
            status='booked'
        )
        Booking.objects.create(
            user=self.user,
            show=self.show,
            seat_number=2,
            status='booked'
        )
        
        response = self.client.get('/api/my-bookings/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
