"""
Video submission API endpoints for uploading and managing submissions.
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.question import InterviewQuestion
from app.models.submission import VideoSubmission, SubmissionStatus
from app.models.processing import ProcessingJob
from app.models.processing import ProcessingJob
from app.schemas.submission import (
    VideoSubmissionResponse,
    VideoSubmissionListResponse,
    UploadResponse
)
from app.utils.file_handler import (
    validate_video_file,
    generate_unique_filename,
    get_upload_path,
    save_upload_file,
    delete_video_file,
    get_video_duration
)
from app.services.task_manager import start_processing, is_processing, get_active_tasks_count

router = APIRouter(prefix="/submissions", tags=["Video Submissions"])


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_video(
    question_id: int = Form(..., description="ID of the interview question"),
    video: UploadFile = File(..., description="Video file to upload"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload a video response to an interview question.
    
    - **question_id**: The ID of the question being answered
    - **video**: The video file (MP4, WebM, MOV, AVI, or MKV)
    
    Maximum file size: 100MB (configurable)
    
    Returns submission details and starts background processing.
    """
    # Validate video file
    validate_video_file(video)
    
    # Check if question exists
    question = db.query(InterviewQuestion).filter(
        InterviewQuestion.id == question_id
    ).first()
    
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question with ID {question_id} not found"
        )
    
    # Generate unique filename
    unique_filename = generate_unique_filename(video.filename, current_user.id)
    file_path = get_upload_path(unique_filename)
    
    try:
        # Save file to disk
        file_size = await save_upload_file(video, file_path)
        
        # Get video duration (optional, may fail if ffprobe not available)
        video_duration = get_video_duration(file_path)
        
        # Create submission record in database
        submission = VideoSubmission(
            user_id=current_user.id,
            question_id=question_id,
            video_filename=unique_filename,
            video_path=file_path,
            video_duration=video_duration,
            file_size=file_size,
            status=SubmissionStatus.UPLOADED,
            submitted_at=datetime.utcnow()
        )
        
        db.add(submission)
        db.commit()
        db.refresh(submission)
        
        # Create processing job record
        processing_job = ProcessingJob(
            submission_id=submission.id,
            current_stage="uploaded"
        )
        
        db.add(processing_job)
        db.commit()
        
        # Start background processing
        start_processing(submission.id)
        
        return UploadResponse(
            submission_id=submission.id,
            message="Video uploaded successfully. Processing will begin shortly.",
            status="uploaded"
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions (like file too large)
        raise
    except Exception as e:
        # Clean up file if database operation fails
        if file_path:
            delete_video_file(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process upload: {str(e)}"
        )


@router.get("/", response_model=List[VideoSubmissionListResponse])
def get_user_submissions(
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's video submissions.
    
    Returns a list of all submissions made by the authenticated user,
    ordered by submission date (most recent first).
    """
    submissions = db.query(VideoSubmission).filter(
        VideoSubmission.user_id == current_user.id
    ).order_by(
        VideoSubmission.submitted_at.desc()
    ).offset(offset).limit(limit).all()
    
    return submissions


@router.get("/{submission_id}", response_model=VideoSubmissionResponse)
def get_submission(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get details of a specific submission.
    
    Users can only access their own submissions.
    """
    submission = db.query(VideoSubmission).filter(
        VideoSubmission.id == submission_id
    ).first()
    
    if not submission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found"
        )
    
    # Check if submission belongs to current user
    if submission.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this submission"
        )
    
    return submission


@router.delete("/{submission_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_submission(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a video submission and its associated data.
    
    This will:
    - Delete the video file from storage
    - Remove all analysis data from the database
    - Remove the submission record
    
    Users can only delete their own submissions.
    """
    submission = db.query(VideoSubmission).filter(
        VideoSubmission.id == submission_id
    ).first()
    
    if not submission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found"
        )
    
    # Check if submission belongs to current user
    if submission.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to delete this submission"
        )
    
    # Delete video file from storage
    delete_video_file(submission.video_path)
    
    # Delete submission from database (cascade will remove related records)
    db.delete(submission)
    db.commit()
    
    return None


@router.get("/question/{question_id}/submissions", response_model=List[VideoSubmissionListResponse])
def get_submissions_by_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's submissions for a specific question.
    
    Useful for showing history of attempts at the same question.
    """
    submissions = db.query(VideoSubmission).filter(
        VideoSubmission.user_id == current_user.id,
        VideoSubmission.question_id == question_id
    ).order_by(
        VideoSubmission.submitted_at.desc()
    ).all()
    
    return submissions


@router.get("/stats/summary")
def get_submission_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get statistics about current user's submissions.
    
    Returns counts by status and total submissions.
    """
    total = db.query(VideoSubmission).filter(
        VideoSubmission.user_id == current_user.id
    ).count()
    
    # Count by status
    status_counts = {}
    for status_enum in SubmissionStatus:
        count = db.query(VideoSubmission).filter(
            VideoSubmission.user_id == current_user.id,
            VideoSubmission.status == status_enum
        ).count()
        status_counts[status_enum.value] = count
    
    return {
        "total_submissions": total,
        "by_status": status_counts
    }


@router.get("/{submission_id}/processing-status")
def get_processing_status(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed processing status for a submission.
    
    Returns current stage, timestamps for completed stages, and any errors.
    """
    submission = db.query(VideoSubmission).filter(
        VideoSubmission.id == submission_id
    ).first()
    
    if not submission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found"
        )
    
    # Check if submission belongs to current user
    if submission.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this submission"
        )
    
    # Get processing job
    processing_job = db.query(ProcessingJob).filter(
        ProcessingJob.submission_id == submission_id
    ).first()
    
    if not processing_job:
        return {
            "submission_id": submission_id,
            "status": submission.status.value,
            "current_stage": "not_started",
            "is_processing": False
        }
    
    # Check if actively processing
    actively_processing = is_processing(submission_id)
    
    return {
        "submission_id": submission_id,
        "status": submission.status.value,
        "current_stage": processing_job.current_stage,
        "is_processing": actively_processing,
        "stages": {
            "audio_extracted": processing_job.audio_extracted.isoformat() if processing_job.audio_extracted else None,
            "transcription_completed": processing_job.transcription_completed.isoformat() if processing_job.transcription_completed else None,
            "speech_analysis_completed": processing_job.speech_analysis_completed.isoformat() if processing_job.speech_analysis_completed else None,
            "video_analysis_completed": processing_job.video_analysis_completed.isoformat() if processing_job.video_analysis_completed else None,
            "ai_evaluation_completed": processing_job.ai_evaluation_completed.isoformat() if processing_job.ai_evaluation_completed else None,
            "report_generated": processing_job.report_generated.isoformat() if processing_job.report_generated else None
        },
        "error_message": processing_job.error_message,
        "submitted_at": submission.submitted_at.isoformat(),
        "processing_started_at": submission.processing_started_at.isoformat() if submission.processing_started_at else None,
        "processing_completed_at": submission.processing_completed_at.isoformat() if submission.processing_completed_at else None
    }


@router.get("/system/stats")
def get_system_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get system-wide processing statistics (for monitoring).
    
    Returns active tasks count and processing queue information.
    """
    return {
        "active_processing_tasks": get_active_tasks_count(),
        "timestamp": datetime.utcnow().isoformat()
    }
