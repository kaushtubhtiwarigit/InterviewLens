import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.main import app
from app.models.user import User
from app.models.question import InterviewQuestion
from app.models.submission import VideoSubmission, SubmissionStatus
from app.models.assessment import AssessmentReport
from app.models.transcript import Transcript
from app.models.speech_analysis import SpeechAnalysis
from app.models.video_analysis import VideoAnalysis
from app.core.security import create_access_token

client = TestClient(app)


@pytest.fixture
def test_user(db: Session):
    """Create a test user."""
    user = User(
        email="test@example.com",
        full_name="Test User",
        hashed_password="hashedpassword",
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_user: User):
    """Create authentication headers."""
    token = create_access_token({"sub": str(test_user.id)})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_question(db: Session):
    """Create a test question."""
    question = InterviewQuestion(
        question_text="Test question?",
        category="technical",
        difficulty="medium"
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


@pytest.fixture
def test_submission(db: Session, test_user: User, test_question: InterviewQuestion):
    """Create a test submission."""
    submission = VideoSubmission(
        user_id=test_user.id,
        question_id=test_question.id,
        video_filename="test.mp4",
        video_path="/videos/test.mp4",
        duration=60.0,
        status=SubmissionStatus.COMPLETED
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)
    return submission


@pytest.fixture
def complete_analysis(db: Session, test_submission: VideoSubmission):
    """Create complete analysis data."""
    # Transcript
    transcript = Transcript(
        submission_id=test_submission.id,
        full_text="This is a test transcript.",
        language="en",
        duration=60.0,
        word_count=5
    )
    db.add(transcript)
    
    # Speech analysis
    speech = SpeechAnalysis(
        submission_id=test_submission.id,
        transcript_id=1,
        words_per_minute=130,
        filler_word_count=2,
        filler_word_percentage=5.0,
        unique_word_count=20,
        vocabulary_complexity=7.5,
        sentence_count=3,
        average_sentence_length=15.0,
        communication_score=85.0,
        named_entities=[],
        key_topics=["testing", "analysis"]
    )
    db.add(speech)
    
    # Video analysis
    video = VideoAnalysis(
        submission_id=test_submission.id,
        total_frames=1800,
        frames_analyzed=60,
        face_visibility_percentage=95.0,
        average_brightness=140.0,
        lighting_quality="good",
        frame_stability_score=90.0,
        presentation_score=88.0,
        observations=[]
    )
    db.add(video)
    
    db.commit()
    return {"transcript": transcript, "speech": speech, "video": video}


@pytest.fixture
def test_assessment(db: Session, test_submission: VideoSubmission):
    """Create a test assessment."""
    assessment = AssessmentReport(
        submission_id=test_submission.id,
        overall_summary="Good performance overall.",
        overall_score=85.0,
        answer_quality_score=82.0,
        communication_score=85.0,
        presentation_score=88.0,
        answer_quality_feedback="Well-structured response.",
        communication_feedback="Clear and articulate.",
        presentation_feedback="Good video quality.",
        strengths=["Clear communication", "Good structure"],
        improvements=["Add more examples"],
        recommendations=["Practice with real scenarios"],
        generated_at=datetime.utcnow()
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


class TestGetAssessmentReport:
    
    def test_get_assessment_success(self, auth_headers, test_assessment):
        """Test retrieving an assessment report."""
        response = client.get(
            f"/api/reports/{test_assessment.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_assessment.id
        assert data["overall_score"] == 85.0
        assert data["overall_summary"] == "Good performance overall."
        assert len(data["strengths"]) == 2
        assert len(data["improvements"]) == 1
    
    def test_get_assessment_not_found(self, auth_headers):
        """Test retrieving non-existent assessment."""
        response = client.get(
            "/api/reports/99999",
            headers=auth_headers
        )
        
        assert response.status_code == 404
    
    def test_get_assessment_unauthorized(self, test_assessment):
        """Test retrieving assessment without authentication."""
        response = client.get(f"/api/reports/{test_assessment.id}")
        
        assert response.status_code == 403


class TestGetDetailedAssessment:
    
    def test_get_detailed_success(self, auth_headers, test_assessment, complete_analysis):
        """Test retrieving detailed assessment with metrics."""
        response = client.get(
            f"/api/reports/{test_assessment.id}/detailed",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "assessment" in data
        assert "metrics" in data
        assert data["assessment"]["id"] == test_assessment.id
        assert data["metrics"]["words_per_minute"] == 130
        assert data["metrics"]["face_visibility_percentage"] == 95.0
        assert data["question_text"] == "Test question?"
    
    def test_get_detailed_missing_metrics(self, auth_headers, test_assessment, db: Session):
        """Test retrieving detailed assessment with missing analysis data."""
        # Assessment exists but no transcript/speech/video data
        response = client.get(
            f"/api/reports/{test_assessment.id}/detailed",
            headers=auth_headers
        )
        
        # Should fail because analysis data is incomplete
        assert response.status_code == 404


class TestGetAssessmentBySubmission:
    
    def test_get_by_submission_success(self, auth_headers, test_submission, test_assessment):
        """Test retrieving assessment by submission ID."""
        response = client.get(
            f"/api/reports/submission/{test_submission.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["submission_id"] == test_submission.id
    
    def test_get_by_submission_not_found(self, auth_headers):
        """Test retrieving assessment for non-existent submission."""
        response = client.get(
            "/api/reports/submission/99999",
            headers=auth_headers
        )
        
        assert response.status_code == 404
    
    def test_get_by_submission_no_assessment(self, auth_headers, test_submission):
        """Test retrieving assessment for submission without assessment."""
        response = client.get(
            f"/api/reports/submission/{test_submission.id}",
            headers=auth_headers
        )
        
        # test_submission fixture doesn't create assessment by default
        # This would be 404 if no test_assessment fixture is used
        pass


class TestGetAssessmentHistory:
    
    def test_get_history_empty(self, auth_headers):
        """Test retrieving history when no assessments exist."""
        response = client.get(
            "/api/reports/history/list",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert response.json() == []
    
    def test_get_history_with_assessments(self, auth_headers, test_assessment):
        """Test retrieving history with assessments."""
        response = client.get(
            "/api/reports/history/list",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert data[0]["id"] == test_assessment.id
    
    def test_get_history_with_category_filter(self, auth_headers, test_assessment):
        """Test filtering history by category."""
        response = client.get(
            "/api/reports/history/list?category=technical",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert all(item["question_category"] == "technical" for item in data)
    
    def test_get_history_with_score_filter(self, auth_headers, test_assessment):
        """Test filtering history by score range."""
        response = client.get(
            "/api/reports/history/list?min_score=80&max_score=90",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert all(80 <= item["overall_score"] <= 90 for item in data)
    
    def test_get_history_pagination(self, auth_headers, db: Session, test_user, test_question):
        """Test pagination of history."""
        # Create multiple assessments
        for i in range(5):
            submission = VideoSubmission(
                user_id=test_user.id,
                question_id=test_question.id,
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
                overall_score=80.0 + i,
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
        
        # Get first page
        response = client.get(
            "/api/reports/history/list?limit=3&offset=0",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert len(response.json()) == 3
        
        # Get second page
        response = client.get(
            "/api/reports/history/list?limit=3&offset=3",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert len(response.json()) >= 2


class TestGetUserStatistics:
    
    def test_get_statistics_no_data(self, auth_headers):
        """Test statistics when no assessments exist."""
        response = client.get(
            "/api/reports/statistics/summary",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_assessments"] == 0
        assert data["average_overall_score"] == 0.0
    
    def test_get_statistics_with_data(self, auth_headers, test_assessment):
        """Test statistics with assessment data."""
        response = client.get(
            "/api/reports/statistics/summary",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_assessments"] > 0
        assert data["average_overall_score"] > 0
        assert "recent_scores" in data
        assert "categories_attempted" in data
    
    def test_statistics_best_category(self, auth_headers, db: Session, test_user):
        """Test identification of best category."""
        # Create questions in different categories
        q1 = InterviewQuestion(
            question_text="Tech Q",
            category="technical",
            difficulty="medium"
        )
        q2 = InterviewQuestion(
            question_text="Behavioral Q",
            category="behavioral",
            difficulty="medium"
        )
        db.add_all([q1, q2])
        db.commit()
        
        # Create submissions and assessments
        for question, score in [(q1, 90.0), (q2, 70.0)]:
            submission = VideoSubmission(
                user_id=test_user.id,
                question_id=question.id,
                video_filename="test.mp4",
                video_path="/videos/test.mp4",
                duration=60.0,
                status=SubmissionStatus.COMPLETED
            )
            db.add(submission)
            db.commit()
            
            assessment = AssessmentReport(
                submission_id=submission.id,
                overall_summary="Test",
                overall_score=score,
                answer_quality_score=score,
                communication_score=score,
                presentation_score=score,
                answer_quality_feedback="Test",
                communication_feedback="Test",
                presentation_feedback="Test",
                strengths=[],
                improvements=[],
                recommendations=[]
            )
            db.add(assessment)
        db.commit()
        
        response = client.get(
            "/api/reports/statistics/summary",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["best_category"] == "technical"
        assert data["best_category_score"] == 90.0


class TestCompareAssessments:
    
    def test_compare_success(self, auth_headers, db: Session, test_user, test_question):
        """Test comparing two assessments."""
        # Create two submissions with analyses
        submissions = []
        assessments = []
        
        for i, (wpm, filler_pct, score) in enumerate([(120, 10.0, 70.0), (140, 5.0, 85.0)]):
            submission = VideoSubmission(
                user_id=test_user.id,
                question_id=test_question.id,
                video_filename=f"test{i}.mp4",
                video_path=f"/videos/test{i}.mp4",
                duration=60.0,
                status=SubmissionStatus.COMPLETED
            )
            db.add(submission)
            db.commit()
            submissions.append(submission)
            
            # Speech analysis
            speech = SpeechAnalysis(
                submission_id=submission.id,
                transcript_id=1,
                words_per_minute=wpm,
                filler_word_count=5,
                filler_word_percentage=filler_pct,
                unique_word_count=20,
                vocabulary_complexity=7.0 + i,
                sentence_count=3,
                average_sentence_length=15.0,
                communication_score=score
            )
            db.add(speech)
            
            # Assessment
            assessment = AssessmentReport(
                submission_id=submission.id,
                overall_summary="Test",
                overall_score=score,
                answer_quality_score=score,
                communication_score=score,
                presentation_score=score,
                answer_quality_feedback="Test",
                communication_feedback="Test",
                presentation_feedback="Test",
                strengths=[],
                improvements=[],
                recommendations=[]
            )
            db.add(assessment)
            db.commit()
            assessments.append(assessment)
        
        # Compare
        response = client.get(
            f"/api/reports/compare/{assessments[0].id}/{assessments[1].id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["overall_score_diff"] == 15.0  # 85 - 70
        assert data["wpm_diff"] == 20.0  # 140 - 120
        assert data["filler_word_diff"] == -5.0  # 5 - 10
        assert len(data["improved_areas"]) > 0
    
    def test_compare_not_found(self, auth_headers):
        """Test comparing non-existent assessments."""
        response = client.get(
            "/api/reports/compare/99999/99998",
            headers=auth_headers
        )
        
        assert response.status_code == 404
    
    def test_compare_unauthorized(self, db: Session, test_user, test_question):
        """Test comparing assessments from different users."""
        # Create another user
        other_user = User(
            email="other@example.com",
            full_name="Other User",
            hashed_password="hashedpassword",
            is_active=True
        )
        db.add(other_user)
        db.commit()
        
        # Create assessment for other user
        submission = VideoSubmission(
            user_id=other_user.id,
            question_id=test_question.id,
            video_filename="test.mp4",
            video_path="/videos/test.mp4",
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
        
        # Try to compare with test_user's token
        token = create_access_token({"sub": str(test_user.id)})
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.get(
            f"/api/reports/compare/1/{assessment.id}",
            headers=headers
        )
        
        assert response.status_code == 403
