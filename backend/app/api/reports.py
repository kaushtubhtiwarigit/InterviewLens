"""
API endpoints for assessment reports and interview history.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.assessment import AssessmentReport
from app.models.submission import VideoSubmission
from app.models.question import InterviewQuestion
from app.models.transcript import Transcript
from app.models.speech_analysis import SpeechAnalysis
from app.models.video_analysis import VideoAnalysis
from app.schemas.assessment import (
    AssessmentReportResponse,
    AssessmentWithSubmissionResponse,
    AssessmentSummary,
    DetailedMetrics,
    AssessmentWithMetrics,
    HistoryFilters,
    UserStatistics,
    ComparisonResponse
)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/{assessment_id}", response_model=AssessmentReportResponse)
def get_assessment_report(
    assessment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific assessment report by ID.
    
    Returns:
    - Full assessment report with scores and feedback
    
    Raises:
    - 404: Assessment not found
    - 403: Assessment belongs to another user
    """
    assessment = db.query(AssessmentReport).filter(
        AssessmentReport.id == assessment_id
    ).first()
    
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment report not found"
        )
    
    # Check ownership
    submission = db.query(VideoSubmission).filter(
        VideoSubmission.id == assessment.submission_id
    ).first()
    
    if not submission or submission.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this assessment"
        )
    
    return assessment


@router.get("/{assessment_id}/detailed", response_model=AssessmentWithMetrics)
def get_detailed_assessment(
    assessment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get assessment report with all underlying metrics.
    
    Includes:
    - Complete assessment feedback
    - Transcript metrics
    - Speech analysis details
    - Video analysis details
    - Question information
    
    Raises:
    - 404: Assessment or related data not found
    - 403: Access denied
    """
    assessment = db.query(AssessmentReport).filter(
        AssessmentReport.id == assessment_id
    ).first()
    
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment report not found"
        )
    
    # Get submission and check ownership
    submission = db.query(VideoSubmission).filter(
        VideoSubmission.id == assessment.submission_id
    ).first()
    
    if not submission or submission.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Get question
    question = db.query(InterviewQuestion).filter(
        InterviewQuestion.id == submission.question_id
    ).first()
    
    # Get transcript
    transcript = db.query(Transcript).filter(
        Transcript.submission_id == submission.id
    ).first()
    
    # Get speech analysis
    speech = db.query(SpeechAnalysis).filter(
        SpeechAnalysis.submission_id == submission.id
    ).first()
    
    # Get video analysis
    video = db.query(VideoAnalysis).filter(
        VideoAnalysis.submission_id == submission.id
    ).first()
    
    if not all([transcript, speech, video, question]):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complete analysis data not found"
        )
    
    # Build metrics object
    metrics = DetailedMetrics(
        transcript_language=transcript.language,
        transcript_duration=transcript.duration,
        transcript_word_count=transcript.word_count,
        words_per_minute=speech.words_per_minute,
        filler_word_count=speech.filler_word_count,
        filler_word_percentage=speech.filler_word_percentage,
        unique_word_count=speech.unique_word_count,
        vocabulary_complexity=speech.vocabulary_complexity,
        sentence_count=speech.sentence_count,
        average_sentence_length=speech.average_sentence_length,
        total_frames=video.total_frames,
        frames_analyzed=video.frames_analyzed,
        face_visibility_percentage=video.face_visibility_percentage,
        average_brightness=video.average_brightness,
        lighting_quality=video.lighting_quality,
        frame_stability_score=video.frame_stability_score,
        named_entities=speech.named_entities or [],
        key_topics=speech.key_topics or []
    )
    
    return AssessmentWithMetrics(
        assessment=AssessmentReportResponse.model_validate(assessment),
        metrics=metrics,
        submission_id=submission.id,
        question_text=question.question_text,
        question_category=question.category,
        question_difficulty=question.difficulty
    )


@router.get("/submission/{submission_id}", response_model=AssessmentReportResponse)
def get_assessment_by_submission(
    submission_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get assessment report for a specific submission.
    
    Useful for retrieving the report immediately after processing completes.
    
    Raises:
    - 404: Submission or assessment not found
    - 403: Access denied
    """
    submission = db.query(VideoSubmission).filter(
        VideoSubmission.id == submission_id,
        VideoSubmission.user_id == current_user.id
    ).first()
    
    if not submission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found"
        )
    
    assessment = db.query(AssessmentReport).filter(
        AssessmentReport.submission_id == submission_id
    ).first()
    
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment not yet generated"
        )
    
    return assessment


@router.get("/history/list", response_model=List[AssessmentSummary])
def get_assessment_history(
    category: Optional[str] = None,
    difficulty: Optional[str] = None,
    min_score: Optional[float] = Query(None, ge=0, le=100),
    max_score: Optional[float] = Query(None, ge=0, le=100),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get paginated assessment history with filters.
    
    Query Parameters:
    - category: Filter by question category
    - difficulty: Filter by question difficulty
    - min_score: Minimum overall score (0-100)
    - max_score: Maximum overall score (0-100)
    - start_date: Filter assessments after this date
    - end_date: Filter assessments before this date
    - limit: Number of results (1-100, default 50)
    - offset: Pagination offset
    
    Returns:
    - List of assessment summaries sorted by date (newest first)
    """
    query = db.query(
        AssessmentReport,
        InterviewQuestion.question_text,
        InterviewQuestion.category
    ).join(
        VideoSubmission,
        AssessmentReport.submission_id == VideoSubmission.id
    ).join(
        InterviewQuestion,
        VideoSubmission.question_id == InterviewQuestion.id
    ).filter(
        VideoSubmission.user_id == current_user.id
    )
    
    # Apply filters
    if category:
        query = query.filter(InterviewQuestion.category == category)
    
    if difficulty:
        query = query.filter(InterviewQuestion.difficulty == difficulty)
    
    if min_score is not None:
        query = query.filter(AssessmentReport.overall_score >= min_score)
    
    if max_score is not None:
        query = query.filter(AssessmentReport.overall_score <= max_score)
    
    if start_date:
        query = query.filter(AssessmentReport.generated_at >= start_date)
    
    if end_date:
        query = query.filter(AssessmentReport.generated_at <= end_date)
    
    # Order and paginate
    query = query.order_by(desc(AssessmentReport.generated_at))
    results = query.limit(limit).offset(offset).all()
    
    # Build response
    summaries = []
    for assessment, question_text, question_category in results:
        summaries.append(AssessmentSummary(
            id=assessment.id,
            submission_id=assessment.submission_id,
            overall_score=assessment.overall_score,
            answer_quality_score=assessment.answer_quality_score,
            communication_score=assessment.communication_score,
            presentation_score=assessment.presentation_score,
            generated_at=assessment.generated_at,
            question_text=question_text,
            question_category=question_category
        ))
    
    return summaries


@router.get("/statistics/summary", response_model=UserStatistics)
def get_user_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get comprehensive user performance statistics.
    
    Returns:
    - Total submissions and assessments
    - Average scores across all dimensions
    - Recent score trends
    - Category and difficulty breakdowns
    - Best performing category
    """
    # Get all user submissions
    total_submissions = db.query(func.count(VideoSubmission.id)).filter(
        VideoSubmission.user_id == current_user.id
    ).scalar()
    
    # Get all assessments
    assessments = db.query(AssessmentReport).join(
        VideoSubmission,
        AssessmentReport.submission_id == VideoSubmission.id
    ).filter(
        VideoSubmission.user_id == current_user.id
    ).all()
    
    total_assessments = len(assessments)
    
    if total_assessments == 0:
        return UserStatistics(
            total_submissions=total_submissions,
            total_assessments=0,
            average_overall_score=0.0,
            average_answer_quality=0.0,
            average_communication=0.0,
            average_presentation=0.0,
            recent_scores=[],
            categories_attempted={},
            best_category=None,
            best_category_score=None,
            difficulties_attempted={},
            first_assessment_date=None,
            last_assessment_date=None
        )
    
    # Calculate average scores
    avg_overall = sum(a.overall_score for a in assessments) / total_assessments
    avg_answer = sum(a.answer_quality_score for a in assessments) / total_assessments
    avg_comm = sum(a.communication_score for a in assessments) / total_assessments
    avg_pres = sum(a.presentation_score for a in assessments) / total_assessments
    
    # Recent scores (last 10)
    recent = sorted(assessments, key=lambda a: a.generated_at, reverse=True)[:10]
    recent_scores = [a.overall_score for a in recent]
    
    # Category breakdown
    category_data = db.query(
        InterviewQuestion.category,
        func.count(AssessmentReport.id).label('count'),
        func.avg(AssessmentReport.overall_score).label('avg_score')
    ).join(
        VideoSubmission,
        AssessmentReport.submission_id == VideoSubmission.id
    ).join(
        InterviewQuestion,
        VideoSubmission.question_id == InterviewQuestion.id
    ).filter(
        VideoSubmission.user_id == current_user.id
    ).group_by(
        InterviewQuestion.category
    ).all()
    
    categories_attempted = {cat: count for cat, count, _ in category_data}
    
    # Best category
    best_category = None
    best_category_score = None
    if category_data:
        best = max(category_data, key=lambda x: x.avg_score)
        best_category = best.category
        best_category_score = float(best.avg_score)
    
    # Difficulty breakdown
    difficulty_data = db.query(
        InterviewQuestion.difficulty,
        func.count(AssessmentReport.id).label('count')
    ).join(
        VideoSubmission,
        AssessmentReport.submission_id == VideoSubmission.id
    ).join(
        InterviewQuestion,
        VideoSubmission.question_id == InterviewQuestion.id
    ).filter(
        VideoSubmission.user_id == current_user.id
    ).group_by(
        InterviewQuestion.difficulty
    ).all()
    
    difficulties_attempted = {diff: count for diff, count in difficulty_data}
    
    # Date range
    first_date = min(a.generated_at for a in assessments)
    last_date = max(a.generated_at for a in assessments)
    
    return UserStatistics(
        total_submissions=total_submissions,
        total_assessments=total_assessments,
        average_overall_score=round(avg_overall, 2),
        average_answer_quality=round(avg_answer, 2),
        average_communication=round(avg_comm, 2),
        average_presentation=round(avg_pres, 2),
        recent_scores=recent_scores,
        categories_attempted=categories_attempted,
        best_category=best_category,
        best_category_score=round(best_category_score, 2) if best_category_score else None,
        difficulties_attempted=difficulties_attempted,
        first_assessment_date=first_date,
        last_assessment_date=last_date
    )


@router.get("/compare/{assessment_id1}/{assessment_id2}", response_model=ComparisonResponse)
def compare_assessments(
    assessment_id1: int,
    assessment_id2: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Compare two assessment reports to track improvement.
    
    Returns:
    - Score differences across all dimensions
    - Metric differences (WPM, filler words, vocabulary)
    - Identified improvements and declines
    - Recommendations based on comparison
    
    Raises:
    - 404: One or both assessments not found
    - 403: Access denied
    """
    # Get both assessments
    assessment1 = db.query(AssessmentReport).filter(
        AssessmentReport.id == assessment_id1
    ).first()
    
    assessment2 = db.query(AssessmentReport).filter(
        AssessmentReport.id == assessment_id2
    ).first()
    
    if not assessment1 or not assessment2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both assessments not found"
        )
    
    # Check ownership for both
    submission1 = db.query(VideoSubmission).filter(
        VideoSubmission.id == assessment1.submission_id
    ).first()
    
    submission2 = db.query(VideoSubmission).filter(
        VideoSubmission.id == assessment2.submission_id
    ).first()
    
    if not submission1 or not submission2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submissions not found"
        )
    
    if submission1.user_id != current_user.id or submission2.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Get speech analyses
    speech1 = db.query(SpeechAnalysis).filter(
        SpeechAnalysis.submission_id == submission1.id
    ).first()
    
    speech2 = db.query(SpeechAnalysis).filter(
        SpeechAnalysis.submission_id == submission2.id
    ).first()
    
    if not speech1 or not speech2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Speech analysis data not found"
        )
    
    # Calculate differences (assessment2 - assessment1)
    overall_diff = assessment2.overall_score - assessment1.overall_score
    answer_diff = assessment2.answer_quality_score - assessment1.answer_quality_score
    comm_diff = assessment2.communication_score - assessment1.communication_score
    pres_diff = assessment2.presentation_score - assessment1.presentation_score
    
    wpm_diff = speech2.words_per_minute - speech1.words_per_minute
    filler_diff = speech2.filler_word_percentage - speech1.filler_word_percentage
    vocab_diff = speech2.vocabulary_complexity - speech1.vocabulary_complexity
    
    # Identify improvements and declines
    improved_areas = []
    declined_areas = []
    
    if answer_diff > 2:
        improved_areas.append(f"Answer quality improved by {answer_diff:.1f} points")
    elif answer_diff < -2:
        declined_areas.append(f"Answer quality declined by {abs(answer_diff):.1f} points")
    
    if comm_diff > 2:
        improved_areas.append(f"Communication improved by {comm_diff:.1f} points")
    elif comm_diff < -2:
        declined_areas.append(f"Communication declined by {abs(comm_diff):.1f} points")
    
    if pres_diff > 2:
        improved_areas.append(f"Presentation improved by {pres_diff:.1f} points")
    elif pres_diff < -2:
        declined_areas.append(f"Presentation declined by {abs(pres_diff):.1f} points")
    
    if filler_diff < -1:
        improved_areas.append(f"Reduced filler words by {abs(filler_diff):.1f}%")
    elif filler_diff > 1:
        declined_areas.append(f"Increased filler words by {filler_diff:.1f}%")
    
    if vocab_diff > 0.5:
        improved_areas.append(f"Vocabulary complexity improved by {vocab_diff:.1f}")
    
    # Generate recommendations
    recommendations = []
    
    if overall_diff > 5:
        recommendations.append("Great progress! Keep up the good work.")
    elif overall_diff < -5:
        recommendations.append("Review your recent performance and identify areas for improvement.")
    
    if filler_diff > 1:
        recommendations.append("Focus on reducing filler words like 'um', 'uh', and 'like'.")
    
    if wpm_diff < -20:
        recommendations.append("Your speaking pace has slowed. Try to maintain a steady rhythm.")
    elif wpm_diff > 20:
        recommendations.append("Your speaking pace has increased. Ensure clarity isn't compromised.")
    
    if pres_diff < -5:
        recommendations.append("Pay attention to lighting, camera position, and overall video quality.")
    
    return ComparisonResponse(
        assessment1_id=assessment_id1,
        assessment2_id=assessment_id2,
        overall_score_diff=round(overall_diff, 2),
        answer_quality_diff=round(answer_diff, 2),
        communication_diff=round(comm_diff, 2),
        presentation_diff=round(pres_diff, 2),
        wpm_diff=round(wpm_diff, 2),
        filler_word_diff=round(filler_diff, 2),
        vocabulary_diff=round(vocab_diff, 2),
        improved_areas=improved_areas,
        declined_areas=declined_areas,
        recommendations=recommendations
    )
