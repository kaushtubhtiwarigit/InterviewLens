# Ollama Integration - AI Feedback Generation

## Overview

The Ollama integration provides AI-powered feedback generation for video interview assessments. It analyzes the candidate's performance across multiple dimensions and generates comprehensive, actionable feedback using a local Large Language Model (LLM).

## Architecture

### Service: `assessment_service.py`

The assessment service orchestrates the AI feedback generation process:

1. **Data Collection**: Gathers transcript, speech analysis, video analysis, and question data
2. **Connection Check**: Verifies Ollama service availability
3. **Prompt Construction**: Builds a structured prompt with all relevant data
4. **LLM Invocation**: Calls Ollama API with timeout protection
5. **Response Parsing**: Extracts structured feedback from LLM output
6. **Score Calculation**: Computes numerical scores from objective metrics
7. **Report Storage**: Saves the complete assessment to the database

## Key Functions

### `generate_assessment(submission_id, transcript_id, speech_analysis_id, video_analysis_id, db)`

Main orchestration function that generates a complete assessment report.

**Parameters:**
- `submission_id` (int): Video submission identifier
- `transcript_id` (int): Transcript record identifier
- `speech_analysis_id` (int): Speech analysis record identifier
- `video_analysis_id` (int): Video analysis record identifier
- `db` (Session): Database session

**Returns:**
- `int`: Assessment report ID on success
- `None`: On any failure (connection, timeout, missing data, etc.)

**Process:**
1. Check Ollama connection
2. Load all required data from database
3. Build assessment prompt
4. Call Ollama LLM
5. Parse response
6. Calculate scores
7. Create and save AssessmentReport

### `check_ollama_connection()`

Verifies that the Ollama service is running and accessible.

**Returns:**
- `bool`: True if connection successful, False otherwise

**Configuration:**
- `OLLAMA_BASE_URL`: Environment variable (default: http://localhost:11434)
- Timeout: 10 seconds

### `call_ollama(prompt)`

Makes an HTTP POST request to Ollama's generate endpoint.

**Parameters:**
- `prompt` (str): Complete prompt text for the LLM

**Returns:**
- `str`: Generated text response
- `None`: On timeout or error

**Configuration:**
- `OLLAMA_MODEL`: Environment variable (default: llama2)
- Temperature: 0.7 (balanced creativity/consistency)
- Stream: False (wait for complete response)
- Timeout: 120 seconds

### `build_assessment_prompt(question, transcript, speech_analysis, video_analysis)`

Constructs a structured prompt containing all assessment data.

**Parameters:**
- `question` (InterviewQuestion): The interview question
- `transcript` (Transcript): Full transcription
- `speech_analysis` (SpeechAnalysis): Speech metrics
- `video_analysis` (VideoAnalysis): Video metrics

**Returns:**
- `str`: Complete prompt text

**Prompt Structure:**
```
You are an expert interviewer evaluating a video interview response.

INTERVIEW QUESTION:
[Category: {category}] [Difficulty: {difficulty}]
{question_text}

CANDIDATE'S ANSWER:
{transcript_text}
(Duration: {duration}s, Language: {language})

SPEECH METRICS:
- Speaking pace: {wpm} words per minute
- Filler words: {count} ({percentage}%)
- Vocabulary: {unique_words} unique words, complexity: {complexity}/10
- Sentence structure: {count} sentences, avg {avg_length} words

VIDEO METRICS:
- Face visibility: {visibility}%
- Lighting quality: {quality}
- Brightness: {brightness}
- Frame stability: {stability}%
- Presentation score: {score}/100

TASK:
Provide structured feedback in these sections:

OVERALL_SUMMARY: [2-3 sentences]

ANSWER_QUALITY: [specific feedback on content, relevance, depth]

COMMUNICATION: [feedback on clarity, pace, filler words, articulation]

PRESENTATION: [feedback on visual presence, lighting, stability]

STRENGTHS:
- [specific strength 1]
- [specific strength 2]
- [etc.]

IMPROVEMENTS:
- [actionable improvement 1]
- [actionable improvement 2]
- [etc.]

RECOMMENDATIONS:
- [practical recommendation 1]
- [practical recommendation 2]
- [etc.]
```

### `parse_llm_response(llm_text)`

Extracts structured data from the LLM's text response.

**Parameters:**
- `llm_text` (str): Raw text from LLM

**Returns:**
- `dict`: Parsed feedback with keys:
  - `overall_summary` (str)
  - `answer_quality_feedback` (str)
  - `communication_feedback` (str)
  - `presentation_feedback` (str)
  - `strengths` (list[str])
  - `improvements` (list[str])
  - `recommendations` (list[str])

**Parsing Strategy:**
1. Split text by section headers (OVERALL_SUMMARY:, ANSWER_QUALITY:, etc.)
2. Extract content after each header until next header or end
3. For list sections (STRENGTHS, IMPROVEMENTS, RECOMMENDATIONS):
   - Find lines starting with "-" or "*"
   - Clean and collect as list items
4. Provide defaults for missing sections

### `calculate_scores(speech_analysis, video_analysis)`

Computes numerical scores from objective metrics.

**Parameters:**
- `speech_analysis` (SpeechAnalysis): Speech metrics
- `video_analysis` (VideoAnalysis): Video metrics

**Returns:**
- `dict`: Scores with keys:
  - `answer_quality_score` (float): 0-100
  - `communication_score` (float): 0-100
  - `presentation_score` (float): 0-100
  - `overall_score` (float): 0-100

**Scoring Algorithm:**

#### Answer Quality Score (0-100)
Based on objective speech metrics:
- Speaking pace (40% weight): Optimal at 120-150 WPM
  - Score = 100 if in range
  - Linear decay outside range
- Filler words (30% weight):
  - Score = max(0, 100 - filler_percentage * 5)
- Vocabulary complexity (30% weight):
  - Score = vocabulary_complexity * 10

#### Communication Score
Directly from `speech_analysis.communication_score` (0-100)

#### Presentation Score
Directly from `video_analysis.presentation_score` (0-100)

#### Overall Score
Weighted average:
- Answer Quality: 50%
- Communication: 30%
- Presentation: 20%

**Formula:**
```python
overall_score = (
    answer_quality_score * 0.5 +
    communication_score * 0.3 +
    presentation_score * 0.2
)
```

## Database Schema

### AssessmentReport Model

```python
class AssessmentReport(Base):
    __tablename__ = "assessment_reports"
    
    id: int
    submission_id: int
    overall_summary: str
    overall_score: float  # 0-100
    
    # Detailed scores
    answer_quality_score: float
    communication_score: float
    presentation_score: float
    
    # Detailed feedback
    answer_quality_feedback: str
    communication_feedback: str
    presentation_feedback: str
    
    # Actionable lists
    strengths: list[str]  # JSON array
    improvements: list[str]
    recommendations: list[str]
    
    generated_at: datetime
    
    # Relationships
    submission: VideoSubmission
```

## Configuration

### Environment Variables

```env
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama2

# Alternative models:
# OLLAMA_MODEL=mistral
# OLLAMA_MODEL=llama3
# OLLAMA_MODEL=codellama
```

### Model Selection

**Recommended Models:**

1. **llama2** (default)
   - Size: 7B parameters
   - RAM: ~8GB
   - Speed: Fast
   - Quality: Good for general feedback

2. **llama3**
   - Size: 8B parameters
   - RAM: ~8GB
   - Speed: Fast
   - Quality: Improved reasoning

3. **mistral**
   - Size: 7B parameters
   - RAM: ~8GB
   - Speed: Very fast
   - Quality: Concise, focused feedback

4. **mixtral**
   - Size: 8x7B parameters (MoE)
   - RAM: ~26GB
   - Speed: Moderate
   - Quality: Excellent for detailed analysis

**Installation:**
```bash
# Install Ollama (macOS/Linux)
curl -fsSL https://ollama.com/install.sh | sh

# Windows: Download from https://ollama.com/download

# Pull a model
ollama pull llama2
ollama pull mistral
ollama pull llama3
```

## Error Handling

### Connection Failures

If Ollama is not running or unreachable:
- `check_ollama_connection()` returns False
- `generate_assessment()` returns None immediately
- Processing job status set to "failed"
- Error logged with details

### Timeout Handling

If LLM takes too long (>120s):
- HTTP request times out
- `call_ollama()` catches exception and returns None
- Assessment generation fails gracefully
- User notified through processing status

### Invalid Responses

If LLM returns malformed output:
- `parse_llm_response()` uses default values
- Missing sections filled with "No specific feedback provided."
- Empty lists for strengths/improvements/recommendations
- Assessment still saved with partial data

### Database Errors

If commit fails:
- Transaction rolled back
- `generate_assessment()` returns None
- Error logged
- No partial data persisted

## Performance Considerations

### Response Time

Typical response times with llama2 (7B) on modern hardware:

- **CPU only (8 cores)**: 30-60 seconds
- **GPU (NVIDIA GTX 1660)**: 10-20 seconds
- **GPU (NVIDIA RTX 3080)**: 5-10 seconds
- **Apple Silicon (M1/M2)**: 15-25 seconds

### Optimization Strategies

1. **Model Selection**: Use smaller models (llama2, mistral) for faster responses
2. **Quantization**: Use quantized models (Q4_0, Q5_K_M) to reduce memory and improve speed
3. **Prompt Engineering**: Keep prompts concise while maintaining structure
4. **Caching**: Consider caching common feedback patterns (future enhancement)
5. **Batching**: Process multiple assessments sequentially (not parallel to avoid memory issues)

### Resource Requirements

**Minimum:**
- CPU: 4 cores
- RAM: 8GB
- Storage: 5GB (for model files)

**Recommended:**
- CPU: 8+ cores OR GPU with 6GB+ VRAM
- RAM: 16GB
- Storage: 10GB

## Testing

### Unit Tests

Located in `tests/test_assessment.py`:

1. **Connection Tests** (3 tests)
   - Successful connection
   - Connection failure (404)
   - Connection timeout

2. **Ollama Call Tests** (3 tests)
   - Successful call
   - Timeout handling
   - Invalid response

3. **Prompt Building Tests** (1 test)
   - Complete prompt structure

4. **Response Parsing Tests** (3 tests)
   - Complete response with all sections
   - Incomplete response with missing sections
   - Empty response

5. **Score Calculation Tests** (3 tests)
   - Optimal scores (high performance)
   - Low scores (poor performance)
   - Score weighting verification

6. **Integration Tests** (5 tests)
   - Successful end-to-end generation
   - Ollama unavailable
   - Missing transcript
   - Ollama timeout
   - Database commit error

**Run tests:**
```bash
cd backend
pytest tests/test_assessment.py -v
```

### Manual Testing

```bash
# 1. Start Ollama
ollama serve

# 2. Test connection
curl http://localhost:11434/api/tags

# 3. Test generation
curl http://localhost:11434/api/generate -d '{
  "model": "llama2",
  "prompt": "Evaluate this interview response: I would solve this problem systematically.",
  "stream": false
}'

# 4. Run backend server
cd backend
uvicorn app.main:app --reload

# 5. Upload and process video
# (use API endpoints or frontend)
```

## Ethical Considerations

### What We Analyze

✅ **Objective Metrics:**
- Speaking pace and clarity
- Vocabulary and sentence structure
- Video quality and presentation
- Answer relevance and depth

### What We DON'T Analyze

❌ **Subjective/Sensitive Traits:**
- Personality assessment
- Emotional state detection
- Age, gender, ethnicity inference
- Accent or dialect discrimination
- Physical appearance beyond professional presentation

### Bias Mitigation

1. **Metric-Based Scoring**: Scores derived from objective measurements, not LLM opinions
2. **Structured Prompts**: Explicit instructions to focus on content and delivery
3. **Diverse Training**: LLMs trained on diverse interview scenarios
4. **Human Review**: Recommendations for human verification of AI assessments
5. **Transparency**: Clear documentation of what is measured and how

## Future Enhancements

### Planned Improvements

1. **Custom Prompts**: Allow organizations to customize evaluation criteria
2. **Multi-Language**: Support for non-English interview assessments
3. **Response Caching**: Cache similar feedback patterns to reduce latency
4. **Model Fine-Tuning**: Fine-tune models on interview-specific data
5. **Comparative Analysis**: Compare against historical performance data
6. **Real-Time Feedback**: Stream LLM responses as they generate (requires WebSocket)

### Experimental Features

- **Follow-Up Questions**: Generate clarifying questions based on responses
- **Skill Extraction**: Identify specific skills demonstrated in responses
- **Industry Alignment**: Tailor feedback to specific industries/roles
- **Sentiment Analysis**: Analyze confidence and enthusiasm (with ethical safeguards)

## Troubleshooting

### Common Issues

**Issue: "Ollama connection failed"**
- Solution: Ensure Ollama is running (`ollama serve`)
- Check OLLAMA_BASE_URL in environment variables
- Verify firewall/network settings

**Issue: "Model not found"**
- Solution: Pull the model (`ollama pull llama2`)
- Check OLLAMA_MODEL environment variable matches installed model

**Issue: "Request timeout after 120s"**
- Solution: Use a smaller/faster model (mistral instead of llama2)
- Use quantized models for faster inference
- Reduce prompt length if possible
- Increase timeout in code (adjust httpx timeout parameter)

**Issue: "Out of memory"**
- Solution: Use smaller model (llama2 instead of mixtral)
- Use quantized versions (Q4_0, Q5_K_M)
- Close other memory-intensive applications
- Increase system swap space

**Issue: "Malformed LLM response"**
- Solution: Check prompt structure
- Try different model (some follow instructions better)
- Increase temperature for more varied responses
- Adjust prompt to be more explicit about format

## References

- [Ollama Documentation](https://github.com/ollama/ollama/blob/main/docs/api.md)
- [Ollama Model Library](https://ollama.com/library)
- [LLM Prompt Engineering Best Practices](https://platform.openai.com/docs/guides/prompt-engineering)
- [Ethical AI in Hiring](https://www.eeoc.gov/laws/guidance/americans-disabilities-act-and-use-software-algorithms-and-artificial-intelligence)

## Support

For issues related to:
- **Ollama Installation**: See https://ollama.com/download
- **Model Selection**: See https://ollama.com/library
- **API Issues**: Check GitHub issues at https://github.com/ollama/ollama/issues
- **InterviewLens Integration**: See main README.md and backend documentation
