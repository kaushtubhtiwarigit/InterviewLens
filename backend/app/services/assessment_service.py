"""
Assessment generation service using Ollama LLM for comprehensive feedback.
"""
import httpx
import logging
import json
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.transcript import Transcript
from app.models.speech_analysis import SpeechAnalysis
from app.models.video_analysis import VideoAnalysis
from app.models.assessment import AssessmentReport
from app.models.question import InterviewQuestion
from app.core.config import settings

logger = logging.getLogger(__name__)


async def check_ollama_connection() -> bool:
    """
    Check if Ollama service is accessible.
    
    Returns:
        True if Ollama is running, False otherwise
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags", timeout=5.0)
            return response.status_code == 200
    except Exception as e:
        logger.error(f"Ollama connection check failed: {str(e)}")
        return False


async def call_ollama(prompt: str, model: str = None) -> Optional[str]:
    """
    Call Ollama API to generate text.
    
    Args:
        prompt: Input prompt for the model
        model: Model name (default from settings)
        
    Returns:
        Generated text or None if failed
    """
    if model is None:
        model = settings.OLLAMA_MODEL
    
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "top_p": 0.9
                }
            }
            
            logger.info(f"Calling Ollama with model: {model}")
            
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json=payload
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "")
            else:
                logger.error(f"Ollama API error: {response.status_code} - {response.text}")
                return None
                
    except Exception as e:
        logger.error(f"Ollama API call failed: {str(e)}")
        return None


def build_assessment_prompt(
    question: InterviewQuestion,
    transcript: Transcript,
    speech_analysis: SpeechAnalysis,
    video_analysis: VideoAnalysis
) -> str:
    """
    Build comprehensive prompt for assessment generation.
    
    Args:
        question: Interview question
        transcript: Transcript data
        speech_analysis: Speech analysis data
        video_analysis: Video analysis data
        
    Returns:
        Formatted prompt string
    """
    prompt = f"""You are an expert interview evaluator. Analyze this interview response and provide constructive feedback.

**Interview Question ({question.category.value}, {question.difficulty.value}):**
{question.question_text}

**Candidate's Response (Transcript):**
{transcript.full_text}

**Communication Analysis:**
- Speaking Speed: {speech_analysis.words_per_minute:.1f} words per minute
- Total Words: {transcript.word_count}
- Filler Words: {speech_analysis.filler_word_count} occurrences
- Sentence Count: {speech_analysis.sentence_count}
- Average Sentence Length: {speech_analysis.average_sentence_length:.1f} words
- Vocabulary Complexity: {speech_analysis.vocabulary_complexity:.2f}

**Presentation Analysis:**
- Face Visibility: {video_analysis.face_visibility_percentage:.1f}%
- Lighting Quality: {video_analysis.lighting_quality:.2f} (0-1 scale)
- Video Stability: {video_analysis.frame_stability_score:.2f} (0-1 scale)

**Task:**
Provide a comprehensive assessment with:

1. Overall Summary (2-3 sentences): Brief evaluation of the response
2. Answer Quality (1 paragraph): Evaluate relevance, completeness, technical accuracy, and clarity
3. Communication Skills (1 paragraph): Assess speaking speed, fluency, vocabulary use, and sentence structure
4. Presentation (1 paragraph): Evaluate visual setup and professionalism
5. Strengths (3-5 bullet points): Specific things done well
6. Areas for Improvement (3-5 bullet points): Constructive suggestions
7. Actionable Recommendations (3-5 bullet points): Specific steps to improve

Format your response as follows:
OVERALL_SUMMARY:
[your summary here]

ANSWER_QUALITY:
[your analysis here]

COMMUNICATION:
[your analysis here]

PRESENTATION:
[your analysis here]

STRENGTHS:
- [strength 1]
- [strength 2]
- [strength 3]

IMPROVEMENTS:
- [improvement 1]
- [improvement 2]
- [improvement 3]

RECOMMENDATIONS:
- [recommendation 1]
- [recommendation 2]
- [recommendation 3]

Be constructive, specific, and professional in your feedback. Focus on factual observations and actionable advice."""

    return prompt


def parse_llm_response(response_text: str) -> Dict[str, Any]:
    """
    Parse structured response from LLM.
    
    Args:
        response_text: Raw LLM response
        
    Returns:
        Dictionary with parsed sections
    """
    sections = {
        "overall_summary": "",
        "answer_quality_feedback": "",
        "communication_feedback": "",
        "presentation_feedback": "",
        "strengths": [],
        "areas_for_improvement": [],
        "recommendations": []
    }
    
    try:
        # Split by section headers
        current_section = None
        lines = response_text.split("\n")
        
        for line in lines:
            line = line.strip()
            
            # Check for section headers
            if line.startswith("OVERALL_SUMMARY:"):
                current_section = "overall_summary"
                continue
            elif line.startswith("ANSWER_QUALITY:"):
                current_section = "answer_quality_feedback"
                continue
            elif line.startswith("COMMUNICATION:"):
                current_section = "communication_feedback"
                continue
            elif line.startswith("PRESENTATION:"):
                current_section = "presentation_feedback"
                continue
            elif line.startswith("STRENGTHS:"):
                current_section = "strengths"
                continue
            elif line.startswith("IMPROVEMENTS:"):
                current_section = "areas_for_improvement"
                continue
            elif line.startswith("RECOMMENDATIONS:"):
                current_section = "recommendations"
                continue
            
            # Add content to current section
            if current_section and line:
                if current_section in ["strengths", "areas_for_improvement", "recommendations"]:
                    # List items
                    if line.startswith("-") or line.startswith("•"):
                        item = line.lstrip("-•").strip()
                        if item:
                            sections[current_section].append(item)
                else:
                    # Text sections
                    if sections[current_section]:
                        sections[current_section] += " " + line
                    else:
                        sections[current_section] = line
        
    except Exception as e:
        logger.error(f"Error parsing LLM response: {str(e)}")
    
    return sections


def calculate_scores(
    transcript: Transcript,
    speech_analysis: SpeechAnalysis,
    video_analysis: VideoAnalysis
) -> Dict[str, float]:
    """
    Calculate numerical scores based on analysis data.
    
    Args:
        transcript: Transcript data
        speech_analysis: Speech analysis data
        video_analysis: Video analysis data
        
    Returns:
        Dictionary with score components
    """
    # Communication score (0-100)
    comm_score = 70.0  # Base score
    
    if speech_analysis.words_per_minute:
        wpm = speech_analysis.words_per_minute
        if 120 <= wpm <= 150:
            comm_score += 10
        elif wpm < 100 or wpm > 180:
            comm_score -= 10
    
    if speech_analysis.filler_word_count and transcript.word_count:
        filler_ratio = speech_analysis.filler_word_count / transcript.word_count
        if filler_ratio > 0.1:
            comm_score -= 15
        elif filler_ratio < 0.03:
            comm_score += 5
    
    if speech_analysis.vocabulary_complexity:
        if speech_analysis.vocabulary_complexity > 0.5:
            comm_score += 10
        elif speech_analysis.vocabulary_complexity < 0.3:
            comm_score -= 5
    
    # Answer quality score (0-100)
    # Based on word count and vocabulary
    answer_score = 70.0  # Base score
    
    if transcript.word_count:
        if transcript.word_count > 150:
            answer_score += 10  # Detailed answer
        elif transcript.word_count < 50:
            answer_score -= 15  # Too brief
    
    if speech_analysis.unique_word_count and transcript.word_count:
        complexity = speech_analysis.unique_word_count / transcript.word_count
        if complexity > 0.5:
            answer_score += 10
    
    # Presentation score (0-100)
    present_score = 70.0  # Base score
    
    if video_analysis.face_visibility_percentage:
        if video_analysis.face_visibility_percentage > 80:
            present_score += 15
        elif video_analysis.face_visibility_percentage < 50:
            present_score -= 20
    
    if video_analysis.lighting_quality:
        present_score += (video_analysis.lighting_quality - 0.5) * 20
    
    if video_analysis.frame_stability_score:
        if video_analysis.frame_stability_score > 0.9:
            present_score += 5
    
    # Overall score (weighted average)
    overall_score = (
        answer_score * 0.5 +
        comm_score * 0.3 +
        present_score * 0.2
    )
    
    # Keep all scores in valid range
    return {
        "overall_score": max(0.0, min(100.0, overall_score)),
        "communication_score": max(0.0, min(100.0, comm_score)),
        "answer_quality_score": max(0.0, min(100.0, answer_score)),
        "presentation_score": max(0.0, min(100.0, present_score))
    }


async async def generate_assessment(
    submission_id: int,
    transcript_id: int,
    speech_analysis_id: int,
    video_analysis_id: int,
    db: Session
) -> Optional[int]:
    """
    Generate comprehensive assessment using Ollama LLM.
    
    Args:
        submission_id: ID of the submission
        transcript_id: ID of the transcript
        speech_analysis_id: ID of the speech analysis
        video_analysis_id: ID of the video analysis
        db: Database session
        
    Returns:
        Assessment report ID if successful, None otherwise
    """
    try:
        logger.info(f"Starting assessment generation for submission {submission_id}")
        
        # Check Ollama connection
        if not await check_ollama_connection():
            logger.error("Ollama is not accessible")
            return None
        
        # Get all required data
        transcript = db.query(Transcript).filter(Transcript.id == transcript_id).first()
        speech_analysis = db.query(SpeechAnalysis).filter(SpeechAnalysis.id == speech_analysis_id).first()
        video_analysis = db.query(VideoAnalysis).filter(VideoAnalysis.id == video_analysis_id).first()
        
        if not all([transcript, speech_analysis, video_analysis]):
            logger.error("Missing required analysis data")
            return None
        
        # Get the question
        from app.models.submission import VideoSubmission
        submission = db.query(VideoSubmission).filter(VideoSubmission.id == submission_id).first()
        if not submission:
            logger.error(f"Submission {submission_id} not found")
            return None
        
        question = db.query(InterviewQuestion).filter(InterviewQuestion.id == submission.question_id).first()
        if not question:
            logger.error(f"Question {submission.question_id} not found")
            return None
        
        # Build prompt
        prompt = build_assessment_prompt(question, transcript, speech_analysis, video_analysis)
        
        # Call Ollama
        llm_response = await call_ollama(prompt)
        
        if not llm_response:
            logger.error("Failed to get response from Ollama")
            return None
        
        # Parse response
        parsed_feedback = parse_llm_response(llm_response)
        
        # Calculate scores
        scores = calculate_scores(transcript, speech_analysis, video_analysis)
        
        # Calculate relevance and completeness (simple heuristics)
        relevance_score = min(1.0, transcript.word_count / 100.0) if transcript.word_count else 0.5
        completeness_score = min(1.0, transcript.word_count / 150.0) if transcript.word_count else 0.5
        
        logger.info(f"Assessment generated: Overall score={scores['overall_score']:.1f}")
        
        # Create assessment report
        assessment = AssessmentReport(
            submission_id=submission_id,
            overall_score=scores["overall_score"],
            communication_score=scores["communication_score"],
            answer_quality_score=scores["answer_quality_score"],
            presentation_score=scores["presentation_score"],
            overall_summary=parsed_feedback["overall_summary"],
            communication_feedback=parsed_feedback["communication_feedback"],
            answer_quality_feedback=parsed_feedback["answer_quality_feedback"],
            presentation_feedback=parsed_feedback["presentation_feedback"],
            strengths=parsed_feedback["strengths"],
            areas_for_improvement=parsed_feedback["areas_for_improvement"],
            recommendations=parsed_feedback["recommendations"],
            relevance_to_question=relevance_score,
            completeness_score=completeness_score,
            key_points_covered=speech_analysis.key_topics if speech_analysis.key_topics else [],
            missing_points=[]  # Could be enhanced with question-specific analysis
        )
        
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
        
        logger.info(f"Assessment report saved with ID: {assessment.id}")
        
        return assessment.id
        
    except Exception as e:
        logger.error(f"Assessment generation failed for submission {submission_id}: {str(e)}")
        return None

