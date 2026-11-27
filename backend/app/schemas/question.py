"""
Pydantic schemas for interview question requests and responses.
"""
from pydantic import BaseModel, Field
from typing import Optional
from app.models.question import QuestionCategory, QuestionDifficulty


class InterviewQuestionResponse(BaseModel):
    """
    Schema for interview question response.
    """
    id: int
    question_text: str
    category: QuestionCategory
    difficulty: QuestionDifficulty
    description: Optional[str]
    expected_duration: int
    
    class Config:
        from_attributes = True  # Enables ORM mode for SQLAlchemy models


class QuestionFilterParams(BaseModel):
    """
    Schema for filtering questions.
    """
    category: Optional[QuestionCategory] = None
    difficulty: Optional[QuestionDifficulty] = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class InterviewQuestionCreate(BaseModel):
    """
    Schema for creating a new interview question (admin use).
    """
    question_text: str = Field(..., min_length=10, max_length=1000)
    category: QuestionCategory
    difficulty: QuestionDifficulty
    description: Optional[str] = Field(None, max_length=500)
    expected_duration: int = Field(default=120, ge=30, le=600)
