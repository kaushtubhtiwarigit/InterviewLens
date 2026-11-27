"""
Speech and NLP analysis results model.
"""
from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class SpeechAnalysis(Base):
    """
    Speech pattern and NLP analysis results.
    Contains metrics about speaking speed, filler words, pauses, etc.
    """
    __tablename__ = "speech_analyses"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, ForeignKey("video_submissions.id"), nullable=False, unique=True, index=True)
    
    # Speaking metrics
    words_per_minute = Column(Float, nullable=True)
    total_speaking_time = Column(Float, nullable=True)  # In seconds
    
    # Filler words and pauses
    filler_word_count = Column(Integer, default=0)
    filler_words_list = Column(JSON, nullable=True)  # Store as JSON array
    total_pause_duration = Column(Float, default=0.0)  # In seconds
    pause_count = Column(Integer, default=0)
    longest_pause = Column(Float, default=0.0)  # In seconds
    
    # Sentence and vocabulary analysis
    sentence_count = Column(Integer, nullable=True)
    average_sentence_length = Column(Float, nullable=True)  # In words
    unique_word_count = Column(Integer, nullable=True)
    vocabulary_complexity = Column(Float, nullable=True)  # Ratio of unique to total words
    
    # Repeated phrases
    repeated_phrases = Column(JSON, nullable=True)  # Store frequently repeated phrases
    
    # NLP insights
    key_topics = Column(JSON, nullable=True)  # Main topics identified by spaCy
    named_entities = Column(JSON, nullable=True)  # Named entities found
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    submission = relationship("VideoSubmission", back_populates="speech_analysis")

    def __repr__(self):
        return f"<SpeechAnalysis {self.id}: Submission {self.submission_id}, WPM {self.words_per_minute}>"
