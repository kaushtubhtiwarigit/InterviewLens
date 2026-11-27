"""
Tests for video analysis service using OpenCV.
"""
import pytest
import numpy as np
from unittest.mock import patch, MagicMock
from app.services.video_service import (
    analyze_video_frames,
    sample_video_frames,
    detect_faces_in_frame,
    calculate_brightness,
    analyze_frame_stability,
    assess_lighting_quality,
    calculate_face_visibility_metrics,
    calculate_presentation_score,
    load_face_detector
)
from app.models.video_analysis import VideoAnalysis
from app.models.submission import VideoSubmission, SubmissionStatus
from app.models.question import InterviewQuestion, QuestionCategory, QuestionDifficulty


def create_test_submission(db_session):
    """
    Helper to create a test submission.
    """
    question = InterviewQuestion(
        question_text="Test question",
        category=QuestionCategory.TECHNICAL,
        difficulty=QuestionDifficulty.EASY,
        expected_duration=60
    )
    db_session.add(question)
    db_session.commit()
    
    submission = VideoSubmission(
        user_id=1,
        question_id=question.id,
        video_filename="test_video.mp4",
        video_path="/tmp/test_video.mp4",
        status=SubmissionStatus.PROCESSING
    )
    db_session.add(submission)
    db_session.commit()
    db_session.refresh(submission)
    
    return submission


def create_mock_frame(width=640, height=480):
    """
    Create a mock video frame.
    """
    # Create a random RGB frame
    frame = np.random.randint(0, 256, (height, width, 3), dtype=np.uint8)
    return frame


def test_calculate_brightness():
    """
    Test brightness calculation.
    """
    # Create a bright frame (high values)
    bright_frame = np.full((480, 640, 3), 200, dtype=np.uint8)
    brightness = calculate_brightness(bright_frame)
    assert brightness > 150
    
    # Create a dark frame (low values)
    dark_frame = np.full((480, 640, 3), 50, dtype=np.uint8)
    brightness = calculate_brightness(dark_frame)
    assert brightness < 100


def test_assess_lighting_quality():
    """
    Test lighting quality assessment.
    """
    # Good lighting (100-180 range)
    good_brightness = [120, 130, 125, 128, 135]
    result = assess_lighting_quality(good_brightness)
    
    assert result["assessment"] == "good"
    assert result["quality_score"] == 1.0
    assert 100 <= result["average_brightness"] <= 180
    
    # Too dark
    dark_brightness = [50, 60, 55, 58]
    result = assess_lighting_quality(dark_brightness)
    
    assert result["assessment"] == "too dark"
    assert result["quality_score"] < 0.5
    
    # Too bright
    bright_brightness = [220, 230, 225, 228]
    result = assess_lighting_quality(bright_brightness)
    
    assert result["assessment"] == "too bright"
    assert result["quality_score"] < 0.5


def test_assess_lighting_quality_empty():
    """
    Test lighting assessment with no data.
    """
    result = assess_lighting_quality([])
    
    assert result["quality_score"] == 0.0
    assert result["assessment"] == "unknown"


def test_analyze_frame_stability():
    """
    Test frame stability analysis.
    """
    # Create identical frames (very stable)
    stable_frames = [create_mock_frame() for _ in range(5)]
    for i in range(1, len(stable_frames)):
        stable_frames[i] = stable_frames[0].copy()
    
    stability = analyze_frame_stability(stable_frames)
    assert stability > 0.9  # Should be very stable
    
    # Create very different frames (unstable)
    unstable_frames = [create_mock_frame() for _ in range(5)]
    
    stability = analyze_frame_stability(unstable_frames)
    assert stability < 1.0  # Should be less stable


def test_analyze_frame_stability_single_frame():
    """
    Test stability with only one frame.
    """
    frames = [create_mock_frame()]
    stability = analyze_frame_stability(frames)
    assert stability == 1.0  # Default to stable


def test_calculate_face_visibility_metrics():
    """
    Test face visibility calculation.
    """
    # Faces detected in all frames
    all_faces = [[(100, 100, 200, 200)] for _ in range(10)]
    result = calculate_face_visibility_metrics(all_faces)
    
    assert result["frames_with_face"] == 10
    assert result["face_visibility_percentage"] == 100.0
    assert result["consistently_visible"] is True
    
    # Faces detected in half the frames
    half_faces = [[(100, 100, 200, 200)] if i % 2 == 0 else [] for i in range(10)]
    result = calculate_face_visibility_metrics(half_faces)
    
    assert result["frames_with_face"] == 5
    assert result["face_visibility_percentage"] == 50.0
    assert result["consistently_visible"] is False
    
    # No faces detected
    no_faces = [[] for _ in range(10)]
    result = calculate_face_visibility_metrics(no_faces)
    
    assert result["frames_with_face"] == 0
    assert result["face_visibility_percentage"] == 0.0


def test_calculate_face_visibility_metrics_empty():
    """
    Test face visibility with no frames.
    """
    result = calculate_face_visibility_metrics([])
    assert result["face_visibility_percentage"] == 0.0


@pytest.mark.asyncio
async def test_analyze_video_frames_success(db_session, monkeypatch):
    """
    Test successful video analysis.
    """
    submission = create_test_submission(db_session)
    
    # Mock video frame sampling
    mock_frames = [create_mock_frame() for _ in range(10)]
    
    def mock_sample(video_path, sample_rate=30):
        return mock_frames
    
    # Mock face detection
    def mock_detect_faces(frame):
        return [(100, 100, 200, 200)]  # One face detected
    
    # Mock file exists
    def mock_exists(path):
        return True
    
    monkeypatch.setattr("app.services.video_service.sample_video_frames", mock_sample)
    monkeypatch.setattr("app.services.video_service.detect_faces_in_frame", mock_detect_faces)
    monkeypatch.setattr("os.path.exists", mock_exists)
    
    # Analyze video
    analysis_id = await analyze_video_frames(submission.id, "/tmp/test.mp4", db_session)
    
    assert analysis_id is not None
    
    # Verify analysis was saved
    analysis = db_session.query(VideoAnalysis).filter(
        VideoAnalysis.id == analysis_id
    ).first()
    
    assert analysis is not None
    assert analysis.submission_id == submission.id
    assert analysis.total_frames_analyzed == 10
    assert analysis.face_visibility_percentage > 0


@pytest.mark.asyncio
async def test_analyze_video_frames_file_not_found(db_session, monkeypatch):
    """
    Test video analysis fails when file doesn't exist.
    """
    submission = create_test_submission(db_session)
    
    def mock_exists(path):
        return False
    
    monkeypatch.setattr("os.path.exists", mock_exists)
    
    result = await analyze_video_frames(submission.id, "/tmp/test.mp4", db_session)
    assert result is None


@pytest.mark.asyncio
async def test_analyze_video_frames_no_frames(db_session, monkeypatch):
    """
    Test video analysis fails when no frames can be sampled.
    """
    submission = create_test_submission(db_session)
    
    def mock_sample(video_path, sample_rate=30):
        return []  # No frames
    
    def mock_exists(path):
        return True
    
    monkeypatch.setattr("app.services.video_service.sample_video_frames", mock_sample)
    monkeypatch.setattr("os.path.exists", mock_exists)
    
    result = await analyze_video_frames(submission.id, "/tmp/test.mp4", db_session)
    assert result is None


def test_calculate_presentation_score_good():
    """
    Test presentation score with good metrics.
    """
    analysis = VideoAnalysis(
        submission_id=1,
        face_visibility_percentage=95.0,
        face_consistently_visible=True,
        lighting_quality=0.9,
        frame_stability_score=0.95,
        brightness_consistency=0.8
    )
    
    score = calculate_presentation_score(analysis)
    assert score >= 100.0  # Can go above 100 with bonuses


def test_calculate_presentation_score_poor():
    """
    Test presentation score with poor metrics.
    """
    analysis = VideoAnalysis(
        submission_id=1,
        face_visibility_percentage=30.0,
        face_consistently_visible=False,
        lighting_quality=0.3,
        frame_stability_score=0.5,
        brightness_consistency=0.4
    )
    
    score = calculate_presentation_score(analysis)
    assert score < 60.0


def test_calculate_presentation_score_boundaries():
    """
    Test that score stays within 0-100 range.
    """
    # Worst case scenario
    analysis = VideoAnalysis(
        submission_id=1,
        face_visibility_percentage=0.0,
        lighting_quality=0.0,
        frame_stability_score=0.0,
        brightness_consistency=0.0
    )
    
    score = calculate_presentation_score(analysis)
    assert 0.0 <= score <= 100.0


def test_detect_faces_in_frame(monkeypatch):
    """
    Test face detection in a single frame.
    """
    # Mock face cascade
    mock_cascade = MagicMock()
    mock_cascade.detectMultiScale.return_value = np.array([[100, 100, 200, 200]])
    
    def mock_load_detector():
        return mock_cascade
    
    monkeypatch.setattr("app.services.video_service.load_face_detector", mock_load_detector)
    
    frame = create_mock_frame()
    faces = detect_faces_in_frame(frame)
    
    assert len(faces) > 0


def test_sample_video_frames(monkeypatch):
    """
    Test video frame sampling.
    """
    # Mock VideoCapture
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    mock_cap.read.side_effect = [
        (True, create_mock_frame()),
        (True, create_mock_frame()),
        (True, create_mock_frame()),
        (False, None)  # End of video
    ]
    
    mock_videocapture = MagicMock(return_value=mock_cap)
    
    monkeypatch.setattr("cv2.VideoCapture", mock_videocapture)
    
    frames = sample_video_frames("/tmp/test.mp4", sample_rate=1)
    
    # Should sample 3 frames (one for each read that returned True)
    assert len(frames) == 3


def test_load_face_detector_caching(monkeypatch):
    """
    Test that face detector is cached after first load.
    """
    mock_cascade = MagicMock()
    mock_cascade.empty.return_value = False
    
    mock_cascade_class = MagicMock(return_value=mock_cascade)
    
    monkeypatch.setattr("cv2.CascadeClassifier", mock_cascade_class)
    
    # Clear global cache
    import app.services.video_service as video_service
    video_service._face_cascade = None
    
    # First load
    detector1 = load_face_detector()
    assert mock_cascade_class.call_count == 1
    
    # Second load (should use cache)
    detector2 = load_face_detector()
    assert mock_cascade_class.call_count == 1  # Still 1, not called again
    
    assert detector1 == detector2  # Same instance
