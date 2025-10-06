from rest_framework.exceptions import APIException


class BookingException(APIException):
    """Custom exception for booking-related errors"""
    status_code = 400
    default_detail = 'Booking operation failed'
    default_code = 'booking_error'


class SeatAlreadyBookedException(BookingException):
    """Exception raised when a seat is already booked"""
    default_detail = 'This seat is already booked'
    default_code = 'seat_already_booked'


class ShowFullyBookedException(BookingException):
    """Exception raised when show is at full capacity"""
    default_detail = 'This show is fully booked'
    default_code = 'show_fully_booked'
