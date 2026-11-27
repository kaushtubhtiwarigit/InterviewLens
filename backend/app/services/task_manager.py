"""
Background task manager for processing submissions.
"""
import asyncio
import logging
from typing import Dict, Optional
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.services.processing_service import ProcessingService

logger = logging.getLogger(__name__)

# Store active processing tasks
active_tasks: Dict[int, asyncio.Task] = {}


async def process_submission_task(submission_id: int):
    """
    Background task to process a submission.
    Creates its own database session to avoid connection issues.
    
    Args:
        submission_id: ID of the submission to process
    """
    db = SessionLocal()
    try:
        logger.info(f"Starting background processing for submission {submission_id}")
        
        service = ProcessingService(db)
        success = await service.process_submission(submission_id)
        
        if success:
            logger.info(f"Background processing completed for submission {submission_id}")
        else:
            logger.error(f"Background processing failed for submission {submission_id}")
            
    except Exception as e:
        logger.error(f"Background task error for submission {submission_id}: {str(e)}")
    finally:
        db.close()
        # Remove from active tasks
        if submission_id in active_tasks:
            del active_tasks[submission_id]


def start_processing(submission_id: int):
    """
    Start processing a submission in the background.
    
    Args:
        submission_id: ID of the submission to process
    """
    # Check if already processing
    if submission_id in active_tasks:
        logger.warning(f"Submission {submission_id} is already being processed")
        return
    
    # Create and store the task
    task = asyncio.create_task(process_submission_task(submission_id))
    active_tasks[submission_id] = task
    
    logger.info(f"Queued submission {submission_id} for background processing")


def is_processing(submission_id: int) -> bool:
    """
    Check if a submission is currently being processed.
    
    Args:
        submission_id: ID of the submission to check
        
    Returns:
        True if processing, False otherwise
    """
    return submission_id in active_tasks


def get_active_tasks_count() -> int:
    """
    Get the number of active processing tasks.
    
    Returns:
        Count of active tasks
    """
    return len(active_tasks)
