"""
Interview questions API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.question import InterviewQuestion, QuestionCategory, QuestionDifficulty
from app.schemas.question import InterviewQuestionResponse, InterviewQuestionCreate

router = APIRouter(prefix="/questions", tags=["Interview Questions"])


@router.get("/", response_model=List[InterviewQuestionResponse])
def get_questions(
    category: Optional[QuestionCategory] = Query(None, description="Filter by category"),
    difficulty: Optional[QuestionDifficulty] = Query(None, description="Filter by difficulty"),
    limit: int = Query(20, ge=1, le=100, description="Number of questions to return"),
    offset: int = Query(0, ge=0, description="Number of questions to skip"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a list of interview questions with optional filtering.
    
    - **category**: Filter by question category (technical, behavioral, situational, general)
    - **difficulty**: Filter by difficulty level (easy, medium, hard)
    - **limit**: Maximum number of questions to return (default: 20, max: 100)
    - **offset**: Number of questions to skip for pagination (default: 0)
    
    Returns a list of interview questions matching the criteria.
    """
    query = db.query(InterviewQuestion)
    
    # Apply filters if provided
    if category:
        query = query.filter(InterviewQuestion.category == category)
    
    if difficulty:
        query = query.filter(InterviewQuestion.difficulty == difficulty)
    
    # Apply pagination
    questions = query.offset(offset).limit(limit).all()
    
    return questions


@router.get("/categories", response_model=List[str])
def get_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all available question categories.
    
    Returns a list of category names that can be used for filtering.
    """
    return [category.value for category in QuestionCategory]


@router.get("/difficulties", response_model=List[str])
def get_difficulties(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all available difficulty levels.
    
    Returns a list of difficulty levels that can be used for filtering.
    """
    return [difficulty.value for difficulty in QuestionDifficulty]


@router.get("/stats")
def get_question_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get statistics about available questions.
    
    Returns counts of questions by category and difficulty.
    """
    total_questions = db.query(InterviewQuestion).count()
    
    # Count by category
    category_counts = {}
    for category in QuestionCategory:
        count = db.query(InterviewQuestion).filter(
            InterviewQuestion.category == category
        ).count()
        category_counts[category.value] = count
    
    # Count by difficulty
    difficulty_counts = {}
    for difficulty in QuestionDifficulty:
        count = db.query(InterviewQuestion).filter(
            InterviewQuestion.difficulty == difficulty
        ).count()
        difficulty_counts[difficulty.value] = count
    
    return {
        "total": total_questions,
        "by_category": category_counts,
        "by_difficulty": difficulty_counts
    }


@router.get("/{question_id}", response_model=InterviewQuestionResponse)
def get_question_by_id(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific interview question by ID.
    
    - **question_id**: The unique identifier of the question
    
    Returns the full details of the requested question.
    """
    question = db.query(InterviewQuestion).filter(
        InterviewQuestion.id == question_id
    ).first()
    
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question with ID {question_id} not found"
        )
    
    return question


@router.get("/random/one", response_model=InterviewQuestionResponse)
def get_random_question(
    category: Optional[QuestionCategory] = Query(None, description="Filter by category"),
    difficulty: Optional[QuestionDifficulty] = Query(None, description="Filter by difficulty"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a random interview question with optional filtering.
    
    - **category**: Optional category filter
    - **difficulty**: Optional difficulty filter
    
    Returns a randomly selected question matching the criteria.
    Useful for practice sessions or quick interviews.
    """
    from sqlalchemy.sql import func
    
    query = db.query(InterviewQuestion)
    
    # Apply filters if provided
    if category:
        query = query.filter(InterviewQuestion.category == category)
    
    if difficulty:
        query = query.filter(InterviewQuestion.difficulty == difficulty)
    
    # Get random question
    question = query.order_by(func.random()).first()
    
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No questions found matching the specified criteria"
        )
    
    return question


@router.post("/", response_model=InterviewQuestionResponse, status_code=status.HTTP_201_CREATED)
def create_question(
    question_data: InterviewQuestionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new interview question.
    
    This endpoint allows users to add custom questions.
    In a production system, this might be restricted to admin users only.
    """
    new_question = InterviewQuestion(
        question_text=question_data.question_text,
        category=question_data.category,
        difficulty=question_data.difficulty,
        description=question_data.description,
        expected_duration=question_data.expected_duration
    )
    
    db.add(new_question)
    db.commit()
    db.refresh(new_question)
    
    return new_question
