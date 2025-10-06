from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError


class Movie(models.Model):
    """Model representing a movie"""
    title = models.CharField(max_length=200)
    duration_minutes = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Duration of the movie in minutes"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} ({self.duration_minutes} min)"


class Show(models.Model):
    """Model representing a movie show/screening"""
    movie = models.ForeignKey(
        Movie,
        on_delete=models.CASCADE,
        related_name='shows'
    )
    screen_name = models.CharField(max_length=100)
    date_time = models.DateTimeField()
    total_seats = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Total number of seats available"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['date_time']
        indexes = [
            models.Index(fields=['movie', 'date_time']),
        ]
    
    def __str__(self):
        return f"{self.movie.title} - {self.screen_name} at {self.date_time}"
    
    def get_booked_seats_count(self):
        """Return count of currently booked seats"""
        return self.bookings.filter(status='booked').count()
    
    def get_available_seats_count(self):
        """Return count of available seats"""
        return self.total_seats - self.get_booked_seats_count()
    
    def is_seat_available(self, seat_number):
        """Check if a specific seat is available"""
        return not self.bookings.filter(
            seat_number=seat_number,
            status='booked'
        ).exists()


class Booking(models.Model):
    """Model representing a seat booking"""
    
    STATUS_CHOICES = [
        ('booked', 'Booked'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bookings'
    )
    show = models.ForeignKey(
        Show,
        on_delete=models.CASCADE,
        related_name='bookings'
    )
    seat_number = models.IntegerField(
        validators=[MinValueValidator(1)]
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='booked'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['show', 'seat_number', 'status']),
            models.Index(fields=['user', 'status']),
        ]
        # Ensure a seat can only be booked once per show (at database level)
        constraints = [
            models.UniqueConstraint(
                fields=['show', 'seat_number'],
                condition=models.Q(status='booked'),
                name='unique_booked_seat_per_show'
            )
        ]
    
    def __str__(self):
        return f"Booking #{self.id} - {self.user.username} - Seat {self.seat_number} ({self.status})"
    
    def clean(self):
        """Validate booking data"""
        super().clean()
        
        # Validate seat number is within show capacity
        if self.seat_number > self.show.total_seats:
            raise ValidationError(
                f"Seat number {self.seat_number} exceeds show capacity of {self.show.total_seats}"
            )
        
        # Check for double booking (only for new bookings)
        if not self.pk and self.status == 'booked':
            if not self.show.is_seat_available(self.seat_number):
                raise ValidationError(
                    f"Seat {self.seat_number} is already booked for this show"
                )
    
    def save(self, *args, **kwargs):
        """Override save to include validation"""
        self.full_clean()
        super().save(*args, **kwargs)
