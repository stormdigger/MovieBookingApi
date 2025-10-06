from django.apps import AppConfig


class BookingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'booking'
    verbose_name = 'Movie Booking System'
    
    def ready(self):
        """
        Import signal handlers when the app is ready
        """
        # Import signals here if you add any in the future
        pass
