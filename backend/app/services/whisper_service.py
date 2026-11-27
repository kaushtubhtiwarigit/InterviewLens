"""
Whisper transcription service using OpenAI Whisper.
"""
import whisper
import logging
import os
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.transcript import Transcript
from app.core.config import settings

logger = logging.getLogger(__name__)

# Cache loaded models to avoid reloading
_model_cache: Dict[str, Any] = {}


def load_whisper_model(model_name: str = None):
    """
    Load Whisper model with caching.
    
    Args:
        model_name: Model size (tiny, base, small, medium, large)
        
    Returns:
        Loaded Whisper model
    """
    if model_name is None:
        model_name = settings.WHISPER_MODEL
    
    # Check cache
    if model_name in _model_cache:
        logger.info(f"Using cached Whisper model: {model_name}")
        return _model_cache[model_name]
    
    logger.info(f"Loading Whisper model: {model_name}")
    try:
        # Load model (will auto-download if not present)
        model = whisper.load_model(model_name)
        _model_cache[model_name] = model
        logger.info(f"Whisper model {model_name} loaded successfully")
        return model
    except Exception as e:
        logger.error(f"Failed to load Whisper model: {str(e)}")
        raise


async def transcribe_audio(submission_id: int, audio_path: str, db: Session) -> Optional[int]:
    """
    Transcribe audio using Whisper.
    
    Args:
        submission_id: ID of the submission
        audio_path: Path to the audio file
        db: Database session
        
    Returns:
        Transcript ID if successful, None otherwise
    """
    try:
        logger.info(f"Starting transcription for submission {submission_id}")
        
        # Check if audio file exists
        if not os.path.exists(audio_path):
            logger.error(f"Audio file not found: {audio_path}")
            return None
        
        # Load Whisper model
        model = load_whisper_model()
        
        # Transcribe audio
        logger.info(f"Transcribing audio file: {audio_path}")
        result = model.transcribe(audio_path)
        
        # Extract results
        transcript_text = result["text"].strip()
        detected_language = result.get("language", "en")
        
        # Calculate word count
        word_count = len(transcript_text.split())
        
        # Get audio duration from result
        audio_duration = result.get("duration")
        
        logger.info(f"Transcription completed: {word_count} words, language: {detected_language}")
        
        # Create transcript record
        transcript = Transcript(
            submission_id=submission_id,
            full_text=transcript_text,
            word_count=word_count,
            audio_duration=audio_duration,
            language=detected_language,
            confidence_score=None  # Whisper doesn't provide confidence by default
        )
        
        db.add(transcript)
        db.commit()
        db.refresh(transcript)
        
        logger.info(f"Transcript saved with ID: {transcript.id}")
        
        # Clean up audio file after successful transcription
        try:
            from app.services.audio_service import cleanup_audio_file
            cleanup_audio_file(audio_path)
        except Exception as e:
            logger.warning(f"Failed to cleanup audio file: {str(e)}")
        
        return transcript.id
        
    except Exception as e:
        logger.error(f"Transcription failed for submission {submission_id}: {str(e)}")
        return None


def detect_pauses(segments: list) -> Dict[str, Any]:
    """
    Detect pauses in speech from Whisper segments.
    
    Args:
        segments: List of Whisper segment dictionaries
        
    Returns:
        Dictionary with pause statistics
    """
    pauses = []
    
    for i in range(len(segments) - 1):
        current_end = segments[i]["end"]
        next_start = segments[i + 1]["start"]
        pause_duration = next_start - current_end
        
        # Consider pauses longer than 0.5 seconds
        if pause_duration > 0.5:
            pauses.append(pause_duration)
    
    if pauses:
        return {
            "pause_count": len(pauses),
            "total_pause_duration": sum(pauses),
            "longest_pause": max(pauses),
            "average_pause": sum(pauses) / len(pauses)
        }
    else:
        return {
            "pause_count": 0,
            "total_pause_duration": 0.0,
            "longest_pause": 0.0,
            "average_pause": 0.0
        }


async def transcribe_with_timestamps(audio_path: str) -> Optional[Dict[str, Any]]:
    """
    Transcribe audio with word-level timestamps.
    
    Args:
        audio_path: Path to the audio file
        
    Returns:
        Dictionary containing transcript and timestamps, or None if failed
    """
    try:
        model = load_whisper_model()
        
        # Transcribe with word timestamps
        result = model.transcribe(audio_path, word_timestamps=True)
        
        return {
            "text": result["text"],
            "language": result.get("language", "en"),
            "segments": result.get("segments", []),
            "duration": result.get("duration")
        }
        
    except Exception as e:
        logger.error(f"Transcription with timestamps failed: {str(e)}")
        return None


def calculate_speaking_time(segments: list) -> float:
    """
    Calculate total speaking time from Whisper segments.
    
    Args:
        segments: List of Whisper segment dictionaries
        
    Returns:
        Total speaking time in seconds
    """
    if not segments:
        return 0.0
    
    total_time = 0.0
    for segment in segments:
        duration = segment["end"] - segment["start"]
        total_time += duration
    
    return total_time


def extract_filler_words(text: str) -> Dict[str, Any]:
    """
    Extract filler words from transcript text.
    
    Args:
        text: Transcript text
        
    Returns:
        Dictionary with filler word counts and list
    """
    # Common filler words to detect
    filler_words = ["um", "uh", "like", "you know", "sort of", "kind of", "i mean", "actually", "basically", "literally"]
    
    text_lower = text.lower()
    found_fillers = []
    total_count = 0
    
    for filler in filler_words:
        count = text_lower.count(filler)
        if count > 0:
            found_fillers.append({"word": filler, "count": count})
            total_count += count
    
    return {
        "total_filler_words": total_count,
        "filler_words": found_fillers
    }

