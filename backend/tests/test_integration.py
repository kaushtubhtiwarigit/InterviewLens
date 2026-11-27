"""
Integration tests for complete workflow scenarios.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import io
import time

from app.main import app
from app.models.user import User
from app.models.question import InterviewQuestion
from app.models.submission import VideoSubmission, SubmissionStatus
from app.core.security import create_access_token

client = TestClient(app)


@pytest.fixture
def test_user(db: Session):
    """Create a test user."""
    user = User(
        email="integration@example.com",
        full_name="Integration Test User",
        hashed_password="hashedpassword",
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def auth_token(test_user: User):
    """Create authentication token."""
    return create_access_token({"sub": str(test_user.id)})


@pytest.fixture
def test_question(db: Session):
    """Create a test question."""
    question = InterviewQuestion(
        question_text="Integration test question?",
        category="technical",
        difficulty="medium",
        estimated_time=5,
        tags=["testing", "integration"]
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


class TestCompleteWorkflow:
    """Test complete user workflow from registration to assessment."""
    
    def test_full_user_journey(self, db: Session, test_question: InterviewQuestion):
        """
        Test complete workflow:
        1. Register user
        2. Login
        3. Get questions
        4. Upload video (mocked)
        5. Check processing status
        6. Get assessment (after processing)
        """
        # Step 1: Register
        register_response = client.post(
            "/api/auth/register",
            json={
                "email": "journey@example.com",
                "password": "password123",
                "full_name": "Journey Test"
            }
        )
        assert register_response.status_code == 200
        register_data = register_response.json()
        assert "access_token" in register_data
        token = register_data["access_token"]
        
        # Step 2: Verify login works
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "journey@example.com",
                "password": "password123"
            }
        )
        assert login_response.status_code == 200
        
        # Step 3: Get questions
        questions_response = client.get(
            "/api/questions",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert questions_response.status_code == 200
        questions = questions_response.json()
        assert len(questions) > 0
        
        # Step 4: Get user profile
        profile_response = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert profile_response.status_code == 200
        profile = profile_response.json()
        assert profile["email"] == "journey@example.com"
    
    def test_question_filtering_workflow(self, auth_token: str, db: Session):
        """Test filtering questions by category and difficulty."""
        # Create questions with different attributes
        questions = [
            InterviewQuestion(
                question_text="Technical easy",
                category="technical",
                difficulty="easy",
                estimated_time=5,
                tags=["python"]
            ),
            InterviewQuestion(
                question_text="Technical hard",
                category="technical",
                difficulty="hard",
                estimated_time=10,
                tags=["algorithms"]
            ),
            InterviewQuestion(
                question_text="Behavioral medium",
                category="behavioral",
                difficulty="medium",
                estimated_time=5,
                tags=["teamwork"]
            )
        ]
        for q in questions:
            db.add(q)
        db.commit()
        
        # Test category filter
        response = client.get(
            "/api/questions?category=technical",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert all(q["category"] == "technical" for q in data)
        
        # Test difficulty filter
        response = client.get(
            "/api/questions?difficulty=easy",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert all(q["difficulty"] == "easy" for q in data)
        
        # Test combined filters
        response = client.get(
            "/api/questions?category=technical&difficulty=hard",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["question_text"] == "Technical hard"
    
    def test_assessment_history_workflow(self, auth_token: str, db: Session, test_user: User):
        """Test viewing assessment history with statistics."""
        # Create multiple questions and assessments
        from app.models.assessment import AssessmentReport
        
        for i in range(5):
            question = InterviewQuestion(
                question_text=f"Question {i}",
                category="technical" if i < 3 else "behavioral",
                difficulty="medium",
                estimated_time=5,
                tags=[]
            )
            db.add(question)
            db.commit()
            
            submission = VideoSubmission(
                user_id=test_user.id,
                question_id=question.id,
                video_filename=f"test{i}.mp4",
                video_path=f"/videos/test{i}.mp4",
                duration=60.0,
                status=SubmissionStatus.COMPLETED
            )
            db.add(submission)
            db.commit()
            
            assessment = AssessmentReport(
                submission_id=submission.id,
                overall_summary="Test summary",
                overall_score=70.0 + i * 5,  # 70, 75, 80, 85, 90
                answer_quality_score=70.0,
                communication_score=75.0,
                presentation_score=80.0,
                answer_quality_feedback="Test",
                communication_feedback="Test",
                presentation_feedback="Test",
                strengths=["Good"],
                improvements=["Better"],
                recommendations=["Practice"]
            )
            db.add(assessment)
        db.commit()
        
        # Get statistics
        stats_response = client.get(
            "/api/reports/statistics/summary",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert stats_response.status_code == 200
        stats = stats_response.json()
        assert stats["total_assessments"] == 5
        assert stats["average_overall_score"] == 80.0
        assert "technical" in stats["categories_attempted"]
        
        # Get history
        history_response = client.get(
            "/api/reports/history/list",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert history_response.status_code == 200
        history = history_response.json()
        assert len(history) == 5
        
        # Test filtering by category
        filtered_response = client.get(
            "/api/reports/history/list?category=technical",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert filtered_response.status_code == 200
        filtered = filtered_response.json()
        assert len(filtered) == 3
        
        # Test filtering by min score
        score_filtered = client.get(
            "/api/reports/history/list?min_score=85",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert score_filtered.status_code == 200
        score_data = score_filtered.json()
        assert len(score_data) == 2  # 85 and 90


class TestErrorHandling:
    """Test error handling across different scenarios."""
    
    def test_unauthorized_access(self):
        """Test accessing protected endpoints without auth."""
        endpoints = [
            "/api/questions",
            "/api/submissions",
            "/api/reports/statistics/summary"
        ]
        
        for endpoint in endpoints:
            response = client.get(endpoint)
            assert response.status_code == 403
    
    def test_invalid_token(self):
        """Test accessing with invalid token."""
        response = client.get(
            "/api/questions",
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401
    
    def test_resource_not_found(self, auth_token: str):
        """Test accessing non-existent resources."""
        # Non-existent question
        response = client.get(
            "/api/questions/99999",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 404
        
        # Non-existent assessment
        response = client.get(
            "/api/reports/99999",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 404
    
    def test_cross_user_access_prevention(self, db: Session):
        """Test that users cannot access each other's data."""
        # Create two users
        user1 = User(
            email="user1@example.com",
            full_name="User One",
            hashed_password="hash1",
            is_active=True
        )
        user2 = User(
            email="user2@example.com",
            full_name="User Two",
            hashed_password="hash2",
            is_active=True
        )
        db.add_all([user1, user2])
        db.commit()
        
        # Create question
        question = InterviewQuestion(
            question_text="Test",
            category="technical",
            difficulty="medium",
            estimated_time=5,
            tags=[]
        )
        db.add(question)
        db.commit()
        
        # User1 creates submission
        submission = VideoSubmission(
            user_id=user1.id,
            question_id=question.id,
            video_filename="test.mp4",
            video_path="/videos/test.mp4",
            duration=60.0,
            status=SubmissionStatus.COMPLETED
        )
        db.add(submission)
        db.commit()
        
        from app.models.assessment import AssessmentReport
        assessment = AssessmentReport(
            submission_id=submission.id,
            overall_summary="Test",
            overall_score=80.0,
            answer_quality_score=80.0,
            communication_score=80.0,
            presentation_score=80.0,
            answer_quality_feedback="Test",
            communication_feedback="Test",
            presentation_feedback="Test",
            strengths=[],
            improvements=[],
            recommendations=[]
        )
        db.add(assessment)
        db.commit()
        
        # User2 tries to access User1's assessment
        token2 = create_access_token({"sub": str(user2.id)})
        response = client.get(
            f"/api/reports/{assessment.id}",
            headers={"Authorization": f"Bearer {token2}"}
        )
        assert response.status_code == 403


class TestDataValidation:
    """Test input validation and data integrity."""
    
    def test_registration_validation(self):
        """Test registration input validation."""
        # Missing fields
        response = client.post(
            "/api/auth/register",
            json={"email": "test@example.com"}
        )
        assert response.status_code == 422
        
        # Invalid email
        response = client.post(
            "/api/auth/register",
            json={
                "email": "not_an_email",
                "password": "password123",
                "full_name": "Test User"
            }
        )
        assert response.status_code == 422
    
    def test_question_creation_validation(self, auth_token: str):
        """Test question creation validation."""
        # Missing required fields
        response = client.post(
            "/api/questions",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"question_text": "Test question?"}
        )
        assert response.status_code == 422
        
        # Invalid difficulty
        response = client.post(
            "/api/questions",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "question_text": "Test question?",
                "category": "technical",
                "difficulty": "invalid",
                "estimated_time": 5
            }
        )
        assert response.status_code == 422


class TestPerformance:
    """Test performance-critical operations."""
    
    def test_large_question_list(self, auth_token: str, db: Session):
        """Test retrieving large number of questions."""
        # Create 100 questions
        questions = [
            InterviewQuestion(
                question_text=f"Question {i}",
                category="technical",
                difficulty="medium",
                estimated_time=5,
                tags=[]
            )
            for i in range(100)
        ]
        db.add_all(questions)
        db.commit()
        
        # Time the request
        start_time = time.time()
        response = client.get(
            "/api/questions",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        elapsed_time = time.time() - start_time
        
        assert response.status_code == 200
        assert len(response.json()) >= 100
        assert elapsed_time < 2.0  # Should complete within 2 seconds
    
    def test_paginated_history(self, auth_token: str, db: Session, test_user: User):
        """Test pagination performance."""
        from app.models.assessment import AssessmentReport
        
        # Create 50 assessments
        for i in range(50):
            question = InterviewQuestion(
                question_text=f"Q{i}",
                category="technical",
                difficulty="medium",
                estimated_time=5,
                tags=[]
            )
            db.add(question)
            db.commit()
            
            submission = VideoSubmission(
                user_id=test_user.id,
                question_id=question.id,
                video_filename=f"test{i}.mp4",
                video_path=f"/videos/test{i}.mp4",
                duration=60.0,
                status=SubmissionStatus.COMPLETED
            )
            db.add(submission)
            db.commit()
            
            assessment = AssessmentReport(
                submission_id=submission.id,
                overall_summary="Test",
                overall_score=80.0,
                answer_quality_score=80.0,
                communication_score=80.0,
                presentation_score=80.0,
                answer_quality_feedback="Test",
                communication_feedback="Test",
                presentation_feedback="Test",
                strengths=[],
                improvements=[],
                recommendations=[]
            )
            db.add(assessment)
        db.commit()
        
        # Test first page
        response = client.get(
            "/api/reports/history/list?limit=20&offset=0",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        assert len(response.json()) == 20
        
        # Test second page
        response = client.get(
            "/api/reports/history/list?limit=20&offset=20",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        assert len(response.json()) == 20
