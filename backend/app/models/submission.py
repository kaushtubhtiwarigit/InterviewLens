"""
Video submission model.
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base


class SubmissionStatus(enum.Enum):
    """Processing status for video submissions."""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoSubmission(Base):
    """
    Video submission record.
    Tracks uploaded videos and their processing status.
    """
    __tablename__ = "video_submissions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("interview_questions.id"), nullable=False, index=True)
    
    # File information
    video_filename = Column(String, nullable=False)
    video_path = Column(String, nullable=False)
    video_duration = Column(Integer, nullable=True)  # Duration in seconds
    file_size = Column(Integer, nullable=True)  # File size in bytes
    
    # Status tracking
    status = Column(SQLEnum(SubmissionStatus), default=SubmissionStatus.UPLOADED, index=True)
    
    # Timestamps
    submitted_at = Column(DateTime, default=datetime.utcnow, index=True)
    processing_started_at = Column(DateTime, nullable=True)
    processing_completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="submissions")
    question = relationship("InterviewQuestion", back_populates="submissions")
    processing_job = relationship("ProcessingJob", back_populates="submission", uselist=False)
    transcript = relationship("Transcript", back_populates="submission", uselist=False)
    speech_analysis = relationship("SpeechAnalysis", back_populates="submission", uselist=False)
    video_analysis = relationship("VideoAnalysis", back_populates="submission", uselist=False)
    assessment_report = relationship("AssessmentReport", back_populates="submission", uselist=False)

    def __repr__(self):
        return f"<VideoSubmission {self.id}: User {self.user_id}, Status {self.status.value}>"
