"""
Tests for video submission endpoints.
"""
import pytest
import io
from fastapi import status
from app.models.question import InterviewQuestion, QuestionCategory, QuestionDifficulty
from app.models.submission import VideoSubmission, SubmissionStatus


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


def create_test_question(db_session):
    """
    Helper function to create a test question.
    """
    question = InterviewQuestion(
        question_text="What is Python?",
        category=QuestionCategory.TECHNICAL,
        difficulty=QuestionDifficulty.EASY,
        expected_duration=60
    )
    db_session.add(question)
    db_session.commit()
    db_session.refresh(question)
    return question


def create_fake_video_file():
    """
    Create a fake video file for testing.
    """
    # Create a small fake MP4 file (just for testing upload logic)
    fake_content = b"fake video content for testing"
    return ("test_video.mp4", io.BytesIO(fake_content), "video/mp4")


def test_upload_video_success(client, db_session, monkeypatch):
    """
    Test successful video upload.
    """
    token = create_test_user(client)
    question = create_test_question(db_session)
    
    # Mock the save_upload_file function to avoid actual file I/O
    async def mock_save_upload_file(file, filepath):
        return 1024  # Return fake file size
    
    # Mock get_video_duration to avoid ffprobe
    def mock_get_video_duration(filepath):
        return 120
    
    monkeypatch.setattr("app.api.submissions.save_upload_file", mock_save_upload_file)
    monkeypatch.setattr("app.api.submissions.get_video_duration", mock_get_video_duration)
    
    filename, file_content, content_type = create_fake_video_file()
    
    response = client.post(
        "/api/submissions/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"question_id": question.id},
        files={"video": (filename, file_content, content_type)}
    )
    
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "submission_id" in data
    assert data["status"] == "uploaded"


def test_upload_video_unauthenticated(client, db_session):
    """
    Test that uploading without authentication fails.
    """
    question = create_test_question(db_session)
    filename, file_content, content_type = create_fake_video_file()
    
    response = client.post(
        "/api/submissions/upload",
        data={"question_id": question.id},
        files={"video": (filename, file_content, content_type)}
    )
    
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_upload_video_invalid_question(client, db_session, monkeypatch):
    """
    Test upload with non-existent question ID.
    """
    token = create_test_user(client)
    
    async def mock_save_upload_file(file, filepath):
        return 1024
    
    monkeypatch.setattr("app.api.submissions.save_upload_file", mock_save_upload_file)
    
    filename, file_content, content_type = create_fake_video_file()
    
    response = client.post(
        "/api/submissions/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"question_id": 999},
        files={"video": (filename, file_content, content_type)}
    )
    
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_upload_invalid_file_type(client, db_session):
    """
    Test that uploading non-video file fails.
    """
    token = create_test_user(client)
    question = create_test_question(db_session)
    
    # Create fake text file
    fake_content = b"This is not a video"
    
    response = client.post(
        "/api/submissions/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"question_id": question.id},
        files={"video": ("test.txt", io.BytesIO(fake_content), "text/plain")}
    )
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST


def test_get_user_submissions(client, db_session, monkeypatch):
    """
    Test getting user's submissions list.
    """
    token = create_test_user(client)
    question = create_test_question(db_session)
    
    # Mock file operations
    async def mock_save_upload_file(file, filepath):
        return 1024
    
    def mock_get_video_duration(filepath):
        return 120
    
    monkeypatch.setattr("app.api.submissions.save_upload_file", mock_save_upload_file)
    monkeypatch.setattr("app.api.submissions.get_video_duration", mock_get_video_duration)
    
    # Upload a video
    filename, file_content, content_type = create_fake_video_file()
    client.post(
        "/api/submissions/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"question_id": question.id},
        files={"video": (filename, file_content, content_type)}
    )
    
    # Get submissions
    response = client.get(
        "/api/submissions/",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1


def test_get_submission_by_id(client, db_session, monkeypatch):
    """
    Test getting specific submission details.
    """
    token = create_test_user(client)
    question = create_test_question(db_session)
    
    # Mock file operations
    async def mock_save_upload_file(file, filepath):
        return 1024
    
    def mock_get_video_duration(filepath):
        return 120
    
    monkeypatch.setattr("app.api.submissions.save_upload_file", mock_save_upload_file)
    monkeypatch.setattr("app.api.submissions.get_video_duration", mock_get_video_duration)
    
    # Upload a video
    filename, file_content, content_type = create_fake_video_file()
    upload_response = client.post(
        "/api/submissions/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"question_id": question.id},
        files={"video": (filename, file_content, content_type)}
    )
    
    submission_id = upload_response.json()["submission_id"]
    
    # Get submission details
    response = client.get(
        f"/api/submissions/{submission_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == submission_id
    assert data["question_id"] == question.id


def test_get_submission_not_found(client, db_session):
    """
    Test getting non-existent submission.
    """
    token = create_test_user(client)
    
    response = client.get(
        "/api/submissions/999",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_submission_forbidden(client, db_session, monkeypatch):
    """
    Test that users cannot access other users' submissions.
    """
    # Create first user and upload video
    token1 = create_test_user(client)
    question = create_test_question(db_session)
    
    async def mock_save_upload_file(file, filepath):
        return 1024
    
    monkeypatch.setattr("app.api.submissions.save_upload_file", mock_save_upload_file)
    
    filename, file_content, content_type = create_fake_video_file()
    upload_response = client.post(
        "/api/submissions/upload",
        headers={"Authorization": f"Bearer {token1}"},
        data={"question_id": question.id},
        files={"video": (filename, file_content, content_type)}
    )
    
    submission_id = upload_response.json()["submission_id"]
    
    # Create second user
    response = client.post(
        "/api/auth/register",
        json={
            "email": "test2@example.com",
            "username": "testuser2",
            "password": "testpassword123"
        }
    )
    token2 = response.json()["access_token"]
    
    # Try to access first user's submission with second user's token
    response = client.get(
        f"/api/submissions/{submission_id}",
        headers={"Authorization": f"Bearer {token2}"}
    )
    
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_delete_submission(client, db_session, monkeypatch):
    """
    Test deleting a submission.
    """
    token = create_test_user(client)
    question = create_test_question(db_session)
    
    # Mock file operations
    async def mock_save_upload_file(file, filepath):
        return 1024
    
    def mock_delete_video_file(filepath):
        return True
    
    monkeypatch.setattr("app.api.submissions.save_upload_file", mock_save_upload_file)
    monkeypatch.setattr("app.api.submissions.delete_video_file", mock_delete_video_file)
    
    # Upload a video
    filename, file_content, content_type = create_fake_video_file()
    upload_response = client.post(
        "/api/submissions/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"question_id": question.id},
        files={"video": (filename, file_content, content_type)}
    )
    
    submission_id = upload_response.json()["submission_id"]
    
    # Delete the submission
    response = client.delete(
        f"/api/submissions/{submission_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_204_NO_CONTENT
    
    # Verify submission is deleted
    response = client.get(
        f"/api/submissions/{submission_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_submissions_by_question(client, db_session, monkeypatch):
    """
    Test getting submissions filtered by question ID.
    """
    token = create_test_user(client)
    question = create_test_question(db_session)
    
    async def mock_save_upload_file(file, filepath):
        return 1024
    
    monkeypatch.setattr("app.api.submissions.save_upload_file", mock_save_upload_file)
    
    # Upload multiple videos for the same question
    for i in range(2):
        filename, file_content, content_type = create_fake_video_file()
        client.post(
            "/api/submissions/upload",
            headers={"Authorization": f"Bearer {token}"},
            data={"question_id": question.id},
            files={"video": (filename, file_content, content_type)}
        )
    
    # Get submissions for this question
    response = client.get(
        f"/api/submissions/question/{question.id}/submissions",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 2


def test_get_submission_stats(client, db_session, monkeypatch):
    """
    Test getting submission statistics.
    """
    token = create_test_user(client)
    question = create_test_question(db_session)
    
    async def mock_save_upload_file(file, filepath):
        return 1024
    
    monkeypatch.setattr("app.api.submissions.save_upload_file", mock_save_upload_file)
    
    # Upload a video
    filename, file_content, content_type = create_fake_video_file()
    client.post(
        "/api/submissions/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"question_id": question.id},
        files={"video": (filename, file_content, content_type)}
    )
    
    # Get stats
    response = client.get(
        "/api/submissions/stats/summary",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total_submissions"] == 1
    assert "by_status" in data
