"""
Video frame analysis results model.
"""
from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class VideoAnalysis(Base):
    """
    Video frame analysis using OpenCV.
    Analyzes visual characteristics like face visibility, orientation, and lighting.
    """
    __tablename__ = "video_analyses"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, ForeignKey("video_submissions.id"), nullable=False, unique=True, index=True)
    
    # Frame analysis metrics
    total_frames_analyzed = Column(Integer, nullable=True)
    frames_with_face = Column(Integer, nullable=True)
    face_visibility_percentage = Column(Float, nullable=True)
    
    # Face detection
    average_face_confidence = Column(Float, nullable=True)
    face_consistently_visible = Column(Boolean, nullable=True)
    
    # Head orientation (approximate)
    orientation_data = Column(JSON, nullable=True)  # Store orientation samples
    
    # Video quality metrics
    average_brightness = Column(Float, nullable=True)
    brightness_consistency = Column(Float, nullable=True)
    lighting_quality = Column(Float, nullable=True)  # 0-1 scale
    
    # Frame stability
    frame_stability_score = Column(Float, nullable=True)  # Measure of camera shake/movement
    
    # Additional observations
    video_quality_score = Column(Float, nullable=True)  # Overall quality 0-1
    observations = Column(JSON, nullable=True)  # Additional observations as JSON
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    submission = relationship("VideoSubmission", back_populates="video_analysis")

    def __repr__(self):
        return f"<VideoAnalysis {self.id}: Submission {self.submission_id}, Face Visibility {self.face_visibility_percentage}%>"
