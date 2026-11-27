"""
Processing job tracking model.
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class ProcessingJob(Base):
    """
    Background processing job tracker.
    Tracks the progress of video analysis pipeline.
    """
    __tablename__ = "processing_jobs"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, ForeignKey("video_submissions.id"), nullable=False, unique=True, index=True)
    
    # Processing stages
    audio_extracted = Column(DateTime, nullable=True)
    transcription_completed = Column(DateTime, nullable=True)
    speech_analysis_completed = Column(DateTime, nullable=True)
    video_analysis_completed = Column(DateTime, nullable=True)
    ai_evaluation_completed = Column(DateTime, nullable=True)
    report_generated = Column(DateTime, nullable=True)
    
    # Status information
    current_stage = Column(String, default="uploaded")
    error_message = Column(Text, nullable=True)
    
    # Processing metadata
    processing_logs = Column(JSON, nullable=True)  # Store processing logs as JSON
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    submission = relationship("VideoSubmission", back_populates="processing_job")

    def __repr__(self):
        return f"<ProcessingJob {self.id}: Submission {self.submission_id}, Stage {self.current_stage}>"
