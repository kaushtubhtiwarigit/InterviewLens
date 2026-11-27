"""
Pydantic schemas for assessment reports.
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class AssessmentReportResponse(BaseModel):
    """
    Assessment report response schema.
    """
    id: int
    submission_id: int
    overall_summary: str
    overall_score: float
    
    # Detailed scores
    answer_quality_score: float
    communication_score: float
    presentation_score: float
    
    # Detailed feedback
    answer_quality_feedback: str
    communication_feedback: str
    presentation_feedback: str
    
    # Actionable lists
    strengths: List[str]
    improvements: List[str]
    recommendations: List[str]
    
    # Metadata
    generated_at: datetime
    
    class Config:
        from_attributes = True


class AssessmentWithSubmissionResponse(BaseModel):
    """
    Assessment report with submission details.
    """
    # Assessment data
    id: int
    submission_id: int
    overall_summary: str
    overall_score: float
    answer_quality_score: float
    communication_score: float
    presentation_score: float
    answer_quality_feedback: str
    communication_feedback: str
    presentation_feedback: str
    strengths: List[str]
    improvements: List[str]
    recommendations: List[str]
    generated_at: datetime
    
    # Submission data
    video_filename: str
    video_duration: Optional[float]
    submission_created_at: datetime
    
    # Question data
    question_id: int
    question_text: str
    question_category: str
    question_difficulty: str
    
    class Config:
        from_attributes = True


class AssessmentSummary(BaseModel):
    """
    Brief assessment summary for lists.
    """
    id: int
    submission_id: int
    overall_score: float
    answer_quality_score: float
    communication_score: float
    presentation_score: float
    generated_at: datetime
    
    # Related data
    question_text: str
    question_category: str
    
    class Config:
        from_attributes = True


class DetailedMetrics(BaseModel):
    """
    Detailed metrics from all analysis stages.
    """
    # Transcript metrics
    transcript_language: str
    transcript_duration: float
    transcript_word_count: int
    
    # Speech analysis
    words_per_minute: float
    filler_word_count: int
    filler_word_percentage: float
    unique_word_count: int
    vocabulary_complexity: float
    sentence_count: int
    average_sentence_length: float
    
    # Video analysis
    total_frames: int
    frames_analyzed: int
    face_visibility_percentage: float
    average_brightness: float
    lighting_quality: str
    frame_stability_score: float
    
    # Named entities (optional)
    named_entities: Optional[List[dict]] = []
    key_topics: Optional[List[str]] = []
    
    class Config:
        from_attributes = True


class AssessmentWithMetrics(BaseModel):
    """
    Complete assessment with all underlying metrics.
    """
    # Assessment
    assessment: AssessmentReportResponse
    
    # Detailed metrics
    metrics: DetailedMetrics
    
    # Submission info
    submission_id: int
    question_text: str
    question_category: str
    question_difficulty: str


class HistoryFilters(BaseModel):
    """
    Filters for assessment history queries.
    """
    category: Optional[str] = None
    difficulty: Optional[str] = None
    min_score: Optional[float] = Field(None, ge=0, le=100)
    max_score: Optional[float] = Field(None, ge=0, le=100)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)


class UserStatistics(BaseModel):
    """
    User performance statistics.
    """
    total_submissions: int
    total_assessments: int
    
    # Average scores
    average_overall_score: float
    average_answer_quality: float
    average_communication: float
    average_presentation: float
    
    # Score trends (last 10 assessments)
    recent_scores: List[float]
    
    # Category breakdown
    categories_attempted: dict  # {category: count}
    best_category: Optional[str]
    best_category_score: Optional[float]
    
    # Difficulty breakdown
    difficulties_attempted: dict  # {difficulty: count}
    
    # Time range
    first_assessment_date: Optional[datetime]
    last_assessment_date: Optional[datetime]
    
    class Config:
        from_attributes = True


class ComparisonResponse(BaseModel):
    """
    Comparison between two assessments.
    """
    assessment1_id: int
    assessment2_id: int
    
    # Score differences
    overall_score_diff: float
    answer_quality_diff: float
    communication_diff: float
    presentation_diff: float
    
    # Metrics comparison
    wpm_diff: float
    filler_word_diff: float
    vocabulary_diff: float
    
    # Improvement summary
    improved_areas: List[str]
    declined_areas: List[str]
    recommendations: List[str]
