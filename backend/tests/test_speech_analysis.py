"""
Tests for speech analysis service.
"""
import pytest
from unittest.mock import patch, MagicMock
from app.services.speech_service import (
    analyze_speech,
    calculate_words_per_minute,
    detect_filler_words,
    analyze_sentence_structure,
    analyze_vocabulary,
    find_repeated_phrases,
    calculate_communication_score,
    load_spacy_model
)
from app.models.transcript import Transcript
from app.models.speech_analysis import SpeechAnalysis
from app.models.submission import VideoSubmission, SubmissionStatus
from app.models.question import InterviewQuestion, QuestionCategory, QuestionDifficulty


def create_test_data(db_session):
    """
    Helper to create test submission and transcript.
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
    
    transcript = Transcript(
        submission_id=submission.id,
        full_text="This is a test transcript. It contains multiple sentences. Some sentences are longer than others.",
        word_count=15,
        audio_duration=10.0,
        language="en"
    )
    db_session.add(transcript)
    db_session.commit()
    db_session.refresh(transcript)
    
    return submission, transcript


def test_calculate_words_per_minute():
    """
    Test WPM calculation.
    """
    # 120 words in 60 seconds = 120 WPM
    wpm = calculate_words_per_minute(120, 60.0)
    assert wpm == 120.0
    
    # 150 words in 90 seconds = 100 WPM
    wpm = calculate_words_per_minute(150, 90.0)
    assert wpm == 100.0
    
    # Edge case: zero duration
    wpm = calculate_words_per_minute(100, 0.0)
    assert wpm == 0.0


def test_detect_filler_words():
    """
    Test filler word detection.
    """
    text = "Um, so I think, like, the answer is, you know, actually quite simple."
    
    result = detect_filler_words(text)
    
    assert result["total_count"] > 0
    assert len(result["fillers"]) > 0
    
    # Check specific filler words
    filler_words = [f["word"] for f in result["fillers"]]
    assert "um" in filler_words
    assert "like" in filler_words
    assert "you know" in filler_words
    assert "actually" in filler_words


def test_detect_filler_words_none():
    """
    Test filler word detection with clean text.
    """
    text = "This is a clean transcript without any filler words."
    
    result = detect_filler_words(text)
    
    assert result["total_count"] == 0
    assert len(result["fillers"]) == 0


def test_detect_filler_words_case_insensitive():
    """
    Test that filler word detection is case-insensitive.
    """
    text = "UM, so LIKE, I MEAN, the answer is."
    
    result = detect_filler_words(text)
    
    assert result["total_count"] >= 3


def test_analyze_sentence_structure(monkeypatch):
    """
    Test sentence structure analysis.
    """
    # Mock spaCy doc
    mock_sent1 = MagicMock()
    mock_sent1.__len__ = lambda self: 5
    
    mock_sent2 = MagicMock()
    mock_sent2.__len__ = lambda self: 10
    
    mock_sent3 = MagicMock()
    mock_sent3.__len__ = lambda self: 7
    
    mock_doc = MagicMock()
    mock_doc.sents = [mock_sent1, mock_sent2, mock_sent3]
    
    result = analyze_sentence_structure(mock_doc)
    
    assert result["sentence_count"] == 3
    assert result["average_sentence_length"] == pytest.approx(7.33, rel=0.01)
    assert result["longest_sentence"] == 10
    assert result["shortest_sentence"] == 5


def test_analyze_sentence_structure_empty():
    """
    Test sentence structure with no sentences.
    """
    mock_doc = MagicMock()
    mock_doc.sents = []
    
    result = analyze_sentence_structure(mock_doc)
    
    assert result["sentence_count"] == 0
    assert result["average_sentence_length"] == 0.0


def test_analyze_vocabulary(monkeypatch):
    """
    Test vocabulary analysis.
    """
    # Mock spaCy tokens
    mock_tokens = []
    words = ["this", "is", "a", "test", "this", "is", "another", "test"]
    
    for word in words:
        token = MagicMock()
        token.text = word
        token.is_punct = False
        token.is_space = False
        mock_tokens.append(token)
    
    mock_doc = MagicMock()
    mock_doc.__iter__ = lambda self: iter(mock_tokens)
    
    result = analyze_vocabulary(mock_doc)
    
    assert result["total_words"] == 8
    assert result["unique_words"] == 5  # this, is, a, test, another
    assert result["vocabulary_complexity"] == pytest.approx(5/8, rel=0.01)


def test_find_repeated_phrases():
    """
    Test repeated phrase detection.
    """
    text = "I think this is good. I think this is very good. I think so."
    
    result = find_repeated_phrases(text)
    
    assert len(result) > 0
    # "i think" should be detected multiple times
    i_think_phrases = [p for p in result if "i think" in p["phrase"]]
    assert len(i_think_phrases) > 0


def test_find_repeated_phrases_none():
    """
    Test repeated phrase detection with no repeats.
    """
    text = "Every single phrase here is completely unique and different."
    
    result = find_repeated_phrases(text)
    
    # Should have minimal or no repeated phrases
    assert len(result) <= 1


@pytest.mark.asyncio
async def test_analyze_speech_success(db_session, monkeypatch):
    """
    Test successful speech analysis.
    """
    submission, transcript = create_test_data(db_session)
    
    # Mock spaCy model and document
    mock_doc = MagicMock()
    
    # Mock sentences
    mock_sent = MagicMock()
    mock_sent.__len__ = lambda self: 10
    mock_doc.sents = [mock_sent, mock_sent, mock_sent]
    
    # Mock tokens for vocabulary
    mock_token = MagicMock()
    mock_token.text = "test"
    mock_token.is_punct = False
    mock_token.is_space = False
    mock_doc.__iter__ = lambda self: [mock_token] * 15
    
    # Mock noun chunks
    mock_chunk = MagicMock()
    mock_chunk.text = "test transcript"
    mock_doc.noun_chunks = [mock_chunk]
    
    # Mock entities
    mock_doc.ents = []
    
    # Mock spaCy model
    mock_nlp = MagicMock()
    mock_nlp.return_value = mock_doc
    
    def mock_load_model():
        return mock_nlp
    
    monkeypatch.setattr("app.services.speech_service.load_spacy_model", mock_load_model)
    
    # Analyze speech
    analysis_id = await analyze_speech(submission.id, transcript.id, db_session)
    
    assert analysis_id is not None
    
    # Verify analysis was saved
    analysis = db_session.query(SpeechAnalysis).filter(
        SpeechAnalysis.id == analysis_id
    ).first()
    
    assert analysis is not None
    assert analysis.submission_id == submission.id
    assert analysis.words_per_minute > 0


@pytest.mark.asyncio
async def test_analyze_speech_transcript_not_found(db_session):
    """
    Test speech analysis fails when transcript doesn't exist.
    """
    result = await analyze_speech(1, 999, db_session)
    assert result is None


def test_calculate_communication_score_optimal():
    """
    Test communication score with optimal metrics.
    """
    analysis = SpeechAnalysis(
        submission_id=1,
        words_per_minute=135.0,  # Optimal range
        filler_word_count=2,
        unique_word_count=100,
        vocabulary_complexity=0.6,  # Good complexity
        average_sentence_length=18.0  # Optimal
    )
    
    score = calculate_communication_score(analysis)
    
    # Should be a high score
    assert score >= 100.0  # Can go above 100 with bonuses


def test_calculate_communication_score_poor():
    """
    Test communication score with poor metrics.
    """
    analysis = SpeechAnalysis(
        submission_id=1,
        words_per_minute=200.0,  # Too fast
        filler_word_count=50,  # Too many fillers
        unique_word_count=100,
        vocabulary_complexity=0.2,  # Low complexity
        average_sentence_length=35.0  # Too long
    )
    
    score = calculate_communication_score(analysis)
    
    # Should be a lower score
    assert score < 80.0


def test_calculate_communication_score_boundaries():
    """
    Test that score stays within 0-100 range.
    """
    # Test maximum penalties
    analysis = SpeechAnalysis(
        submission_id=1,
        words_per_minute=250.0,
        filler_word_count=100,
        unique_word_count=50,
        vocabulary_complexity=0.1,
        average_sentence_length=50.0
    )
    
    score = calculate_communication_score(analysis)
    
    assert 0.0 <= score <= 100.0


def test_load_spacy_model_caching(monkeypatch):
    """
    Test that spaCy model is cached after first load.
    """
    mock_spacy = MagicMock()
    mock_model = MagicMock()
    mock_spacy.load.return_value = mock_model
    
    monkeypatch.setattr("app.services.speech_service.spacy", mock_spacy)
    
    # Clear global cache
    import app.services.speech_service as speech_service
    speech_service._nlp_model = None
    
    # First load
    model1 = load_spacy_model()
    assert mock_spacy.load.call_count == 1
    
    # Second load (should use cache)
    model2 = load_spacy_model()
    assert mock_spacy.load.call_count == 1  # Still 1, not called again
    
    assert model1 == model2  # Same model instance
