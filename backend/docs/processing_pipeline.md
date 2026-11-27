# Video Processing Pipeline Documentation

## Overview

The video processing pipeline is the core of InterviewLens. It orchestrates multiple AI services to analyze video interview responses and generate comprehensive assessments.

## Pipeline Architecture

```
Video Upload
     ↓
 [Uploaded]
     ↓
Stage 1: Audio Extraction (FFmpeg)
     ↓
Stage 2: Speech Transcription (Whisper)
     ↓
Stage 3: Speech Analysis (spaCy)
     ↓
Stage 4: Video Analysis (OpenCV)
     ↓
Stage 5: Assessment Generation (Ollama)
     ↓
 [Completed]
```

## Processing Stages

### Stage 1: Audio Extraction

**Purpose**: Extract audio track from video for speech processing

**Tool**: FFmpeg

**Process**:
1. Read video file
2. Extract audio track
3. Convert to WAV format (16kHz, mono, PCM)
4. Save to temporary file

**Output**: WAV audio file

**Duration**: ~5-10 seconds

**Configuration**:
```bash
ffmpeg -i video.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 audio.wav
```

---

### Stage 2: Speech Transcription

**Purpose**: Convert speech to text

**Tool**: OpenAI Whisper (local)

**Process**:
1. Load audio file
2. Run Whisper model inference
3. Extract transcribed text
4. Store in database with metadata

**Output**: 
- Full transcript text
- Word count
- Audio duration
- Language detection

**Duration**: 1-3 minutes (depends on video length and model size)

**Model Options**:
- `tiny`: Fastest, least accurate
- `base`: **Default** - good balance
- `small`: Better accuracy, slower
- `medium`: High accuracy, much slower
- `large`: Best accuracy, very slow

---

### Stage 3: Speech Analysis

**Purpose**: Analyze speech patterns and communication quality

**Tool**: spaCy NLP

**Process**:
1. Load transcript from database
2. Tokenize and parse with spaCy
3. Calculate speech metrics
4. Detect filler words and pauses
5. Analyze vocabulary and sentence structure
6. Extract key topics and entities
7. Store analysis results

**Metrics Calculated**:
- **Speaking speed**: Words per minute
- **Filler words**: Count of "um", "uh", "like", etc.
- **Pauses**: Duration and frequency
- **Sentence structure**: Average length, complexity
- **Vocabulary**: Unique word count, diversity ratio
- **Key topics**: Main subjects discussed
- **Named entities**: People, places, organizations mentioned

**Duration**: 10-20 seconds

---

### Stage 4: Video Analysis

**Purpose**: Analyze visual presentation

**Tool**: OpenCV with face detection

**Process**:
1. Sample video frames (every Nth frame)
2. Detect faces using Haar Cascade
3. Measure face visibility and position
4. Analyze lighting and video quality
5. Assess frame stability
6. Store analysis results

**Metrics Calculated**:
- **Face visibility**: Percentage of frames with detectable face
- **Face position**: Consistency of framing
- **Lighting**: Average brightness and consistency
- **Video quality**: Resolution, stability
- **Frame stability**: Camera shake detection

**Important**: This analysis focuses on **objective, measurable characteristics** only. It does **not** attempt to infer emotions, personality, or honesty from facial expressions.

**Duration**: 10-30 seconds

---

### Stage 5: Assessment Generation

**Purpose**: Generate comprehensive feedback using AI

**Tool**: Ollama (local LLM)

**Process**:
1. Load all analysis results
2. Load interview question
3. Construct prompt with context
4. Send to Ollama for inference
5. Parse AI response
6. Store assessment report

**Assessment Components**:
- **Overall score**: 0-100
- **Communication score**: Speaking clarity and effectiveness
- **Answer quality score**: Relevance and completeness
- **Presentation score**: Visual professionalism
- **Detailed feedback**: Specific observations
- **Strengths**: What was done well
- **Improvements**: Areas to work on
- **Recommendations**: Actionable next steps

**Duration**: 20-60 seconds (depends on model and prompt complexity)

---

## Status Tracking

### Submission Status

| Status | Description |
|--------|-------------|
| `uploaded` | Video saved, waiting for processing |
| `processing` | Pipeline is running |
| `completed` | Analysis finished, report available |
| `failed` | Error occurred during processing |

### Processing Stages

Track granular progress through these stages:

1. `uploaded` - Initial state
2. `extracting_audio` - Running FFmpeg
3. `transcribing` - Running Whisper
4. `analyzing_speech` - Running spaCy
5. `analyzing_video` - Running OpenCV
6. `generating_assessment` - Running Ollama
7. `completed` - All done
8. `failed` - Error at any stage

### Timestamps

The `processing_jobs` table tracks completion time for each stage:

```python
{
  "audio_extracted": "2024-01-15T10:30:15Z",
  "transcription_completed": "2024-01-15T10:32:45Z",
  "speech_analysis_completed": "2024-01-15T10:33:00Z",
  "video_analysis_completed": "2024-01-15T10:33:20Z",
  "ai_evaluation_completed": "2024-01-15T10:34:30Z",
  "report_generated": "2024-01-15T10:34:30Z"
}
```

---

## Background Processing

### Task Manager

Processing runs asynchronously in the background using asyncio tasks:

```python
# Start processing after upload
start_processing(submission_id)

# Check if actively processing
is_processing(submission_id)  # Returns True/False

# Get count of active tasks
get_active_tasks_count()  # Returns integer
```

### Concurrency

- Multiple submissions can be processed simultaneously
- Each submission has its own database session
- Tasks are tracked in-memory
- Failed tasks are automatically cleaned up

### Resource Management

**Memory**: Each Whisper inference uses ~1-2GB RAM (base model)

**CPU**: OpenCV and spaCy are CPU-intensive

**GPU**: Whisper can use GPU if available (significantly faster)

**Recommendations**:
- Limit concurrent processing based on available resources
- Monitor memory usage
- Consider queue system for high-load scenarios

---

## Error Handling

### Failure Recovery

If any stage fails:
1. Mark submission as `failed`
2. Record error message in `processing_jobs.error_message`
3. Stop pipeline execution
4. Clean up temporary files
5. Notify user (if WebSocket connected)

### Common Errors

**FFmpeg not found**:
- Install FFmpeg: `apt-get install ffmpeg`
- Ensure it's in PATH

**Whisper model not downloaded**:
- Models auto-download on first use
- May take several minutes
- Requires internet connection

**spaCy model not found**:
- Install: `python -m spacy download en_core_web_sm`
- Include in Dockerfile

**Ollama not running**:
- Start Ollama: `ollama serve`
- Check connection: `curl http://localhost:11434`
- Verify model: `ollama list`

**Out of memory**:
- Use smaller Whisper model (tiny or base)
- Reduce concurrent processing
- Increase system memory

---

## API Endpoints

### Get Processing Status

```bash
GET /api/submissions/{submission_id}/processing-status
```

**Response**:
```json
{
  "submission_id": 42,
  "status": "processing",
  "current_stage": "transcribing",
  "is_processing": true,
  "stages": {
    "audio_extracted": "2024-01-15T10:30:15Z",
    "transcription_completed": null,
    "speech_analysis_completed": null,
    "video_analysis_completed": null,
    "ai_evaluation_completed": null,
    "report_generated": null
  },
  "error_message": null,
  "submitted_at": "2024-01-15T10:30:00Z",
  "processing_started_at": "2024-01-15T10:30:05Z",
  "processing_completed_at": null
}
```

### System Stats

```bash
GET /api/submissions/system/stats
```

**Response**:
```json
{
  "active_processing_tasks": 3,
  "timestamp": "2024-01-15T10:35:00Z"
}
```

---

## Performance Optimization

### 1. Model Selection

Choose appropriate Whisper model:

| Model | Speed | Accuracy | Use Case |
|-------|-------|----------|----------|
| tiny | Fastest | Low | Development/testing |
| base | Fast | Good | **Production default** |
| small | Medium | Better | Higher accuracy needs |
| medium | Slow | High | Quality over speed |
| large | Very slow | Best | Maximum accuracy |

### 2. Frame Sampling

For video analysis, sample every Nth frame instead of analyzing all:

```python
# Analyze every 30th frame (1 frame per second at 30fps)
sample_rate = 30
```

### 3. Caching

Consider caching:
- Whisper models in memory
- spaCy language models
- Face detection classifiers

### 4. GPU Acceleration

Enable GPU for Whisper:
```python
# Whisper will automatically use CUDA if available
model = whisper.load_model("base", device="cuda")
```

---

## Monitoring

### Key Metrics

Track these metrics:

1. **Average processing time per stage**
2. **Success rate** (completed / total)
3. **Failure rate by stage**
4. **Active task count**
5. **Queue length** (if implemented)
6. **Resource usage** (CPU, memory, GPU)

### Logging

Processing service logs at INFO level:

```python
logger.info(f"Starting processing for submission {submission_id}")
logger.info(f"Processing stage: {stage}")
logger.error(f"Processing failed: {error_message}")
```

View logs:
```bash
docker-compose logs -f backend
```

---

## Testing

Run processing pipeline tests:

```bash
cd backend
pytest tests/test_processing.py -v
```

Test coverage:
- Service initialization
- Status updates
- Stage completion
- Error handling
- Task management
- Audio extraction

---

## Future Enhancements

1. **Queue System**: Replace in-memory tasks with Redis/Celery
2. **Progress Percentage**: Calculate overall progress
3. **Retry Logic**: Automatic retry for transient failures
4. **Priority Queue**: Process urgent submissions first
5. **Partial Results**: Save intermediate results
6. **Distributed Processing**: Scale across multiple workers
7. **Result Caching**: Cache analysis for reprocessing

---

## Configuration

### Environment Variables

```env
# Whisper
WHISPER_MODEL=base  # tiny, base, small, medium, large

# Ollama
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama2

# Processing
MAX_CONCURRENT_TASKS=3  # Limit concurrent processing
PROCESSING_TIMEOUT=600  # Timeout in seconds
```

### Model Storage

Models are cached in Docker volumes:
- Whisper: `/root/.cache/whisper/`
- spaCy: `/root/.cache/spacy/`

---

## Troubleshooting

### Processing Stuck

Check:
1. Is Ollama running? `curl http://localhost:11434`
2. Check logs: `docker-compose logs -f backend`
3. Check task count: `GET /api/submissions/system/stats`
4. Restart backend: `docker-compose restart backend`

### Slow Processing

Causes:
1. Large video files
2. Slow Whisper model
3. No GPU acceleration
4. High concurrent load

Solutions:
1. Use smaller Whisper model
2. Enable GPU if available
3. Limit concurrent tasks
4. Add more resources

### High Memory Usage

Solutions:
1. Use `tiny` or `base` Whisper model
2. Reduce concurrent tasks
3. Implement queue with single worker
4. Increase container memory limit

