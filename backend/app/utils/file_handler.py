"""
File handling utilities for video uploads.
"""
import os
import uuid
from typing import Optional
from fastapi import UploadFile, HTTPException, status
from app.core.config import settings


# Allowed video file extensions
ALLOWED_EXTENSIONS = {".mp4", ".webm", ".mov", ".avi", ".mkv"}

# Allowed MIME types
ALLOWED_MIME_TYPES = {
    "video/mp4",
    "video/webm",
    "video/quicktime",
    "video/x-msvideo",
    "video/x-matroska"
}


def validate_video_file(file: UploadFile) -> None:
    """
    Validate uploaded video file.
    
    Checks:
    - File extension is allowed
    - MIME type is allowed
    - File size is within limits (checked during upload)
    
    Args:
        file: The uploaded file object
        
    Raises:
        HTTPException: If validation fails
    """
    # Check if filename exists
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No filename provided"
        )
    
    # Get file extension
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    # Check if extension is allowed
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Check MIME type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid content type. Must be a video file."
        )


def generate_unique_filename(original_filename: str, user_id: int) -> str:
    """
    Generate a unique filename for the uploaded video.
    
    Format: {user_id}_{uuid}_{original_filename}
    
    Args:
        original_filename: Original filename from upload
        user_id: ID of the user uploading the file
        
    Returns:
        Unique filename string
    """
    # Generate UUID for uniqueness
    unique_id = uuid.uuid4().hex[:12]
    
    # Clean the original filename (remove path separators and spaces)
    clean_filename = original_filename.replace("/", "_").replace("\\", "_").replace(" ", "_")
    
    # Create unique filename
    return f"{user_id}_{unique_id}_{clean_filename}"


def get_upload_path(filename: str) -> str:
    """
    Get the full path for saving an uploaded file.
    
    Args:
        filename: The filename to save
        
    Returns:
        Full file path string
    """
    upload_dir = settings.UPLOAD_DIR
    
    # Ensure upload directory exists
    os.makedirs(upload_dir, exist_ok=True)
    
    return os.path.join(upload_dir, filename)


async def save_upload_file(file: UploadFile, filepath: str) -> int:
    """
    Save uploaded file to disk.
    
    Args:
        file: The uploaded file object
        filepath: Full path where file should be saved
        
    Returns:
        File size in bytes
    """
    file_size = 0
    chunk_size = 1024 * 1024  # 1MB chunks
    
    try:
        with open(filepath, "wb") as f:
            while chunk := await file.read(chunk_size):
                f.write(chunk)
                file_size += len(chunk)
                
                # Check if file size exceeds limit
                if file_size > settings.MAX_UPLOAD_SIZE:
                    # Delete the file and raise error
                    f.close()
                    os.remove(filepath)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File size exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE / (1024*1024)}MB"
                    )
        
        return file_size
        
    except Exception as e:
        # Clean up file if error occurs
        if os.path.exists(filepath):
            os.remove(filepath)
        raise e


def delete_video_file(filepath: str) -> bool:
    """
    Delete a video file from storage.
    
    Args:
        filepath: Full path to the file to delete
        
    Returns:
        True if file was deleted, False if file didn't exist
    """
    if os.path.exists(filepath):
        os.remove(filepath)
        return True
    return False


def get_video_duration(filepath: str) -> Optional[int]:
    """
    Get video duration using ffprobe (from FFmpeg).
    
    Args:
        filepath: Full path to the video file
        
    Returns:
        Duration in seconds, or None if unable to determine
    """
    try:
        import subprocess
        import json
        
        # Use ffprobe to get video duration
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            filepath
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            data = json.loads(result.stdout)
            duration = float(data.get("format", {}).get("duration", 0))
            return int(duration)
        
        return None
        
    except Exception:
        # If ffprobe fails or is not available, return None
        return None
