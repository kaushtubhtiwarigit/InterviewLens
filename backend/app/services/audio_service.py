"""
Audio extraction service using FFmpeg.
"""
import os
import asyncio
import subprocess
import logging
from typing import Optional

logger = logging.getLogger(__name__)


async def extract_audio_from_video(video_path: str) -> Optional[str]:
    """
    Extract audio from video file using FFmpeg.
    
    Args:
        video_path: Path to the video file
        
    Returns:
        Path to the extracted audio file (WAV format), or None if extraction fails
    """
    try:
        # Create audio output path
        audio_path = video_path.rsplit(".", 1)[0] + "_audio.wav"
        
        # FFmpeg command to extract audio
        # -i: input file
        # -vn: disable video
        # -acodec pcm_s16le: use PCM 16-bit little-endian codec
        # -ar 16000: set audio sampling rate to 16kHz (good for speech recognition)
        # -ac 1: set audio channels to mono
        # -y: overwrite output file if it exists
        cmd = [
            "ffmpeg",
            "-i", video_path,
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            "-y",
            audio_path
        ]
        
        logger.info(f"Extracting audio from {video_path}")
        
        # Run FFmpeg command asynchronously
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await process.communicate()
        
        if process.returncode == 0:
            logger.info(f"Audio extracted successfully to {audio_path}")
            return audio_path
        else:
            logger.error(f"FFmpeg failed: {stderr.decode()}")
            return None
            
    except Exception as e:
        logger.error(f"Audio extraction error: {str(e)}")
        return None


async def get_audio_duration(audio_path: str) -> Optional[float]:
    """
    Get duration of audio file using FFprobe.
    
    Args:
        audio_path: Path to the audio file
        
    Returns:
        Duration in seconds, or None if unable to determine
    """
    try:
        import json
        
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            audio_path
        ]
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await process.communicate()
        
        if process.returncode == 0:
            data = json.loads(stdout.decode())
            duration = float(data.get("format", {}).get("duration", 0))
            return duration
        
        return None
        
    except Exception as e:
        logger.error(f"Error getting audio duration: {str(e)}")
        return None


def cleanup_audio_file(audio_path: str) -> bool:
    """
    Delete extracted audio file after processing.
    
    Args:
        audio_path: Path to the audio file to delete
        
    Returns:
        True if deleted successfully, False otherwise
    """
    try:
        if os.path.exists(audio_path):
            os.remove(audio_path)
            logger.info(f"Cleaned up audio file: {audio_path}")
            return True
        return False
    except Exception as e:
        logger.error(f"Error cleaning up audio file: {str(e)}")
        return False
