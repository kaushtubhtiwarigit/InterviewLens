"""
Interview question model.
"""
from sqlalchemy import Column, Integer, String, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base


class QuestionCategory(enum.Enum):
    """Categories for interview questions."""
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    SITUATIONAL = "situational"
    GENERAL = "general"


class QuestionDifficulty(enum.Enum):
    """Difficulty levels for interview questions."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class InterviewQuestion(Base):
    """
    Predefined interview questions.
    Questions are categorized and have difficulty levels.
    """
    __tablename__ = "interview_questions"

    id = Column(Integer, primary_key=True, index=True)
    question_text = Column(Text, nullable=False)
    category = Column(SQLEnum(QuestionCategory), nullable=False, index=True)
    difficulty = Column(SQLEnum(QuestionDifficulty), nullable=False, index=True)
    description = Column(Text, nullable=True)  # Additional context or hints
    expected_duration = Column(Integer, default=120)  # Expected answer duration in seconds
    
    # Relationships
    submissions = relationship("VideoSubmission", back_populates="question")

    def __repr__(self):
        return f"<InterviewQuestion {self.id}: {self.category.value} - {self.difficulty.value}>"
