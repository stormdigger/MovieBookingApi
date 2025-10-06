"""
Script to load sample data into the database
Run with: python manage.py shell < load_sample_data.py
"""

import django
import os

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'movie_booking.settings')
django.setup()

from django.contrib.auth.models import User
from booking.models import Movie, Show
from django.utils import timezone
from datetime import timedelta

def load_data():
    print("Loading sample data...")
    
    # Check if data already exists
    if Movie.objects.exists():
        print("Sample data already exists. Skipping...")
        return
    
    try:
        # Create sample movies
        movie1 = Movie.objects.create(
            title="Inception",
            duration_minutes=148
        )
        print(f"✓ Created movie: {movie1.title}")
        
        movie2 = Movie.objects.create(
            title="The Dark Knight",
            duration_minutes=152
        )
        print(f"✓ Created movie: {movie2.title}")
        
        movie3 = Movie.objects.create(
            title="Interstellar",
            duration_minutes=169
        )
        print(f"✓ Created movie: {movie3.title}")
        
        movie4 = Movie.objects.create(
            title="The Matrix",
            duration_minutes=136
        )
        print(f"✓ Created movie: {movie4.title}")
        
        # Create sample shows for Inception
        Show.objects.create(
            movie=movie1,
            screen_name="Screen 1",
            date_time=timezone.now() + timedelta(days=1, hours=10),
            total_seats=100
        )
        print(f"✓ Created show: {movie1.title} - Screen 1")
        
        Show.objects.create(
            movie=movie1,
            screen_name="Screen 2",
            date_time=timezone.now() + timedelta(days=1, hours=14),
            total_seats=80
        )
        print(f"✓ Created show: {movie1.title} - Screen 2")
        
        Show.objects.create(
            movie=movie1,
            screen_name="Screen 1",
            date_time=timezone.now() + timedelta(days=1, hours=18),
            total_seats=100
        )
        print(f"✓ Created show: {movie1.title} - Screen 1 (Evening)")
        
        # Create sample shows for The Dark Knight
        Show.objects.create(
            movie=movie2,
            screen_name="Screen 1",
            date_time=timezone.now() + timedelta(days=2, hours=12),
            total_seats=100
        )
        print(f"✓ Created show: {movie2.title} - Screen 1")
        
        Show.objects.create(
            movie=movie2,
            screen_name="Screen 3",
            date_time=timezone.now() + timedelta(days=2, hours=16),
            total_seats=120
        )
        print(f"✓ Created show: {movie2.title} - Screen 3")
        
        # Create sample shows for Interstellar
        Show.objects.create(
            movie=movie3,
            screen_name="Screen 2",
            date_time=timezone.now() + timedelta(days=3, hours=11),
            total_seats=80
        )
        print(f"✓ Created show: {movie3.title} - Screen 2")
        
        Show.objects.create(
            movie=movie3,
            screen_name="Screen 3",
            date_time=timezone.now() + timedelta(days=3, hours=16),
            total_seats=120
        )
        print(f"✓ Created show: {movie3.title} - Screen 3")
        
        # Create sample shows for The Matrix
        Show.objects.create(
            movie=movie4,
            screen_name="Screen 1",
            date_time=timezone.now() + timedelta(days=4, hours=13),
            total_seats=100
        )
        print(f"✓ Created show: {movie4.title} - Screen 1")
        
        Show.objects.create(
            movie=movie4,
            screen_name="Screen 2",
            date_time=timezone.now() + timedelta(days=4, hours=19),
            total_seats=80
        )
        print(f"✓ Created show: {movie4.title} - Screen 2")
        
        # Create a test user
        if not User.objects.filter(username='testuser').exists():
            User.objects.create_user(
                username='testuser',
                email='test@example.com',
                password='testpass123'
            )
            print("✓ Created test user: testuser (password: testpass123)")
        
        print("\n✅ Sample data loaded successfully!")
        print(f"Total Movies: {Movie.objects.count()}")
        print(f"Total Shows: {Show.objects.count()}")
        print("\n📝 Test Credentials:")
        print("   Username: testuser")
        print("   Password: testpass123")
        
    except Exception as e:
        print(f"❌ Error loading sample data: {str(e)}")

if __name__ == "__main__":
    load_data()
