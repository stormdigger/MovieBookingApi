from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from .models import Movie, Show, Booking
from .serializers import (
    UserSignupSerializer,
    MovieSerializer,
    ShowListSerializer,
    BookingSerializer,
    BookingCreateSerializer,
    BookingDetailSerializer
)
from .exceptions import BookingException


@extend_schema(
    request=UserSignupSerializer,
    responses={201: UserSignupSerializer},
    description="Register a new user account",
    tags=['Authentication']
)
@api_view(['POST'])
@permission_classes([AllowAny])
def signup(request):
    """
    Register a new user
    """
    serializer = UserSignupSerializer(data=request.data)
    
    if serializer.is_valid():
        try:
            user = serializer.save()
            return Response(
                {
                    "message": "User created successfully",
                    "username": user.username,
                    "email": user.email
                },
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            return Response(
                {"error": f"Error creating user: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    request={
        'application/json': {
            'type': 'object',
            'properties': {
                'username': {'type': 'string'},
                'password': {'type': 'string'}
            },
            'required': ['username', 'password']
        }
    },
    responses={
        200: {
            'type': 'object',
            'properties': {
                'refresh': {'type': 'string'},
                'access': {'type': 'string'},
                'username': {'type': 'string'}
            }
        }
    },
    description="Login and receive JWT tokens",
    tags=['Authentication']
)
@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """
    Login user and return JWT tokens
    """
    username = request.data.get('username')
    password = request.data.get('password')
    
    if not username or not password:
        return Response(
            {"error": "Please provide both username and password"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    user = authenticate(username=username, password=password)
    
    if user is not None:
        refresh = RefreshToken.for_user(user)
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'username': user.username
        }, status=status.HTTP_200_OK)
    
    return Response(
        {"error": "Invalid credentials"},
        status=status.HTTP_401_UNAUTHORIZED
    )


@extend_schema(
    responses={200: MovieSerializer(many=True)},
    description="Get list of all movies",
    tags=['Movies']
)
class MovieListView(generics.ListAPIView):
    """
    List all movies
    """
    queryset = Movie.objects.all()
    serializer_class = MovieSerializer
    permission_classes = [IsAuthenticated]


@extend_schema(
    parameters=[
        OpenApiParameter(
            name='movie_id',
            type=OpenApiTypes.INT,
            location=OpenApiParameter.PATH,
            description='ID of the movie'
        )
    ],
    responses={200: ShowListSerializer(many=True)},
    description="Get all shows for a specific movie",
    tags=['Shows']
)
class ShowListView(generics.ListAPIView):
    """
    List all shows for a specific movie
    """
    serializer_class = ShowListSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        movie_id = self.kwargs['movie_id']
        return Show.objects.filter(movie_id=movie_id).select_related('movie')


@extend_schema(
    parameters=[
        OpenApiParameter(
            name='show_id',
            type=OpenApiTypes.INT,
            location=OpenApiParameter.PATH,
            description='ID of the show'
        )
    ],
    request=BookingCreateSerializer,
    responses={
        201: BookingSerializer,
        400: {'description': 'Bad request - seat already booked or invalid'},
    },
    description="Book a seat for a show. Prevents double booking and overbooking.",
    tags=['Bookings']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def book_seat(request, show_id):
    """
    Book a seat for a show with race condition prevention
    """
    show = get_object_or_404(Show, id=show_id)
    serializer = BookingCreateSerializer(
        data=request.data,
        context={'show': show}
    )
    
    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    
    seat_number = serializer.validated_data['seat_number']
    
    try:
        # Use atomic transaction with row-level locking to prevent race conditions
        with transaction.atomic():
            # Lock the show row to prevent concurrent bookings
            locked_show = Show.objects.select_for_update().get(id=show_id)
            
            # Check if seat is already booked
            existing_booking = Booking.objects.filter(
                show=locked_show,
                seat_number=seat_number,
                status='booked'
            ).exists()
            
            if existing_booking:
                return Response(
                    {"error": f"Seat {seat_number} is already booked"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if show has available capacity
            booked_count = locked_show.bookings.filter(status='booked').count()
            
            if booked_count >= locked_show.total_seats:
                return Response(
                    {"error": "Show is fully booked"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create the booking
            booking = Booking.objects.create(
                user=request.user,
                show=locked_show,
                seat_number=seat_number,
                status='booked'
            )
            
            response_serializer = BookingSerializer(booking)
            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )
    
    except Show.DoesNotExist:
        return Response(
            {"error": "Show not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {"error": f"Booking failed: {str(e)}"},
            status=status.HTTP_400_BAD_REQUEST
        )


@extend_schema(
    parameters=[
        OpenApiParameter(
            name='booking_id',
            type=OpenApiTypes.INT,
            location=OpenApiParameter.PATH,
            description='ID of the booking to cancel'
        )
    ],
    responses={
        200: BookingSerializer,
        403: {'description': 'Forbidden - cannot cancel another user\'s booking'},
        404: {'description': 'Booking not found'},
    },
    description="Cancel a booking. Users can only cancel their own bookings.",
    tags=['Bookings']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_booking(request, booking_id):
    """
    Cancel a booking (user can only cancel their own booking)
    """
    try:
        with transaction.atomic():
            # Lock the booking row
            booking = Booking.objects.select_for_update().get(id=booking_id)
            
            # Security: Check if booking belongs to the requesting user
            if booking.user != request.user:
                return Response(
                    {"error": "You can only cancel your own bookings"},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # Check if booking is already cancelled
            if booking.status == 'cancelled':
                return Response(
                    {"error": "Booking is already cancelled"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Cancel the booking
            booking.status = 'cancelled'
            booking.save()
            
            serializer = BookingSerializer(booking)
            return Response(
                {
                    "message": "Booking cancelled successfully",
                    "booking": serializer.data
                },
                status=status.HTTP_200_OK
            )
    
    except Booking.DoesNotExist:
        return Response(
            {"error": "Booking not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {"error": f"Cancellation failed: {str(e)}"},
            status=status.HTTP_400_BAD_REQUEST
        )


@extend_schema(
    responses={200: BookingDetailSerializer(many=True)},
    description="Get all bookings for the authenticated user",
    tags=['Bookings']
)
class MyBookingsView(generics.ListAPIView):
    """
    List all bookings for the authenticated user
    """
    serializer_class = BookingDetailSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related(
            'show__movie'
        ).order_by('-created_at')
