from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import Movie, Show, Booking


class UserSignupSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        label="Confirm Password"
    )
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password2')
        extra_kwargs = {
            'email': {'required': True}
        }
    
    def validate(self, attrs):
        """Validate password match"""
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )
        return attrs
    
    def validate_email(self, value):
        """Validate email uniqueness"""
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email already exists.")
        return value
    
    def create(self, validated_data):
        """Create new user"""
        validated_data.pop('password2')
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password']
        )
        return user


class MovieSerializer(serializers.ModelSerializer):
    """Serializer for Movie model"""
    shows_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Movie
        fields = ('id', 'title', 'duration_minutes', 'shows_count', 'created_at')
    
    def get_shows_count(self, obj):
        """Get count of shows for this movie"""
        return obj.shows.count()


class ShowListSerializer(serializers.ModelSerializer):
    """Serializer for listing shows"""
    movie_title = serializers.CharField(source='movie.title', read_only=True)
    available_seats = serializers.SerializerMethodField()
    booked_seats = serializers.SerializerMethodField()
    
    class Meta:
        model = Show
        fields = (
            'id', 'movie_title', 'screen_name', 'date_time',
            'total_seats', 'available_seats', 'booked_seats'
        )
    
    def get_available_seats(self, obj):
        """Get available seats count"""
        return obj.get_available_seats_count()
    
    def get_booked_seats(self, obj):
        """Get booked seats count"""
        return obj.get_booked_seats_count()


class BookingCreateSerializer(serializers.Serializer):
    """Serializer for creating a booking"""
    seat_number = serializers.IntegerField(min_value=1)
    
    def validate_seat_number(self, value):
        """Validate seat number"""
        show = self.context.get('show')
        if not show:
            raise serializers.ValidationError("Show not found in context")
        
        if value > show.total_seats:
            raise serializers.ValidationError(
                f"Seat number must be between 1 and {show.total_seats}"
            )
        
        return value


class BookingSerializer(serializers.ModelSerializer):
    """Serializer for Booking model"""
    movie_title = serializers.CharField(source='show.movie.title', read_only=True)
    screen_name = serializers.CharField(source='show.screen_name', read_only=True)
    show_time = serializers.DateTimeField(source='show.date_time', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Booking
        fields = (
            'id', 'username', 'movie_title', 'screen_name',
            'show_time', 'seat_number', 'status', 'created_at'
        )
        read_only_fields = ('id', 'status', 'created_at')


class BookingDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for Booking model"""
    movie = MovieSerializer(source='show.movie', read_only=True)
    show = ShowListSerializer(read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Booking
        fields = (
            'id', 'username', 'movie', 'show',
            'seat_number', 'status', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'status', 'created_at', 'updated_at')
