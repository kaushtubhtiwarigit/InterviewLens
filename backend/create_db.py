"""
Database creation and initialization script.
Run this script to create all tables and seed initial data.
"""
import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import engine, SessionLocal, Base
from app.core.seed_data import initialize_database
import app.models  # Import all models to register them with Base


def create_tables():
    """
    Create all database tables based on models.
    """
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


def main():
    """
    Main function to initialize the database.
    """
    print("=" * 50)
    print("InterviewLens Database Initialization")
    print("=" * 50)
    
    # Create tables
    create_tables()
    
    # Seed data
    db = SessionLocal()
    try:
        initialize_database(db)
    except Exception as e:
        print(f"Error during initialization: {e}")
        db.rollback()
    finally:
        db.close()
    
    print("=" * 50)
    print("Database initialization completed!")
    print("=" * 50)


if __name__ == "__main__":
    main()
