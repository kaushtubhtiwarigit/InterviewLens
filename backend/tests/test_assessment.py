import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
from datetime import datetime

from app.services.assessment_service import (
    generate_assessment,
    check_ollama_connection,
    call_ollama,
    build_assessment_prompt,
    parse_llm_response,
    calculate_scores
)
from app.models.assessment import AssessmentReport
from app.models.transcript import Transcript
from app.models.speech_analysis import SpeechAnalysis
from app.models.video_analysis import VideoAnalysis
from app.models.question import InterviewQuestion
from app.models.submission import VideoSubmission


@pytest.fixture
def mock_db():
    return Mock(spec=Session)


@pytest.fixture
def sample_transcript():
    return Transcript(
        id=1,
        submission_id=1,
        full_text="I would approach this problem by breaking it down into smaller components and analyzing each part systematically.",
        language="en",
        duration=30.0,
        word_count=18
    )


@pytest.fixture
def sample_speech_analysis():
    return SpeechAnalysis(
        id=1,
        submission_id=1,
        transcript_id=1,
        words_per_minute=130,
        filler_word_count=2,
        filler_word_percentage=5.5,
        unique_word_count=15,
        vocabulary_complexity=8.3,
        sentence_count=1,
        average_sentence_length=18.0,
        communication_score=85.0
    )


@pytest.fixture
def sample_video_analysis():
    return VideoAnalysis(
        id=1,
        submission_id=1,
        total_frames=900,
        frames_analyzed=30,
        face_visibility_percentage=95.0,
        average_brightness=140.0,
        lighting_quality="good",
        frame_stability_score=92.0,
        presentation_score=88.0
    )


@pytest.fixture
def sample_question():
    return InterviewQuestion(
        id=1,
        question_text="Describe how you would approach a complex problem-solving scenario.",
        category="problem_solving",
        difficulty="medium"
    )


@pytest.fixture
def sample_submission():
    return VideoSubmission(
        id=1,
        user_id=1,
        question_id=1,
        video_filename="test_video.mp4",
        duration=30.0
    )


class TestCheckOllamaConnection:
    @patch('app.services.assessment_service.httpx.Client')
    def test_connection_successful(self, mock_client_class):
        mock_client = MagicMock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_client.get.return_value = mock_response
        mock_client_class.return_value.__enter__.return_value = mock_client
        
        result = check_ollama_connection()
        
        assert result is True
        mock_client.get.assert_called_once()
    
    @patch('app.services.assessment_service.httpx.Client')
    def test_connection_failed_404(self, mock_client_class):
        mock_client = MagicMock()
        mock_response = Mock()
        mock_response.status_code = 404
        mock_client.get.return_value = mock_response
        mock_client_class.return_value.__enter__.return_value = mock_client
        
        result = check_ollama_connection()
        
        assert result is False
    
    @patch('app.services.assessment_service.httpx.Client')
    def test_connection_timeout(self, mock_client_class):
        mock_client = MagicMock()
        mock_client.get.side_effect = Exception("Connection timeout")
        mock_client_class.return_value.__enter__.return_value = mock_client
        
        result = check_ollama_connection()
        
        assert result is False


class TestCallOllama:
    @patch('app.services.assessment_service.httpx.Client')
    def test_successful_ollama_call(self, mock_client_class):
        mock_client = MagicMock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"response": "Test feedback from Ollama"}
        mock_client.post.return_value = mock_response
        mock_client_class.return_value.__enter__.return_value = mock_client
        
        result = call_ollama("Test prompt")
        
        assert result == "Test feedback from Ollama"
        mock_client.post.assert_called_once()
    
    @patch('app.services.assessment_service.httpx.Client')
    def test_ollama_call_timeout(self, mock_client_class):
        mock_client = MagicMock()
        mock_client.post.side_effect = Exception("Timeout")
        mock_client_class.return_value.__enter__.return_value = mock_client
        
        result = call_ollama("Test prompt")
        
        assert result is None
    
    @patch('app.services.assessment_service.httpx.Client')
    def test_ollama_call_invalid_response(self, mock_client_class):
        mock_client = MagicMock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"error": "Model not found"}
        mock_client.post.return_value = mock_response
        mock_client_class.return_value.__enter__.return_value = mock_client
        
        result = call_ollama("Test prompt")
        
        assert result is None


class TestBuildAssessmentPrompt:
    def test_build_complete_prompt(self, sample_question, sample_transcript, 
                                   sample_speech_analysis, sample_video_analysis):
        prompt = build_assessment_prompt(
            sample_question,
            sample_transcript,
            sample_speech_analysis,
            sample_video_analysis
        )
        
        assert "INTERVIEW QUESTION" in prompt
        assert sample_question.question_text in prompt
        assert "CANDIDATE'S ANSWER" in prompt
        assert sample_transcript.full_text in prompt
        assert "SPEECH METRICS" in prompt
        assert "130 words per minute" in prompt
        assert "VIDEO METRICS" in prompt
        assert "95.0%" in prompt
        assert "OVERALL_SUMMARY" in prompt
        assert "ANSWER_QUALITY" in prompt
        assert "COMMUNICATION" in prompt
        assert "PRESENTATION" in prompt


class TestParseLLMResponse:
    def test_parse_complete_response(self):
        llm_text = """
        OVERALL_SUMMARY: The candidate demonstrated strong analytical skills.
        
        ANSWER_QUALITY: Provided a structured and logical approach to problem-solving.
        
        COMMUNICATION: Clear and concise speech with minimal filler words.
        
        PRESENTATION: Maintained good eye contact and professional demeanor.
        
        STRENGTHS:
        - Strong analytical thinking
        - Clear communication
        
        IMPROVEMENTS:
        - Could provide more specific examples
        
        RECOMMENDATIONS:
        - Practice with real-world scenarios
        """
        
        result = parse_llm_response(llm_text)
        
        assert "overall_summary" in result
        assert "analytical skills" in result["overall_summary"]
        assert "answer_quality_feedback" in result
        assert "structured" in result["answer_quality_feedback"]
        assert "communication_feedback" in result
        assert "Clear and concise" in result["communication_feedback"]
        assert "presentation_feedback" in result
        assert "eye contact" in result["presentation_feedback"]
        assert len(result["strengths"]) == 2
        assert "Strong analytical thinking" in result["strengths"]
        assert len(result["improvements"]) == 1
        assert len(result["recommendations"]) == 1
    
    def test_parse_incomplete_response(self):
        llm_text = "OVERALL_SUMMARY: Good performance overall."
        
        result = parse_llm_response(llm_text)
        
        assert result["overall_summary"] == "Good performance overall."
        assert result["answer_quality_feedback"] == "No specific feedback provided."
        assert len(result["strengths"]) == 0
        assert len(result["improvements"]) == 0
    
    def test_parse_empty_response(self):
        result = parse_llm_response("")
        
        assert result["overall_summary"] == "No feedback generated."
        assert result["answer_quality_feedback"] == "No specific feedback provided."
        assert len(result["strengths"]) == 0


class TestCalculateScores:
    def test_calculate_optimal_scores(self, sample_speech_analysis, sample_video_analysis):
        sample_speech_analysis.words_per_minute = 135
        sample_speech_analysis.filler_word_percentage = 2.0
        sample_speech_analysis.vocabulary_complexity = 9.0
        sample_speech_analysis.communication_score = 95.0
        sample_video_analysis.presentation_score = 90.0
        
        scores = calculate_scores(sample_speech_analysis, sample_video_analysis)
        
        assert 90 <= scores["answer_quality_score"] <= 100
        assert scores["communication_score"] == 95.0
        assert scores["presentation_score"] == 90.0
        assert 85 <= scores["overall_score"] <= 100
    
    def test_calculate_low_scores(self, sample_speech_analysis, sample_video_analysis):
        sample_speech_analysis.words_per_minute = 80
        sample_speech_analysis.filler_word_percentage = 15.0
        sample_speech_analysis.vocabulary_complexity = 3.0
        sample_speech_analysis.communication_score = 50.0
        sample_video_analysis.presentation_score = 45.0
        
        scores = calculate_scores(sample_speech_analysis, sample_video_analysis)
        
        assert scores["answer_quality_score"] < 70
        assert scores["communication_score"] == 50.0
        assert scores["presentation_score"] == 45.0
        assert scores["overall_score"] < 65
    
    def test_score_weights(self, sample_speech_analysis, sample_video_analysis):
        sample_speech_analysis.communication_score = 100.0
        sample_video_analysis.presentation_score = 100.0
        
        scores = calculate_scores(sample_speech_analysis, sample_video_analysis)
        
        # Overall should be weighted: answer_quality * 0.5 + communication * 0.3 + presentation * 0.2
        expected_overall = (scores["answer_quality_score"] * 0.5 + 100 * 0.3 + 100 * 0.2)
        assert abs(scores["overall_score"] - expected_overall) < 0.1


class TestGenerateAssessment:
    @patch('app.services.assessment_service.call_ollama')
    @patch('app.services.assessment_service.check_ollama_connection')
    def test_successful_generation(self, mock_check, mock_call, mock_db,
                                   sample_transcript, sample_speech_analysis,
                                   sample_video_analysis, sample_question,
                                   sample_submission):
        mock_check.return_value = True
        mock_call.return_value = """
        OVERALL_SUMMARY: Excellent performance.
        ANSWER_QUALITY: Well-structured response.
        COMMUNICATION: Clear delivery.
        PRESENTATION: Professional appearance.
        STRENGTHS:
        - Strong skills
        IMPROVEMENTS:
        - Add examples
        RECOMMENDATIONS:
        - Practice more
        """
        
        mock_db.query.return_value.filter.return_value.first.side_effect = [
            sample_transcript,
            sample_speech_analysis,
            sample_video_analysis,
            sample_question,
            sample_submission
        ]
        
        def mock_add(obj):
            obj.id = 1
        
        mock_db.add.side_effect = mock_add
        
        assessment_id = generate_assessment(1, 1, 1, 1, mock_db)
        
        assert assessment_id == 1
        mock_check.assert_called_once()
        mock_call.assert_called_once()
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
    
    @patch('app.services.assessment_service.check_ollama_connection')
    def test_ollama_not_available(self, mock_check, mock_db,
                                  sample_transcript, sample_speech_analysis,
                                  sample_video_analysis, sample_question,
                                  sample_submission):
        mock_check.return_value = False
        
        mock_db.query.return_value.filter.return_value.first.side_effect = [
            sample_transcript,
            sample_speech_analysis,
            sample_video_analysis,
            sample_question,
            sample_submission
        ]
        
        assessment_id = generate_assessment(1, 1, 1, 1, mock_db)
        
        assert assessment_id is None
    
    @patch('app.services.assessment_service.call_ollama')
    @patch('app.services.assessment_service.check_ollama_connection')
    def test_missing_transcript(self, mock_check, mock_call, mock_db):
        mock_check.return_value = True
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        assessment_id = generate_assessment(1, 1, 1, 1, mock_db)
        
        assert assessment_id is None
    
    @patch('app.services.assessment_service.call_ollama')
    @patch('app.services.assessment_service.check_ollama_connection')
    def test_ollama_timeout(self, mock_check, mock_call, mock_db,
                           sample_transcript, sample_speech_analysis,
                           sample_video_analysis, sample_question,
                           sample_submission):
        mock_check.return_value = True
        mock_call.return_value = None  # Simulates timeout
        
        mock_db.query.return_value.filter.return_value.first.side_effect = [
            sample_transcript,
            sample_speech_analysis,
            sample_video_analysis,
            sample_question,
            sample_submission
        ]
        
        assessment_id = generate_assessment(1, 1, 1, 1, mock_db)
        
        assert assessment_id is None
    
    @patch('app.services.assessment_service.call_ollama')
    @patch('app.services.assessment_service.check_ollama_connection')
    def test_database_commit_error(self, mock_check, mock_call, mock_db,
                                   sample_transcript, sample_speech_analysis,
                                   sample_video_analysis, sample_question,
                                   sample_submission):
        mock_check.return_value = True
        mock_call.return_value = "OVERALL_SUMMARY: Good job."
        
        mock_db.query.return_value.filter.return_value.first.side_effect = [
            sample_transcript,
            sample_speech_analysis,
            sample_video_analysis,
            sample_question,
            sample_submission
        ]
        
        mock_db.commit.side_effect = Exception("Database error")
        
        assessment_id = generate_assessment(1, 1, 1, 1, mock_db)
        
        assert assessment_id is None
        mock_db.rollback.assert_called_once()
