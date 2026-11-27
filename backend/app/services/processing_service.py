"""
Video processing service that orchestrates the analysis pipeline.
"""
import asyncio
import logging
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime
from app.models.submission import VideoSubmission, SubmissionStatus
from app.models.processing import ProcessingJob
from app.services.websocket_manager import (
    manager,
    create_processing_update,
    create_processing_complete,
    create_processing_failed
)

logger = logging.getLogger(__name__)


class ProcessingService:
    """
    Orchestrates the video analysis pipeline.
    
    Pipeline stages:
    1. Extract audio from video
    2. Transcribe audio with Whisper
    3. Analyze speech patterns with spaCy
    4. Analyze video frames with OpenCV
    5. Generate assessment with Ollama
    6. Create final report
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    async def process_submission(self, submission_id: int) -> bool:
        """
        Process a video submission through the complete analysis pipeline.
        
        Args:
            submission_id: ID of the submission to process
            
        Returns:
            True if processing succeeded, False otherwise
        """
        try:
            # Get submission and processing job
            submission = self.db.query(VideoSubmission).filter(
                VideoSubmission.id == submission_id
            ).first()
            
            if not submission:
                logger.error(f"Submission {submission_id} not found")
                return False
            
            processing_job = self.db.query(ProcessingJob).filter(
                ProcessingJob.submission_id == submission_id
            ).first()
            
            if not processing_job:
                logger.error(f"Processing job for submission {submission_id} not found")
                return False
            
            # Update submission status
            submission.status = SubmissionStatus.PROCESSING
            submission.processing_started_at = datetime.utcnow()
            self.db.commit()
            
            logger.info(f"Starting processing for submission {submission_id}")
            
            # Stage 1: Extract audio
            await self._update_stage(processing_job, "extracting_audio")
            audio_path = await self._extract_audio(submission)
            if not audio_path:
                raise Exception("Audio extraction failed")
            
            processing_job.audio_extracted = datetime.utcnow()
            self.db.commit()
            
            # Stage 2: Transcribe audio
            await self._update_stage(processing_job, "transcribing")
            transcript_id = await self._transcribe_audio(submission, audio_path)
            if not transcript_id:
                raise Exception("Transcription failed")
            
            processing_job.transcription_completed = datetime.utcnow()
            self.db.commit()
            
            # Stage 3: Analyze speech
            await self._update_stage(processing_job, "analyzing_speech")
            speech_analysis_id = await self._analyze_speech(submission, transcript_id)
            if not speech_analysis_id:
                raise Exception("Speech analysis failed")
            
            processing_job.speech_analysis_completed = datetime.utcnow()
            self.db.commit()
            
            # Stage 4: Analyze video
            await self._update_stage(processing_job, "analyzing_video")
            video_analysis_id = await self._analyze_video(submission)
            if not video_analysis_id:
                raise Exception("Video analysis failed")
            
            processing_job.video_analysis_completed = datetime.utcnow()
            self.db.commit()
            
            # Stage 5: Generate AI assessment
            await self._update_stage(processing_job, "generating_assessment")
            assessment_id = await self._generate_assessment(
                submission, transcript_id, speech_analysis_id, video_analysis_id
            )
            if not assessment_id:
                raise Exception("Assessment generation failed")
            
            processing_job.ai_evaluation_completed = datetime.utcnow()
            self.db.commit()
            
            # Stage 6: Finalize
            await self._update_stage(processing_job, "completed")
            processing_job.report_generated = datetime.utcnow()
            submission.status = SubmissionStatus.COMPLETED
            submission.processing_completed_at = datetime.utcnow()
            self.db.commit()
            
            # Send completion notification
            complete_message = create_processing_complete(
                submission_id=submission.id,
                assessment_id=assessment_id
            )
            await manager.broadcast_to_submission_watchers(complete_message, submission.id)
            await manager.broadcast_to_user(complete_message, submission.user_id)
            
            logger.info(f"Processing completed for submission {submission_id}")
            return True
            
        except Exception as e:
            logger.error(f"Processing failed for submission {submission_id}: {str(e)}")
            
            # Mark as failed
            if submission:
                submission.status = SubmissionStatus.FAILED
                self.db.commit()
            
            if processing_job:
                processing_job.current_stage = "failed"
                processing_job.error_message = str(e)
                self.db.commit()
            
            # Send failure notification
            if submission:
                fail_message = create_processing_failed(
                    submission_id=submission.id,
                    error=str(e)
                )
                await manager.broadcast_to_submission_watchers(fail_message, submission.id)
                await manager.broadcast_to_user(fail_message, submission.user_id)
            
            return False
    
    async def _update_stage(self, processing_job: ProcessingJob, stage: str):
        """
        Update the current processing stage and notify via WebSocket.
        """
        processing_job.current_stage = stage
        processing_job.updated_at = datetime.utcnow()
        self.db.commit()
        logger.info(f"Processing stage: {stage}")
        
        # Calculate progress percentage based on stage
        stage_progress = {
            "extracting_audio": 15,
            "transcribing": 30,
            "analyzing_speech": 50,
            "analyzing_video": 70,
            "generating_assessment": 85,
            "completed": 100,
            "failed": 0
        }
        
        progress = stage_progress.get(stage, 0)
        
        # Send WebSocket notification
        message = create_processing_update(
            submission_id=processing_job.submission_id,
            stage=stage,
            progress=progress,
            message=f"Processing: {stage.replace('_', ' ').title()}"
        )
        
        # Broadcast to submission watchers
        await manager.broadcast_to_submission_watchers(
            message,
            processing_job.submission_id
        )
        
        # Also broadcast to the user who owns this submission
        submission = self.db.query(VideoSubmission).filter(
            VideoSubmission.id == processing_job.submission_id
        ).first()
        
        if submission:
            await manager.broadcast_to_user(message, submission.user_id)
    
    async def _extract_audio(self, submission: VideoSubmission) -> Optional[str]:
        """
        Extract audio from video file using FFmpeg.
        Returns path to extracted audio file.
        """
        from app.services.audio_service import extract_audio_from_video
        return await extract_audio_from_video(submission.video_path)
    
    async def _transcribe_audio(self, submission: VideoSubmission, audio_path: str) -> Optional[int]:
        """
        Transcribe audio using Whisper.
        Returns transcript ID.
        """
        from app.services.whisper_service import transcribe_audio
        return await transcribe_audio(submission.id, audio_path, self.db)
    
    async def _analyze_speech(self, submission: VideoSubmission, transcript_id: int) -> Optional[int]:
        """
        Analyze speech patterns using spaCy.
        Returns speech analysis ID.
        """
        from app.services.speech_service import analyze_speech
        return await analyze_speech(submission.id, transcript_id, self.db)
    
    async def _analyze_video(self, submission: VideoSubmission) -> Optional[int]:
        """
        Analyze video frames using OpenCV.
        Returns video analysis ID.
        """
        from app.services.video_service import analyze_video_frames
        return await analyze_video_frames(submission.id, submission.video_path, self.db)
    
    async def _generate_assessment(
        self,
        submission: VideoSubmission,
        transcript_id: int,
        speech_analysis_id: int,
        video_analysis_id: int
    ) -> Optional[int]:
        """
        Generate comprehensive assessment using Ollama.
        Returns assessment report ID.
        """
        from app.services.assessment_service import generate_assessment
        return await generate_assessment(
            submission.id,
            transcript_id,
            speech_analysis_id,
            video_analysis_id,
            self.db
        )


async def start_background_processing(submission_id: int, db: Session):
    """
    Start background processing for a submission.
    This function can be called from the upload endpoint.
    """
    service = ProcessingService(db)
    await service.process_submission(submission_id)
