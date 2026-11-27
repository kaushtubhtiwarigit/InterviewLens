"""
Tests for video processing pipeline.
"""
import pytest
from unittest.mock import patch, AsyncMock
from app.services.processing_service import ProcessingService
from app.services.audio_service import extract_audio_from_video
from app.services.task_manager import start_processing, is_processing, get_active_tasks_count
from app.models.submission import VideoSubmission, SubmissionStatus
from app.models.processing import ProcessingJob
from app.models.question import InterviewQuestion, QuestionCategory, QuestionDifficulty


def create_test_submission(db_session):
    """
    Helper to create a test submission with processing job.
    """
    # Create question
    question = InterviewQuestion(
        question_text="Test question",
        category=QuestionCategory.TECHNICAL,
        difficulty=QuestionDifficulty.EASY,
        expected_duration=60
    )
    db_session.add(question)
    db_session.commit()
    
    # Create submission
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
    
    # Create processing job
    job = ProcessingJob(
        submission_id=submission.id,
        current_stage="uploaded"
    )
    db_session.add(job)
    db_session.commit()
    
    return submission


@pytest.mark.asyncio
async def test_processing_service_initialization(db_session):
    """
    Test that ProcessingService initializes correctly.
    """
    service = ProcessingService(db_session)
    assert service.db == db_session


@pytest.mark.asyncio
async def test_process_submission_missing_submission(db_session):
    """
    Test processing fails gracefully for non-existent submission.
    """
    service = ProcessingService(db_session)
    result = await service.process_submission(999)
    assert result is False


@pytest.mark.asyncio
async def test_process_submission_updates_status(db_session):
    """
    Test that processing updates submission status.
    """
    submission = create_test_submission(db_session)
    service = ProcessingService(db_session)
    
    # Mock all processing stages to return success
    with patch('app.services.processing_service.ProcessingService._extract_audio', 
               new_callable=AsyncMock, return_value="/tmp/audio.wav"):
        with patch('app.services.processing_service.ProcessingService._transcribe_audio',
                   new_callable=AsyncMock, return_value=1):
            with patch('app.services.processing_service.ProcessingService._analyze_speech',
                       new_callable=AsyncMock, return_value=1):
                with patch('app.services.processing_service.ProcessingService._analyze_video',
                           new_callable=AsyncMock, return_value=1):
                    with patch('app.services.processing_service.ProcessingService._generate_assessment',
                               new_callable=AsyncMock, return_value=1):
                        
                        result = await service.process_submission(submission.id)
                        
                        assert result is True
                        
                        # Refresh submission from database
                        db_session.refresh(submission)
                        assert submission.status == SubmissionStatus.COMPLETED
                        assert submission.processing_started_at is not None
                        assert submission.processing_completed_at is not None


@pytest.mark.asyncio
async def test_process_submission_handles_failure(db_session):
    """
    Test that processing handles failures and marks submission as failed.
    """
    submission = create_test_submission(db_session)
    service = ProcessingService(db_session)
    
    # Mock audio extraction to fail
    with patch('app.services.processing_service.ProcessingService._extract_audio',
               new_callable=AsyncMock, return_value=None):
        
        result = await service.process_submission(submission.id)
        
        assert result is False
        
        # Refresh submission from database
        db_session.refresh(submission)
        assert submission.status == SubmissionStatus.FAILED


@pytest.mark.asyncio
async def test_processing_job_stage_updates(db_session):
    """
    Test that processing job stages are updated correctly.
    """
    submission = create_test_submission(db_session)
    service = ProcessingService(db_session)
    
    job = db_session.query(ProcessingJob).filter(
        ProcessingJob.submission_id == submission.id
    ).first()
    
    # Mock all processing stages
    with patch('app.services.processing_service.ProcessingService._extract_audio',
               new_callable=AsyncMock, return_value="/tmp/audio.wav"):
        with patch('app.services.processing_service.ProcessingService._transcribe_audio',
                   new_callable=AsyncMock, return_value=1):
            with patch('app.services.processing_service.ProcessingService._analyze_speech',
                       new_callable=AsyncMock, return_value=1):
                with patch('app.services.processing_service.ProcessingService._analyze_video',
                           new_callable=AsyncMock, return_value=1):
                    with patch('app.services.processing_service.ProcessingService._generate_assessment',
                               new_callable=AsyncMock, return_value=1):
                        
                        await service.process_submission(submission.id)
                        
                        # Refresh job from database
                        db_session.refresh(job)
                        
                        assert job.audio_extracted is not None
                        assert job.transcription_completed is not None
                        assert job.speech_analysis_completed is not None
                        assert job.video_analysis_completed is not None
                        assert job.ai_evaluation_completed is not None
                        assert job.report_generated is not None
                        assert job.current_stage == "completed"


def test_task_manager_start_processing(db_session):
    """
    Test that task manager can start processing.
    """
    submission = create_test_submission(db_session)
    
    # Note: We can't fully test async task creation in sync test
    # But we can verify the function doesn't raise errors
    try:
        start_processing(submission.id)
        # If we get here, function executed without errors
        assert True
    except Exception as e:
        pytest.fail(f"start_processing raised exception: {e}")


def test_task_manager_active_tasks_count():
    """
    Test getting active tasks count.
    """
    count = get_active_tasks_count()
    assert isinstance(count, int)
    assert count >= 0


@pytest.mark.asyncio
async def test_audio_extraction_command():
    """
    Test that audio extraction creates proper FFmpeg command.
    """
    # We can't test actual FFmpeg execution without it installed
    # But we can verify the function structure
    with patch('asyncio.create_subprocess_exec') as mock_subprocess:
        # Mock successful FFmpeg execution
        mock_process = AsyncMock()
        mock_process.returncode = 0
        mock_process.communicate = AsyncMock(return_value=(b'', b''))
        mock_subprocess.return_value = mock_process
        
        result = await extract_audio_from_video("/tmp/test.mp4")
        
        # Verify function was called
        assert mock_subprocess.called
        # Verify FFmpeg command structure
        args = mock_subprocess.call_args[0]
        assert args[0] == "ffmpeg"
        assert "/tmp/test.mp4" in args
