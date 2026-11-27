"""
Video analysis service using OpenCV for frame analysis.
"""
import cv2
import numpy as np
import logging
import os
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from app.models.video_analysis import VideoAnalysis

logger = logging.getLogger(__name__)

# Cache Haar Cascade classifier for face detection
_face_cascade = None


def load_face_detector():
    """
    Load Haar Cascade face detector with caching.
    
    Returns:
        OpenCV CascadeClassifier for face detection
    """
    global _face_cascade
    
    if _face_cascade is not None:
        return _face_cascade
    
    try:
        # Load pre-trained Haar Cascade for face detection
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        _face_cascade = cv2.CascadeClassifier(cascade_path)
        
        if _face_cascade.empty():
            raise Exception("Failed to load Haar Cascade classifier")
        
        logger.info("Face detector loaded successfully")
        return _face_cascade
    except Exception as e:
        logger.error(f"Failed to load face detector: {str(e)}")
        raise


def sample_video_frames(video_path: str, sample_rate: int = 30) -> List[np.ndarray]:
    """
    Sample frames from video at regular intervals.
    
    Args:
        video_path: Path to video file
        sample_rate: Sample every Nth frame (default: 30, ~1 frame per second at 30fps)
        
    Returns:
        List of sampled frames as numpy arrays
    """
    frames = []
    
    try:
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            logger.error(f"Failed to open video: {video_path}")
            return frames
        
        frame_count = 0
        
        while True:
            ret, frame = cap.read()
            
            if not ret:
                break
            
            # Sample every Nth frame
            if frame_count % sample_rate == 0:
                frames.append(frame)
            
            frame_count += 1
        
        cap.release()
        logger.info(f"Sampled {len(frames)} frames from {frame_count} total frames")
        
        return frames
        
    except Exception as e:
        logger.error(f"Error sampling video frames: {str(e)}")
        return frames


def detect_faces_in_frame(frame: np.ndarray) -> List[tuple]:
    """
    Detect faces in a single frame.
    
    Args:
        frame: Video frame as numpy array
        
    Returns:
        List of face rectangles (x, y, w, h)
    """
    try:
        face_cascade = load_face_detector()
        
        # Convert to grayscale for face detection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        
        return faces
        
    except Exception as e:
        logger.error(f"Face detection error: {str(e)}")
        return []


def calculate_brightness(frame: np.ndarray) -> float:
    """
    Calculate average brightness of a frame.
    
    Args:
        frame: Video frame as numpy array
        
    Returns:
        Average brightness value (0-255)
    """
    try:
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Calculate mean brightness
        brightness = np.mean(gray)
        
        return float(brightness)
        
    except Exception as e:
        logger.error(f"Brightness calculation error: {str(e)}")
        return 0.0


def analyze_frame_stability(frames: List[np.ndarray]) -> float:
    """
    Analyze frame stability (detect camera shake/movement).
    
    Args:
        frames: List of video frames
        
    Returns:
        Stability score (0-1, higher is more stable)
    """
    if len(frames) < 2:
        return 1.0
    
    try:
        differences = []
        
        for i in range(len(frames) - 1):
            # Convert frames to grayscale
            gray1 = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(frames[i + 1], cv2.COLOR_BGR2GRAY)
            
            # Resize for faster processing
            gray1 = cv2.resize(gray1, (320, 240))
            gray2 = cv2.resize(gray2, (320, 240))
            
            # Calculate absolute difference
            diff = cv2.absdiff(gray1, gray2)
            
            # Calculate mean difference
            mean_diff = np.mean(diff)
            differences.append(mean_diff)
        
        # Average difference (lower = more stable)
        avg_diff = np.mean(differences)
        
        # Convert to stability score (0-1)
        # Assuming differences typically range from 0-50
        stability = 1.0 - min(avg_diff / 50.0, 1.0)
        
        return float(stability)
        
    except Exception as e:
        logger.error(f"Stability analysis error: {str(e)}")
        return 0.5


def assess_lighting_quality(brightness_values: List[float]) -> Dict[str, Any]:
    """
    Assess lighting quality based on brightness measurements.
    
    Args:
        brightness_values: List of brightness values from frames
        
    Returns:
        Dictionary with lighting assessment
    """
    if not brightness_values:
        return {
            "quality_score": 0.0,
            "consistency": 0.0,
            "assessment": "unknown"
        }
    
    avg_brightness = np.mean(brightness_values)
    brightness_std = np.std(brightness_values)
    
    # Optimal brightness range: 100-180
    if 100 <= avg_brightness <= 180:
        quality_score = 1.0
        assessment = "good"
    elif 80 <= avg_brightness < 100 or 180 < avg_brightness <= 200:
        quality_score = 0.7
        assessment = "acceptable"
    elif avg_brightness < 80:
        quality_score = 0.4
        assessment = "too dark"
    else:  # > 200
        quality_score = 0.4
        assessment = "too bright"
    
    # Consistency (lower std = more consistent)
    consistency = 1.0 - min(brightness_std / 50.0, 1.0)
    
    return {
        "quality_score": float(quality_score),
        "consistency": float(consistency),
        "assessment": assessment,
        "average_brightness": float(avg_brightness),
        "std_deviation": float(brightness_std)
    }


def calculate_face_visibility_metrics(face_detections: List[List[tuple]]) -> Dict[str, Any]:
    """
    Calculate face visibility metrics from detection results.
    
    Args:
        face_detections: List of face detection results per frame
        
    Returns:
        Dictionary with face visibility metrics
    """
    total_frames = len(face_detections)
    
    if total_frames == 0:
        return {
            "frames_with_face": 0,
            "face_visibility_percentage": 0.0,
            "consistently_visible": False,
            "average_confidence": 0.0
        }
    
    frames_with_face = sum(1 for faces in face_detections if len(faces) > 0)
    visibility_percentage = (frames_with_face / total_frames) * 100
    
    # Consider "consistently visible" if face detected in >80% of frames
    consistently_visible = visibility_percentage >= 80.0
    
    # Average "confidence" based on face detection success rate
    # (Note: Haar Cascade doesn't provide confidence scores directly)
    average_confidence = visibility_percentage / 100.0
    
    return {
        "frames_with_face": frames_with_face,
        "face_visibility_percentage": float(visibility_percentage),
        "consistently_visible": consistently_visible,
        "average_confidence": float(average_confidence)
    }


async def analyze_video_frames(submission_id: int, video_path: str, db: Session) -> Optional[int]:
    """
    Analyze video frames using OpenCV.
    
    Args:
        submission_id: ID of the submission
        video_path: Path to the video file
        db: Database session
        
    Returns:
        Video analysis ID if successful, None otherwise
    """
    try:
        logger.info(f"Starting video analysis for submission {submission_id}")
        
        # Check if video file exists
        if not os.path.exists(video_path):
            logger.error(f"Video file not found: {video_path}")
            return None
        
        # Sample frames from video
        frames = sample_video_frames(video_path, sample_rate=30)
        
        if not frames:
            logger.error("No frames sampled from video")
            return None
        
        logger.info(f"Analyzing {len(frames)} sampled frames")
        
        # Detect faces in each frame
        face_detections = []
        brightness_values = []
        
        for frame in frames:
            # Detect faces
            faces = detect_faces_in_frame(frame)
            face_detections.append(faces)
            
            # Calculate brightness
            brightness = calculate_brightness(frame)
            brightness_values.append(brightness)
        
        # Calculate face visibility metrics
        face_metrics = calculate_face_visibility_metrics(face_detections)
        
        # Assess lighting quality
        lighting_assessment = assess_lighting_quality(brightness_values)
        
        # Analyze frame stability
        stability_score = analyze_frame_stability(frames)
        
        # Calculate overall video quality score
        video_quality_score = (
            face_metrics["average_confidence"] * 0.4 +
            lighting_assessment["quality_score"] * 0.3 +
            lighting_assessment["consistency"] * 0.15 +
            stability_score * 0.15
        )
        
        logger.info(f"Video analysis completed: Face visibility={face_metrics['face_visibility_percentage']:.1f}%, Quality={video_quality_score:.2f}")
        
        # Create observations list
        observations = []
        
        if face_metrics["face_visibility_percentage"] < 50:
            observations.append("Face not consistently visible in frame")
        elif face_metrics["consistently_visible"]:
            observations.append("Face consistently visible throughout video")
        
        if lighting_assessment["assessment"] == "too dark":
            observations.append("Lighting is too dark, consider better illumination")
        elif lighting_assessment["assessment"] == "too bright":
            observations.append("Lighting is too bright, may cause overexposure")
        elif lighting_assessment["assessment"] == "good":
            observations.append("Lighting quality is good")
        
        if stability_score < 0.7:
            observations.append("Camera movement detected, consider using a stable surface")
        elif stability_score > 0.9:
            observations.append("Camera is stable")
        
        # Create video analysis record
        video_analysis = VideoAnalysis(
            submission_id=submission_id,
            total_frames_analyzed=len(frames),
            frames_with_face=face_metrics["frames_with_face"],
            face_visibility_percentage=face_metrics["face_visibility_percentage"],
            average_face_confidence=face_metrics["average_confidence"],
            face_consistently_visible=face_metrics["consistently_visible"],
            orientation_data=None,  # Could be extended with head pose estimation
            average_brightness=lighting_assessment["average_brightness"],
            brightness_consistency=lighting_assessment["consistency"],
            lighting_quality=lighting_assessment["quality_score"],
            frame_stability_score=stability_score,
            video_quality_score=video_quality_score,
            observations=observations
        )
        
        db.add(video_analysis)
        db.commit()
        db.refresh(video_analysis)
        
        logger.info(f"Video analysis saved with ID: {video_analysis.id}")
        
        return video_analysis.id
        
    except Exception as e:
        logger.error(f"Video analysis failed for submission {submission_id}: {str(e)}")
        return None


def calculate_presentation_score(analysis: VideoAnalysis) -> float:
    """
    Calculate overall presentation score based on video analysis.
    
    Args:
        analysis: VideoAnalysis object
        
    Returns:
        Presentation score (0-100)
    """
    score = 100.0
    
    # Face visibility (most important)
    if analysis.face_visibility_percentage:
        if analysis.face_visibility_percentage < 50:
            score -= 30
        elif analysis.face_visibility_percentage < 70:
            score -= 15
        elif analysis.face_consistently_visible:
            score += 5  # Bonus
    
    # Lighting quality
    if analysis.lighting_quality:
        if analysis.lighting_quality < 0.5:
            score -= 20
        elif analysis.lighting_quality > 0.8:
            score += 5  # Bonus
    
    # Frame stability
    if analysis.frame_stability_score:
        if analysis.frame_stability_score < 0.6:
            score -= 15
        elif analysis.frame_stability_score > 0.9:
            score += 5  # Bonus
    
    # Brightness consistency
    if analysis.brightness_consistency:
        if analysis.brightness_consistency < 0.5:
            score -= 10
    
    # Keep score in valid range
    return max(0.0, min(100.0, score))

