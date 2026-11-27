"""
Speech analysis service using spaCy NLP.
"""
import spacy
import logging
from typing import Optional, Dict, Any, List
from collections import Counter
from sqlalchemy.orm import Session
from app.models.transcript import Transcript
from app.models.speech_analysis import SpeechAnalysis

logger = logging.getLogger(__name__)

# Cache loaded spaCy model
_nlp_model = None


def load_spacy_model():
    """
    Load spaCy English model with caching.
    
    Returns:
        spaCy language model
    """
    global _nlp_model
    
    if _nlp_model is not None:
        return _nlp_model
    
    try:
        logger.info("Loading spaCy model: en_core_web_sm")
        _nlp_model = spacy.load("en_core_web_sm")
        logger.info("spaCy model loaded successfully")
        return _nlp_model
    except Exception as e:
        logger.error(f"Failed to load spaCy model: {str(e)}")
        raise


def calculate_words_per_minute(word_count: int, duration_seconds: float) -> float:
    """
    Calculate speaking speed in words per minute.
    
    Args:
        word_count: Total number of words spoken
        duration_seconds: Total speaking duration in seconds
        
    Returns:
        Words per minute (WPM)
    """
    if duration_seconds == 0:
        return 0.0
    
    minutes = duration_seconds / 60.0
    wpm = word_count / minutes
    return round(wpm, 2)


def detect_filler_words(text: str) -> Dict[str, Any]:
    """
    Detect and count filler words in transcript.
    
    Args:
        text: Transcript text
        
    Returns:
        Dictionary with filler word counts and details
    """
    filler_words_list = [
        "um", "uh", "er", "ah",
        "like", "you know", "i mean",
        "sort of", "kind of",
        "actually", "basically", "literally",
        "right", "okay", "so"
    ]
    
    text_lower = text.lower()
    found_fillers = []
    total_count = 0
    
    for filler in filler_words_list:
        # Count occurrences as whole words
        import re
        pattern = r'\b' + re.escape(filler) + r'\b'
        matches = re.findall(pattern, text_lower)
        count = len(matches)
        
        if count > 0:
            found_fillers.append({"word": filler, "count": count})
            total_count += count
    
    return {
        "total_count": total_count,
        "fillers": found_fillers
    }


def analyze_sentence_structure(doc) -> Dict[str, Any]:
    """
    Analyze sentence structure using spaCy.
    
    Args:
        doc: spaCy Doc object
        
    Returns:
        Dictionary with sentence analysis metrics
    """
    sentences = list(doc.sents)
    sentence_count = len(sentences)
    
    if sentence_count == 0:
        return {
            "sentence_count": 0,
            "average_sentence_length": 0.0,
            "longest_sentence": 0,
            "shortest_sentence": 0
        }
    
    sentence_lengths = [len(sent) for sent in sentences]
    
    return {
        "sentence_count": sentence_count,
        "average_sentence_length": round(sum(sentence_lengths) / sentence_count, 2),
        "longest_sentence": max(sentence_lengths),
        "shortest_sentence": min(sentence_lengths)
    }


def analyze_vocabulary(doc) -> Dict[str, Any]:
    """
    Analyze vocabulary usage and complexity.
    
    Args:
        doc: spaCy Doc object
        
    Returns:
        Dictionary with vocabulary metrics
    """
    # Get all words (excluding punctuation and spaces)
    words = [token.text.lower() for token in doc if not token.is_punct and not token.is_space]
    
    if not words:
        return {
            "total_words": 0,
            "unique_words": 0,
            "vocabulary_complexity": 0.0,
            "lexical_diversity": 0.0
        }
    
    unique_words = set(words)
    
    # Calculate vocabulary complexity (unique words / total words)
    complexity = len(unique_words) / len(words)
    
    # Lexical diversity (Type-Token Ratio)
    lexical_diversity = len(unique_words) / len(words)
    
    return {
        "total_words": len(words),
        "unique_words": len(unique_words),
        "vocabulary_complexity": round(complexity, 3),
        "lexical_diversity": round(lexical_diversity, 3)
    }


def find_repeated_phrases(text: str, min_length: int = 2, max_length: int = 4) -> List[Dict[str, Any]]:
    """
    Find frequently repeated phrases in text.
    
    Args:
        text: Transcript text
        min_length: Minimum number of words in a phrase
        max_length: Maximum number of words in a phrase
        
    Returns:
        List of repeated phrases with counts
    """
    words = text.lower().split()
    phrases = []
    
    # Generate n-grams
    for n in range(min_length, max_length + 1):
        for i in range(len(words) - n + 1):
            phrase = " ".join(words[i:i+n])
            phrases.append(phrase)
    
    # Count phrase frequencies
    phrase_counts = Counter(phrases)
    
    # Filter to only phrases that appear more than once
    repeated = [
        {"phrase": phrase, "count": count}
        for phrase, count in phrase_counts.items()
        if count > 1
    ]
    
    # Sort by frequency
    repeated.sort(key=lambda x: x["count"], reverse=True)
    
    # Return top 10
    return repeated[:10]


def extract_key_topics(doc, top_n: int = 10) -> List[str]:
    """
    Extract key topics from text using noun phrases and entities.
    
    Args:
        doc: spaCy Doc object
        top_n: Number of top topics to return
        
    Returns:
        List of key topics
    """
    # Extract noun chunks (noun phrases)
    noun_chunks = [chunk.text.lower() for chunk in doc.noun_chunks]
    
    # Count frequencies
    topic_counts = Counter(noun_chunks)
    
    # Get most common topics
    top_topics = [topic for topic, count in topic_counts.most_common(top_n)]
    
    return top_topics


def extract_named_entities(doc) -> List[Dict[str, str]]:
    """
    Extract named entities from text.
    
    Args:
        doc: spaCy Doc object
        
    Returns:
        List of named entities with their types
    """
    entities = []
    
    for ent in doc.ents:
        entities.append({
            "text": ent.text,
            "label": ent.label_,
            "description": spacy.explain(ent.label_)
        })
    
    return entities


async def analyze_speech(submission_id: int, transcript_id: int, db: Session) -> Optional[int]:
    """
    Analyze speech patterns using spaCy NLP.
    
    Args:
        submission_id: ID of the submission
        transcript_id: ID of the transcript to analyze
        db: Database session
        
    Returns:
        Speech analysis ID if successful, None otherwise
    """
    try:
        logger.info(f"Starting speech analysis for submission {submission_id}")
        
        # Get transcript from database
        transcript = db.query(Transcript).filter(
            Transcript.id == transcript_id
        ).first()
        
        if not transcript:
            logger.error(f"Transcript {transcript_id} not found")
            return None
        
        # Load spaCy model
        nlp = load_spacy_model()
        
        # Process text with spaCy
        doc = nlp(transcript.full_text)
        
        # Calculate words per minute
        wpm = calculate_words_per_minute(
            transcript.word_count,
            transcript.audio_duration or 0
        )
        
        # Detect filler words
        filler_data = detect_filler_words(transcript.full_text)
        
        # Analyze sentence structure
        sentence_data = analyze_sentence_structure(doc)
        
        # Analyze vocabulary
        vocab_data = analyze_vocabulary(doc)
        
        # Find repeated phrases
        repeated_phrases = find_repeated_phrases(transcript.full_text)
        
        # Extract key topics
        key_topics = extract_key_topics(doc)
        
        # Extract named entities
        named_entities = extract_named_entities(doc)
        
        logger.info(f"Speech analysis completed: WPM={wpm}, Sentences={sentence_data['sentence_count']}, Unique words={vocab_data['unique_words']}")
        
        # Create speech analysis record
        speech_analysis = SpeechAnalysis(
            submission_id=submission_id,
            words_per_minute=wpm,
            total_speaking_time=transcript.audio_duration,
            filler_word_count=filler_data["total_count"],
            filler_words_list=filler_data["fillers"],
            total_pause_duration=0.0,  # Will be calculated from Whisper segments if available
            pause_count=0,
            longest_pause=0.0,
            sentence_count=sentence_data["sentence_count"],
            average_sentence_length=sentence_data["average_sentence_length"],
            unique_word_count=vocab_data["unique_words"],
            vocabulary_complexity=vocab_data["vocabulary_complexity"],
            repeated_phrases=repeated_phrases,
            key_topics=key_topics,
            named_entities=named_entities
        )
        
        db.add(speech_analysis)
        db.commit()
        db.refresh(speech_analysis)
        
        logger.info(f"Speech analysis saved with ID: {speech_analysis.id}")
        
        return speech_analysis.id
        
    except Exception as e:
        logger.error(f"Speech analysis failed for submission {submission_id}: {str(e)}")
        return None


def calculate_communication_score(analysis: SpeechAnalysis) -> float:
    """
    Calculate overall communication score based on speech analysis.
    
    Args:
        analysis: SpeechAnalysis object
        
    Returns:
        Communication score (0-100)
    """
    score = 100.0
    
    # Optimal WPM range: 120-150
    if analysis.words_per_minute:
        if analysis.words_per_minute < 100:
            score -= 10  # Too slow
        elif analysis.words_per_minute > 180:
            score -= 15  # Too fast
        elif 120 <= analysis.words_per_minute <= 150:
            score += 5  # Optimal range bonus
    
    # Filler words penalty (more than 5% of total words)
    if analysis.filler_word_count and analysis.unique_word_count:
        total_words = analysis.unique_word_count * 3  # Estimate
        filler_ratio = analysis.filler_word_count / total_words
        if filler_ratio > 0.05:
            score -= min(20, filler_ratio * 100)
    
    # Vocabulary complexity bonus
    if analysis.vocabulary_complexity:
        if analysis.vocabulary_complexity > 0.5:
            score += 10
        elif analysis.vocabulary_complexity < 0.3:
            score -= 5
    
    # Sentence structure
    if analysis.average_sentence_length:
        # Optimal: 15-20 words per sentence
        if 15 <= analysis.average_sentence_length <= 20:
            score += 5
        elif analysis.average_sentence_length > 30:
            score -= 10  # Too long, hard to follow
        elif analysis.average_sentence_length < 8:
            score -= 5  # Too short, choppy
    
    # Keep score in valid range
    return max(0.0, min(100.0, score))

