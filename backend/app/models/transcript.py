"""
Transcript model for speech-to-text results.
"""
from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class Transcript(Base):
    """
    Speech transcription from Whisper.
    Stores the full text transcription and metadata.
    """
    __tablename__ = "transcripts"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, ForeignKey("video_submissions.id"), nullable=False, unique=True, index=True)
    
    # Transcription data
    full_text = Column(Text, nullable=False)
    word_count = Column(Integer, nullable=True)
    
    # Audio metadata
    audio_duration = Column(Float, nullable=True)  # Duration in seconds
    language = Column(Text, default="en")
    
    # Whisper confidence (if available)
    confidence_score = Column(Float, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    submission = relationship("VideoSubmission", back_populates="transcript")

    def __repr__(self):
        return f"<Transcript {self.id}: Submission {self.submission_id}, Words {self.word_count}>"
