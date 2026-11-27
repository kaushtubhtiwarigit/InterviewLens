"""
Tests for interview questions API endpoints.
"""
import pytest
from fastapi import status
from app.models.question import InterviewQuestion, QuestionCategory, QuestionDifficulty


def create_test_user(client):
    """
    Helper function to create a test user and return auth token.
    """
    response = client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    return response.json()["access_token"]


def create_test_questions(db_session):
    """
    Helper function to create test questions in the database.
    """
    questions = [
        InterviewQuestion(
            question_text="What is Python?",
            category=QuestionCategory.TECHNICAL,
            difficulty=QuestionDifficulty.EASY,
            description="Basic Python knowledge",
            expected_duration=60
        ),
        InterviewQuestion(
            question_text="Explain REST APIs",
            category=QuestionCategory.TECHNICAL,
            difficulty=QuestionDifficulty.MEDIUM,
            description="REST architecture concepts",
            expected_duration=120
        ),
        InterviewQuestion(
            question_text="Tell me about yourself",
            category=QuestionCategory.BEHAVIORAL,
            difficulty=QuestionDifficulty.EASY,
            description="Introduction question",
            expected_duration=90
        ),
    ]
    
    for question in questions:
        db_session.add(question)
    
    db_session.commit()
    return questions


def test_get_questions_authenticated(client, db_session):
    """
    Test getting questions with valid authentication.
    """
    token = create_test_user(client)
    create_test_questions(db_session)
    
    response = client.get(
        "/api/questions/",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 3


def test_get_questions_unauthenticated(client, db_session):
    """
    Test that getting questions without auth fails.
    """
    create_test_questions(db_session)
    
    response = client.get("/api/questions/")
    
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_questions_with_category_filter(client, db_session):
    """
    Test filtering questions by category.
    """
    token = create_test_user(client)
    create_test_questions(db_session)
    
    response = client.get(
        "/api/questions/?category=technical",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 2
    assert all(q["category"] == "technical" for q in data)


def test_get_questions_with_difficulty_filter(client, db_session):
    """
    Test filtering questions by difficulty.
    """
    token = create_test_user(client)
    create_test_questions(db_session)
    
    response = client.get(
        "/api/questions/?difficulty=easy",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 2
    assert all(q["difficulty"] == "easy" for q in data)


def test_get_questions_with_multiple_filters(client, db_session):
    """
    Test filtering questions by both category and difficulty.
    """
    token = create_test_user(client)
    create_test_questions(db_session)
    
    response = client.get(
        "/api/questions/?category=technical&difficulty=easy",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["question_text"] == "What is Python?"


def test_get_questions_pagination(client, db_session):
    """
    Test pagination with limit and offset.
    """
    token = create_test_user(client)
    create_test_questions(db_session)
    
    # Get first 2 questions
    response = client.get(
        "/api/questions/?limit=2&offset=0",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 2
    
    # Get remaining questions
    response = client.get(
        "/api/questions/?limit=2&offset=2",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1


def test_get_categories(client, db_session):
    """
    Test getting all available categories.
    """
    token = create_test_user(client)
    
    response = client.get(
        "/api/questions/categories",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert "technical" in data
    assert "behavioral" in data
    assert "situational" in data
    assert "general" in data


def test_get_difficulties(client, db_session):
    """
    Test getting all available difficulty levels.
    """
    token = create_test_user(client)
    
    response = client.get(
        "/api/questions/difficulties",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert "easy" in data
    assert "medium" in data
    assert "hard" in data


def test_get_question_stats(client, db_session):
    """
    Test getting question statistics.
    """
    token = create_test_user(client)
    create_test_questions(db_session)
    
    response = client.get(
        "/api/questions/stats",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] == 3
    assert data["by_category"]["technical"] == 2
    assert data["by_category"]["behavioral"] == 1
    assert data["by_difficulty"]["easy"] == 2
    assert data["by_difficulty"]["medium"] == 1


def test_get_question_by_id(client, db_session):
    """
    Test getting a specific question by ID.
    """
    token = create_test_user(client)
    questions = create_test_questions(db_session)
    question_id = questions[0].id
    
    response = client.get(
        f"/api/questions/{question_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == question_id
    assert data["question_text"] == "What is Python?"


def test_get_question_by_id_not_found(client, db_session):
    """
    Test getting a non-existent question returns 404.
    """
    token = create_test_user(client)
    
    response = client.get(
        "/api/questions/999",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_random_question(client, db_session):
    """
    Test getting a random question.
    """
    token = create_test_user(client)
    create_test_questions(db_session)
    
    response = client.get(
        "/api/questions/random/one",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "id" in data
    assert "question_text" in data


def test_get_random_question_with_filter(client, db_session):
    """
    Test getting a random question with category filter.
    """
    token = create_test_user(client)
    create_test_questions(db_session)
    
    response = client.get(
        "/api/questions/random/one?category=behavioral",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["category"] == "behavioral"


def test_get_random_question_no_match(client, db_session):
    """
    Test getting a random question when no questions match the filter.
    """
    token = create_test_user(client)
    create_test_questions(db_session)
    
    response = client.get(
        "/api/questions/random/one?category=technical&difficulty=hard",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_create_question(client, db_session):
    """
    Test creating a new question.
    """
    token = create_test_user(client)
    
    response = client.post(
        "/api/questions/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question_text": "What is a database transaction?",
            "category": "technical",
            "difficulty": "medium",
            "description": "Database fundamentals",
            "expected_duration": 120
        }
    )
    
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["question_text"] == "What is a database transaction?"
    assert data["category"] == "technical"
    assert data["difficulty"] == "medium"


def test_create_question_validation_error(client, db_session):
    """
    Test that creating a question with invalid data fails validation.
    """
    token = create_test_user(client)
    
    response = client.post(
        "/api/questions/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question_text": "Short",  # Too short (min 10 characters)
            "category": "technical",
            "difficulty": "medium"
        }
    )
    
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
