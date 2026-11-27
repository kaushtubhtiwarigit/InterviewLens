"""
Tests for Whisper transcription service.
"""
import pytest
from unittest.mock import patch, MagicMock
from app.services.whisper_service import (
    transcribe_audio,
    detect_pauses,
    calculate_speaking_time,
    extract_filler_words,
    load_whisper_model
)
from app.models.transcript import Transcript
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
        status=SubmissionStatus.UPLOADED
    )
    db_session.add(submission)
    db_session.commit()
    db_session.refresh(submission)
    
    return submission


@pytest.mark.asyncio
async def test_transcribe_audio_success(db_session, monkeypatch):
    """
    Test successful audio transcription.
    """
    submission = create_test_submission(db_session)
    
    # Mock Whisper model and transcription
    mock_model = MagicMock()
    mock_model.transcribe.return_value = {
        "text": "This is a test transcription of the interview response.",
        "language": "en",
        "duration": 15.5
    }
    
    # Mock model loading
    def mock_load_model(model_name=None):
        return mock_model
    
    # Mock file exists check
    def mock_exists(path):
        return True
    
    # Mock cleanup
    def mock_cleanup(path):
        return True
    
    monkeypatch.setattr("app.services.whisper_service.load_whisper_model", mock_load_model)
    monkeypatch.setattr("os.path.exists", mock_exists)
    monkeypatch.setattr("app.services.whisper_service.cleanup_audio_file", mock_cleanup)
    
    # Transcribe
    transcript_id = await transcribe_audio(submission.id, "/tmp/audio.wav", db_session)
    
    assert transcript_id is not None
    
    # Verify transcript was saved
    transcript = db_session.query(Transcript).filter(
        Transcript.id == transcript_id
    ).first()
    
    assert transcript is not None
    assert transcript.submission_id == submission.id
    assert transcript.full_text == "This is a test transcription of the interview response."
    assert transcript.word_count == 10
    assert transcript.language == "en"
    assert transcript.audio_duration == 15.5


@pytest.mark.asyncio
async def test_transcribe_audio_file_not_found(db_session, monkeypatch):
    """
    Test transcription fails when audio file doesn't exist.
    """
    submission = create_test_submission(db_session)
    
    # Mock file doesn't exist
    def mock_exists(path):
        return False
    
    monkeypatch.setattr("os.path.exists", mock_exists)
    
    # Transcribe
    transcript_id = await transcribe_audio(submission.id, "/tmp/audio.wav", db_session)
    
    assert transcript_id is None


@pytest.mark.asyncio
async def test_transcribe_audio_handles_error(db_session, monkeypatch):
    """
    Test transcription handles Whisper errors gracefully.
    """
    submission = create_test_submission(db_session)
    
    # Mock Whisper model that raises error
    mock_model = MagicMock()
    mock_model.transcribe.side_effect = Exception("Transcription failed")
    
    def mock_load_model(model_name=None):
        return mock_model
    
    def mock_exists(path):
        return True
    
    monkeypatch.setattr("app.services.whisper_service.load_whisper_model", mock_load_model)
    monkeypatch.setattr("os.path.exists", mock_exists)
    
    # Transcribe
    transcript_id = await transcribe_audio(submission.id, "/tmp/audio.wav", db_session)
    
    assert transcript_id is None


def test_detect_pauses():
    """
    Test pause detection from Whisper segments.
    """
    segments = [
        {"start": 0.0, "end": 2.5},
        {"start": 3.5, "end": 5.0},  # 1.0 second pause
        {"start": 5.2, "end": 8.0},  # 0.2 second pause (ignored)
        {"start": 10.0, "end": 12.0}  # 2.0 second pause
    ]
    
    result = detect_pauses(segments)
    
    assert result["pause_count"] == 2
    assert result["longest_pause"] == 2.0
    assert result["total_pause_duration"] == 3.0


def test_detect_pauses_no_pauses():
    """
    Test pause detection when there are no significant pauses.
    """
    segments = [
        {"start": 0.0, "end": 2.5},
        {"start": 2.6, "end": 5.0},  # 0.1 second (too short)
        {"start": 5.2, "end": 8.0}
    ]
    
    result = detect_pauses(segments)
    
    assert result["pause_count"] == 0
    assert result["total_pause_duration"] == 0.0


def test_calculate_speaking_time():
    """
    Test calculation of total speaking time.
    """
    segments = [
        {"start": 0.0, "end": 2.5},    # 2.5 seconds
        {"start": 3.5, "end": 5.0},    # 1.5 seconds
        {"start": 10.0, "end": 12.0}   # 2.0 seconds
    ]
    
    total_time = calculate_speaking_time(segments)
    
    assert total_time == 6.0  # 2.5 + 1.5 + 2.0


def test_calculate_speaking_time_empty():
    """
    Test calculation with no segments.
    """
    total_time = calculate_speaking_time([])
    assert total_time == 0.0


def test_extract_filler_words():
    """
    Test extraction of filler words from transcript.
    """
    text = "Um, so I think, like, the answer is, you know, actually quite simple."
    
    result = extract_filler_words(text)
    
    assert result["total_filler_words"] > 0
    assert any(f["word"] == "um" for f in result["filler_words"])
    assert any(f["word"] == "like" for f in result["filler_words"])
    assert any(f["word"] == "you know" for f in result["filler_words"])
    assert any(f["word"] == "actually" for f in result["filler_words"])


def test_extract_filler_words_none_found():
    """
    Test filler word extraction when none are present.
    """
    text = "This is a clean transcript without any filler words."
    
    result = extract_filler_words(text)
    
    assert result["total_filler_words"] == 0
    assert len(result["filler_words"]) == 0


def test_extract_filler_words_case_insensitive():
    """
    Test that filler word detection is case-insensitive.
    """
    text = "UM, so LIKE, I mean, the ACTUALLY correct answer is BASICALLY this."
    
    result = extract_filler_words(text)
    
    assert result["total_filler_words"] > 0


def test_load_whisper_model_caching(monkeypatch):
    """
    Test that Whisper models are cached after first load.
    """
    mock_whisper = MagicMock()
    mock_model = MagicMock()
    mock_whisper.load_model.return_value = mock_model
    
    monkeypatch.setattr("app.services.whisper_service.whisper", mock_whisper)
    
    # Clear cache first
    from app.services.whisper_service import _model_cache
    _model_cache.clear()
    
    # First load
    model1 = load_whisper_model("base")
    assert mock_whisper.load_model.call_count == 1
    
    # Second load (should use cache)
    model2 = load_whisper_model("base")
    assert mock_whisper.load_model.call_count == 1  # Still 1, not called again
    
    assert model1 == model2  # Same model instance
