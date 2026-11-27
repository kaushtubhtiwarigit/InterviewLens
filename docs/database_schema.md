# InterviewLens Database Schema

## Overview
The InterviewLens database uses PostgreSQL and consists of 8 main tables that track users, interview questions, video submissions, and comprehensive analysis results.

## Tables

### 1. users
Stores user account information and authentication details.

**Columns:**
- `id` (PK): Unique user identifier
- `email`: Unique email address
- `username`: Unique username
- `hashed_password`: Bcrypt hashed password
- `full_name`: User's full name (optional)
- `is_active`: Account status flag
- `created_at`: Registration timestamp
- `updated_at`: Last modification timestamp

**Relationships:**
- One-to-Many with `video_submissions`

---

### 2. interview_questions
Predefined interview questions categorized by type and difficulty.

**Columns:**
- `id` (PK): Unique question identifier
- `question_text`: The actual interview question
- `category`: Enum (technical, behavioral, situational, general)
- `difficulty`: Enum (easy, medium, hard)
- `description`: Additional context or hints
- `expected_duration`: Expected answer length in seconds (default: 120)

**Relationships:**
- One-to-Many with `video_submissions`

---

### 3. video_submissions
Tracks uploaded video recordings and their processing status.

**Columns:**
- `id` (PK): Unique submission identifier
- `user_id` (FK): Reference to users table
- `question_id` (FK): Reference to interview_questions table
- `video_filename`: Original filename
- `video_path`: File storage path
- `video_duration`: Duration in seconds
- `file_size`: Size in bytes
- `status`: Enum (uploaded, processing, completed, failed)
- `submitted_at`: Upload timestamp
- `processing_started_at`: Processing start time
- `processing_completed_at`: Processing completion time

**Relationships:**
- Many-to-One with `users`
- Many-to-One with `interview_questions`
- One-to-One with `processing_jobs`
- One-to-One with `transcripts`
- One-to-One with `speech_analyses`
- One-to-One with `video_analyses`
- One-to-One with `assessment_reports`

---

### 4. processing_jobs
Tracks the progress of video analysis pipeline stages.

**Columns:**
- `id` (PK): Unique job identifier
- `submission_id` (FK, Unique): Reference to video_submissions
- `audio_extracted`: Audio extraction completion timestamp
- `transcription_completed`: Transcription completion timestamp
- `speech_analysis_completed`: Speech analysis completion timestamp
- `video_analysis_completed`: Video analysis completion timestamp
- `ai_evaluation_completed`: AI evaluation completion timestamp
- `report_generated`: Report generation completion timestamp
- `current_stage`: Current processing stage name
- `error_message`: Error details if processing failed
- `processing_logs`: JSON object with processing logs
- `created_at`: Job creation timestamp
- `updated_at`: Last update timestamp

**Relationships:**
- One-to-One with `video_submissions`

---

### 5. transcripts
Stores Whisper speech-to-text transcription results.

**Columns:**
- `id` (PK): Unique transcript identifier
- `submission_id` (FK, Unique): Reference to video_submissions
- `full_text`: Complete transcribed text
- `word_count`: Total number of words
- `audio_duration`: Audio length in seconds
- `language`: Detected language (default: "en")
- `confidence_score`: Transcription confidence (0-1)
- `created_at`: Creation timestamp

**Relationships:**
- One-to-One with `video_submissions`

---

### 6. speech_analyses
Contains detailed speech pattern and NLP analysis metrics.

**Columns:**
- `id` (PK): Unique analysis identifier
- `submission_id` (FK, Unique): Reference to video_submissions
- `words_per_minute`: Speaking speed
- `total_speaking_time`: Total speech duration in seconds
- `filler_word_count`: Number of filler words (um, uh, etc.)
- `filler_words_list`: JSON array of filler words found
- `total_pause_duration`: Total silence duration in seconds
- `pause_count`: Number of pauses detected
- `longest_pause`: Longest pause duration in seconds
- `sentence_count`: Number of sentences
- `average_sentence_length`: Average words per sentence
- `unique_word_count`: Number of unique words used
- `vocabulary_complexity`: Ratio of unique to total words
- `repeated_phrases`: JSON object with frequently repeated phrases
- `key_topics`: JSON array of main topics (from spaCy)
- `named_entities`: JSON array of named entities found
- `created_at`: Creation timestamp

**Relationships:**
- One-to-One with `video_submissions`

---

### 7. video_analyses
Stores OpenCV video frame analysis results.

**Columns:**
- `id` (PK): Unique analysis identifier
- `submission_id` (FK, Unique): Reference to video_submissions
- `total_frames_analyzed`: Number of frames sampled
- `frames_with_face`: Number of frames where face was detected
- `face_visibility_percentage`: Percentage of frames with visible face
- `average_face_confidence`: Average face detection confidence
- `face_consistently_visible`: Boolean flag for consistent visibility
- `orientation_data`: JSON object with head orientation samples
- `average_brightness`: Mean brightness value
- `brightness_consistency`: Brightness variation metric
- `lighting_quality`: Overall lighting score (0-1)
- `frame_stability_score`: Camera stability metric (0-1)
- `video_quality_score`: Overall video quality (0-1)
- `observations`: JSON array of additional observations
- `created_at`: Creation timestamp

**Relationships:**
- One-to-One with `video_submissions`

---

### 8. assessment_reports
AI-generated comprehensive evaluation and feedback.

**Columns:**
- `id` (PK): Unique report identifier
- `submission_id` (FK, Unique): Reference to video_submissions
- `overall_score`: Overall assessment score (0-100)
- `communication_score`: Communication quality score (0-100)
- `answer_quality_score`: Answer quality score (0-100)
- `presentation_score`: Visual presentation score (0-100)
- `overall_summary`: Text summary of overall performance
- `communication_feedback`: Detailed communication feedback
- `answer_quality_feedback`: Detailed answer quality feedback
- `presentation_feedback`: Detailed presentation feedback
- `strengths`: JSON array of identified strengths
- `areas_for_improvement`: JSON array of improvement areas
- `recommendations`: JSON array of actionable recommendations
- `relevance_to_question`: Answer relevance score (0-1)
- `completeness_score`: Answer completeness score (0-1)
- `key_points_covered`: JSON array of key points covered
- `missing_points`: JSON array of points not addressed
- `created_at`: Creation timestamp

**Relationships:**
- One-to-One with `video_submissions`

---

## Entity Relationship Diagram

```
users (1) ----< (N) video_submissions
interview_questions (1) ----< (N) video_submissions

video_submissions (1) ---- (1) processing_jobs
video_submissions (1) ---- (1) transcripts
video_submissions (1) ---- (1) speech_analyses
video_submissions (1) ---- (1) video_analyses
video_submissions (1) ---- (1) assessment_reports
```

## Key Design Decisions

1. **Separation of Concerns**: Each analysis type (speech, video, assessment) has its own table for clarity and flexibility.

2. **One-to-One Relationships**: Analysis tables have unique constraints on `submission_id` to ensure each submission has exactly one analysis result of each type.

3. **JSON Columns**: Used for storing complex, variable-length data like lists of filler words, recommendations, and processing logs.

4. **Timestamps**: All tables include creation timestamps for auditing and tracking.

5. **Status Tracking**: The `processing_jobs` table tracks each stage of the pipeline with individual timestamps, allowing for detailed monitoring and debugging.

6. **Soft Delete Pattern**: The `is_active` flag in users table allows for soft deletion without losing referential integrity.

7. **Indexing**: Foreign keys and frequently queried columns (email, username, status, timestamps) are indexed for performance.

## Sample Queries

### Get user's submission history
```sql
SELECT vs.*, iq.question_text, vs.status
FROM video_submissions vs
JOIN interview_questions iq ON vs.question_id = iq.id
WHERE vs.user_id = :user_id
ORDER BY vs.submitted_at DESC;
```

### Get complete analysis for a submission
```sql
SELECT 
    vs.*,
    t.full_text,
    sa.words_per_minute,
    va.face_visibility_percentage,
    ar.overall_score
FROM video_submissions vs
LEFT JOIN transcripts t ON vs.id = t.submission_id
LEFT JOIN speech_analyses sa ON vs.id = sa.submission_id
LEFT JOIN video_analyses va ON vs.id = va.submission_id
LEFT JOIN assessment_reports ar ON vs.id = ar.submission_id
WHERE vs.id = :submission_id;
```

### Get processing status
```sql
SELECT 
    pj.*,
    vs.status as submission_status
FROM processing_jobs pj
JOIN video_submissions vs ON pj.submission_id = vs.id
WHERE pj.submission_id = :submission_id;
```
