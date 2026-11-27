"""
Pydantic schemas for video submission requests and responses.
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from app.models.submission import SubmissionStatus


class VideoSubmissionCreate(BaseModel):
    """
    Schema for creating a video submission (used internally after upload).
    """
    question_id: int = Field(..., description="ID of the interview question")


class VideoSubmissionResponse(BaseModel):
    """
    Schema for video submission response.
    """
    id: int
    user_id: int
    question_id: int
    video_filename: str
    video_duration: Optional[int]
    file_size: Optional[int]
    status: SubmissionStatus
    submitted_at: datetime
    processing_started_at: Optional[datetime]
    processing_completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class VideoSubmissionListResponse(BaseModel):
    """
    Schema for simplified submission list response.
    """
    id: int
    question_id: int
    status: SubmissionStatus
    submitted_at: datetime
    video_duration: Optional[int]
    
    class Config:
        from_attributes = True


class UploadResponse(BaseModel):
    """
    Schema for video upload response.
    """
    submission_id: int
    message: str
    status: str
