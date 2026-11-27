# Whisper Integration Documentation

## Overview

InterviewLens uses OpenAI's Whisper for automatic speech recognition (ASR). Whisper is a state-of-the-art speech-to-text model that runs locally without requiring API calls.

## Why Whisper?

- **Accuracy**: Near-human level transcription quality
- **Local Processing**: No external API dependencies
- **Multilingual**: Supports 99 languages
- **Robust**: Handles accents, background noise, technical terms
- **Open Source**: Free to use and modify

## Model Selection

Whisper comes in 5 sizes with different speed/accuracy tradeoffs:

| Model | Parameters | Size | Speed | Accuracy | Use Case |
|-------|-----------|------|-------|----------|----------|
| `tiny` | 39M | ~75MB | Fastest | Lowest | Development/testing |
| `base` | 74M | ~140MB | Fast | Good | **Default production** |
| `small` | 244M | ~460MB | Medium | Better | Higher accuracy needs |
| `medium` | 769M | ~1.5GB | Slow | High | Quality over speed |
| `large` | 1550M | ~2.9GB | Slowest | Best | Maximum accuracy |

### Configuration

Set the model in environment variables:

```env
WHISPER_MODEL=base
```

Change anytime - models auto-download on first use.

## How It Works

### 1. Audio Preprocessing

Before transcription, audio is extracted from video:

```python
# Extract audio as WAV (16kHz, mono, PCM)
ffmpeg -i video.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 audio.wav
```

**Why these settings?**
- **16kHz**: Optimal for speech recognition
- **Mono**: Whisper expects single-channel audio
- **PCM**: Uncompressed format for best quality

### 2. Transcription

```python
import whisper

# Load model (cached after first load)
model = whisper.load_model("base")

# Transcribe
result = model.transcribe("audio.wav")

# Access results
transcript = result["text"]
language = result["language"]
segments = result["segments"]  # Word-level timestamps
```

### 3. Database Storage

Transcript is saved with metadata:

```python
transcript = Transcript(
    submission_id=submission.id,
    full_text=transcript_text,
    word_count=len(transcript_text.split()),
    audio_duration=result["duration"],
    language=result["language"]
)
```

## Features

### Language Detection

Whisper automatically detects the spoken language:

```python
result = model.transcribe("audio.wav")
language = result["language"]  # e.g., "en", "es", "fr"
```

Supports 99 languages including:
- English, Spanish, French, German, Italian
- Chinese, Japanese, Korean, Arabic, Hindi
- And many more

### Timestamps

Get word-level timestamps for detailed analysis:

```python
result = model.transcribe("audio.wav", word_timestamps=True)

for segment in result["segments"]:
    print(f"{segment['start']:.2f}s - {segment['end']:.2f}s: {segment['text']}")
```

Output:
```
0.00s - 2.50s: This is a test.
2.50s - 5.20s: Whisper provides accurate transcription.
```

### Pause Detection

Using timestamps, we can detect pauses in speech:

```python
pauses = []
for i in range(len(segments) - 1):
    pause = segments[i+1]["start"] - segments[i]["end"]
    if pause > 0.5:  # Pauses longer than 0.5 seconds
        pauses.append(pause)
```

### Filler Word Detection

Simple post-processing identifies filler words:

```python
filler_words = ["um", "uh", "like", "you know"]
text_lower = transcript.lower()

for filler in filler_words:
    count = text_lower.count(filler)
    if count > 0:
        print(f"Found {count} instances of '{filler}'")
```

## Performance

### Transcription Time

Approximate times for a 2-minute audio file:

| Model | CPU (Intel i7) | GPU (NVIDIA RTX 3080) |
|-------|----------------|----------------------|
| tiny | 15 seconds | 5 seconds |
| base | 30 seconds | 8 seconds |
| small | 2 minutes | 15 seconds |
| medium | 5 minutes | 30 seconds |
| large | 12 minutes | 1 minute |

**Note**: First run is slower due to model download.

### Memory Usage

| Model | RAM (CPU) | VRAM (GPU) |
|-------|-----------|------------|
| tiny | ~400MB | ~300MB |
| base | ~700MB | ~500MB |
| small | ~1.5GB | ~1GB |
| medium | ~3GB | ~2GB |
| large | ~6GB | ~4GB |

## GPU Acceleration

Whisper automatically uses GPU if available:

```python
import torch

# Check CUDA availability
if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    model = whisper.load_model("base", device="cuda")
else:
    print("Using CPU")
    model = whisper.load_model("base")
```

**Speed improvement**: 3-5x faster on GPU

### Docker GPU Support

Enable GPU in docker-compose.yml:

```yaml
backend:
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
```

Requirements:
- NVIDIA GPU with CUDA support
- nvidia-docker2 installed
- Docker version 19.03+

## Model Caching

Models are cached to avoid reloading:

```python
_model_cache = {}

def load_whisper_model(model_name="base"):
    if model_name in _model_cache:
        return _model_cache[model_name]
    
    model = whisper.load_model(model_name)
    _model_cache[model_name] = model
    return model
```

**Benefits**:
- Faster subsequent transcriptions
- Lower memory churn
- Reduced startup time

## Error Handling

### Common Issues

**1. Model Download Failure**

```python
# Error: Unable to download model
# Solution: Check internet connection, retry
```

**2. Out of Memory**

```python
# Error: CUDA out of memory
# Solutions:
# - Use smaller model (base instead of large)
# - Reduce batch size
# - Close other GPU applications
```

**3. Audio Format Not Supported**

```python
# Error: Unable to load audio file
# Solution: Convert to WAV using FFmpeg first
```

**4. Poor Transcription Quality**

Causes:
- Very low audio quality
- Heavy background noise
- Strong accents
- Technical jargon

Solutions:
- Use larger model
- Improve audio quality at recording
- Add custom vocabulary (advanced)

## Best Practices

### 1. Choose Right Model

```python
# Development/testing
WHISPER_MODEL=tiny  # Fast, good enough for testing

# Production (default)
WHISPER_MODEL=base  # Good balance

# High accuracy needs
WHISPER_MODEL=small  # or medium
```

### 2. Optimize Audio

```bash
# Reduce background noise (optional)
ffmpeg -i input.mp4 -af "highpass=f=200, lowpass=f=3000" output.wav

# Normalize volume
ffmpeg -i input.mp4 -af "loudnorm" output.wav
```

### 3. Handle Long Audio

For very long interviews (>30 minutes):

```python
# Option 1: Split into chunks
chunks = split_audio(audio_path, chunk_duration=600)  # 10-minute chunks
transcripts = [model.transcribe(chunk) for chunk in chunks]
full_transcript = " ".join([t["text"] for t in transcripts])

# Option 2: Use streaming (advanced)
# Process audio in real-time as it's recorded
```

### 4. Monitor Performance

```python
import time

start = time.time()
result = model.transcribe(audio_path)
duration = time.time() - start

logger.info(f"Transcription took {duration:.2f} seconds")
```

## Integration with Pipeline

Whisper is called in Stage 2 of the processing pipeline:

```python
# processing_service.py

async def _transcribe_audio(self, submission, audio_path):
    from app.services.whisper_service import transcribe_audio
    transcript_id = await transcribe_audio(
        submission.id, 
        audio_path, 
        self.db
    )
    return transcript_id
```

**Flow**:
1. Upload endpoint triggers background processing
2. Stage 1 extracts audio with FFmpeg
3. **Stage 2** transcribes with Whisper ← We are here
4. Transcript saved to database
5. Continue to speech analysis

## Testing

### Unit Tests

```bash
pytest tests/test_whisper.py -v
```

Tests cover:
- Successful transcription
- File not found handling
- Error handling
- Pause detection
- Filler word extraction
- Model caching

### Manual Testing

```python
# Test with sample audio
python -c "
import whisper
model = whisper.load_model('base')
result = model.transcribe('test_audio.wav')
print(result['text'])
"
```

## Troubleshooting

### "No module named 'whisper'"

```bash
pip install openai-whisper
```

### "FFmpeg not found"

```bash
# Ubuntu/Debian
apt-get install ffmpeg

# macOS
brew install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html
```

### Slow Transcription

**Check GPU availability**:
```python
import torch
print(torch.cuda.is_available())
```

**Use smaller model**:
```env
WHISPER_MODEL=tiny  # or base
```

**Enable GPU** (if available)

### Poor Quality Results

**Try larger model**:
```env
WHISPER_MODEL=small  # or medium
```

**Check audio quality**:
```bash
ffprobe audio.wav
```

**Preprocess audio**:
```bash
# Enhance speech frequencies
ffmpeg -i input.wav -af "equalizer=f=1000:width_type=h:width=200:g=3" output.wav
```

## Advanced Usage

### Custom Vocabulary

For domain-specific terms:

```python
# Whisper doesn't support custom vocabulary directly
# But you can post-process the transcript

tech_terms = {
    "rest api": "REST API",
    "node js": "Node.js",
    "sequel": "SQL"
}

for wrong, correct in tech_terms.items():
    transcript = transcript.replace(wrong, correct)
```

### Language Forcing

Force specific language instead of auto-detection:

```python
result = model.transcribe("audio.wav", language="en")
```

### Temperature Sampling

Adjust randomness for creative vs. deterministic output:

```python
# More deterministic (default: 0.0)
result = model.transcribe("audio.wav", temperature=0.0)

# More diverse (less recommended for transcription)
result = model.transcribe("audio.wav", temperature=0.8)
```

## Comparison with Alternatives

| Feature | Whisper | Google Speech-to-Text | AWS Transcribe |
|---------|---------|----------------------|----------------|
| **Cost** | Free | $0.006/15s | $0.024/min |
| **Privacy** | Local | Cloud | Cloud |
| **Latency** | 1-3 min | 5-10 sec | 10-30 sec |
| **Accuracy** | Excellent | Excellent | Excellent |
| **Languages** | 99 | 125+ | 100+ |
| **Offline** | Yes | No | No |

**Why we chose Whisper**:
- No cost per transcription
- Complete privacy (local processing)
- No API dependencies
- Sufficient accuracy for our use case

## Resources

- [Whisper GitHub](https://github.com/openai/whisper)
- [Whisper Paper](https://arxiv.org/abs/2212.04356)
- [Model Card](https://github.com/openai/whisper/blob/main/model-card.md)
- [Supported Languages](https://github.com/openai/whisper/blob/main/whisper/tokenizer.py)

## Future Enhancements

1. **Real-time Transcription**: Stream audio as it's recorded
2. **Speaker Diarization**: Identify multiple speakers
3. **Custom Fine-tuning**: Train on domain-specific data
4. **Confidence Scores**: Add word-level confidence
5. **Punctuation Enhancement**: Improve punctuation with post-processing

