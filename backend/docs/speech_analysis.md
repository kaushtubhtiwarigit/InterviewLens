# Speech Analysis Documentation

## Overview

The Speech Analysis module uses spaCy NLP (Natural Language Processing) to analyze communication patterns, vocabulary usage, and speech quality from interview transcripts.

## What We Analyze

### 1. Speaking Speed (Words Per Minute)

**Calculation**:
```python
WPM = (total_words / duration_seconds) * 60
```

**Optimal Range**: 120-150 WPM

| WPM Range | Interpretation |
|-----------|----------------|
| < 100 | Too slow, may lose listener engagement |
| 100-120 | Slightly slow but clear |
| **120-150** | **Optimal - clear and engaging** |
| 150-180 | Fast but still comprehensible |
| > 180 | Too fast, may be hard to follow |

**Example**:
- 150 words in 60 seconds = 150 WPM ✓ Optimal
- 200 words in 60 seconds = 200 WPM ✗ Too fast

### 2. Filler Words

**Detected Filler Words**:
- Sounds: um, uh, er, ah
- Phrases: like, you know, I mean
- Qualifiers: sort of, kind of
- Intensifiers: actually, basically, literally
- Discourse markers: right, okay, so

**Analysis**:
```python
filler_ratio = filler_word_count / total_words
```

**Guidelines**:
- < 3%: Excellent, minimal fillers
- 3-5%: Good, acceptable level
- 5-10%: Noticeable, could improve
- > 10%: Excessive, detracts from message

**Example**:
> "Um, so I think, like, the answer is, you know, actually quite simple."

Fillers detected: um (1), so (1), like (1), you know (1), actually (1) = 5 fillers out of 14 words = 35.7% ✗

### 3. Sentence Structure

**Metrics**:
- **Sentence count**: Total number of sentences
- **Average length**: Words per sentence
- **Longest/shortest**: Range of sentence lengths

**Optimal Sentence Length**: 15-20 words

| Length | Assessment |
|--------|------------|
| < 8 words | Too short, choppy |
| 8-15 words | Short, clear |
| **15-20 words** | **Optimal** |
| 20-30 words | Long but manageable |
| > 30 words | Too long, hard to follow |

**Example**:
```
Short sentences are good. But they can be choppy. This feels disconnected.
```
Average: 5 words ✗ Too short

```
The answer involves considering multiple factors including technical requirements, business constraints, and user experience, which all need to be carefully balanced to achieve the optimal solution.
```
Single sentence: 29 words ✗ Too long

### 4. Vocabulary Analysis

**Metrics**:

**a) Unique Word Count**
- Total number of distinct words used
- Higher = more varied vocabulary

**b) Vocabulary Complexity**
```python
complexity = unique_words / total_words
```

| Complexity | Interpretation |
|------------|----------------|
| < 0.3 | Very repetitive |
| 0.3-0.4 | Below average |
| **0.4-0.6** | **Good variety** |
| 0.6-0.8 | Excellent variety |
| > 0.8 | Unusual (may indicate reading) |

**c) Lexical Diversity (Type-Token Ratio)**
- Same as vocabulary complexity
- Measures richness of language

**Example**:
```
Text: "This is a test. This is another test. Test is test."
Total words: 12
Unique words: 5 (this, is, a, test, another)
Complexity: 5/12 = 0.42 ✓ Good
```

### 5. Repeated Phrases

**Detection**:
- Looks for 2-4 word phrases
- Counts repetitions
- Identifies patterns

**Common Patterns**:
- "I think that..."
- "In my opinion..."
- "What I mean is..."
- "You see, the thing is..."

**Example**:
```
I think this is good. I think this works well. I think so.
```
Repeated: "i think" (3 times)

**Interpretation**:
- Some repetition is natural
- Excessive repetition indicates verbal habits
- Can be distracting to listeners

### 6. Key Topics

**Extraction Method**:
- Uses spaCy noun phrase detection
- Identifies main subjects discussed
- Ranks by frequency

**Example**:
```
Text: "Database design requires careful planning. The database schema must be normalized. Database performance depends on indexing."
```
Key topics: database design, database schema, database performance, careful planning, indexing

**Use Cases**:
- Verify answer relevance to question
- Identify main discussion points
- Check coverage of topic

### 7. Named Entities

**Entity Types Detected**:
- **PERSON**: People, including fictional
- **ORG**: Companies, agencies, institutions
- **GPE**: Countries, cities, states
- **DATE**: Absolute or relative dates/periods
- **PRODUCT**: Objects, vehicles, foods, etc.
- **TECH**: Technologies, programming languages

**Example**:
```
Text: "At Google, we used Python and TensorFlow to build systems deployed in California."
```
Entities:
- Google (ORG)
- Python (PRODUCT/TECH)
- TensorFlow (PRODUCT/TECH)
- California (GPE)

## Implementation

### spaCy Pipeline

```python
import spacy

# Load English model
nlp = spacy.load("en_core_web_sm")

# Process text
doc = nlp(transcript_text)

# Access components
for token in doc:
    print(token.text, token.pos_, token.dep_)

for sent in doc.sents:
    print(sent.text)

for ent in doc.ents:
    print(ent.text, ent.label_)
```

### Model Selection

**en_core_web_sm**:
- **Size**: ~12MB
- **Speed**: Fast
- **Accuracy**: Good for basic NLP
- **Used by**: InterviewLens (default)

**Alternatives**:
- `en_core_web_md`: Medium model, better accuracy
- `en_core_web_lg`: Large model, best accuracy
- `en_core_web_trf`: Transformer-based, highest accuracy

### Installation

```bash
# Install spaCy
pip install spacy

# Download English model
python -m spacy download en_core_web_sm
```

Included in `requirements.txt` and Dockerfile.

## Communication Score

### Calculation

The communication score (0-100) considers multiple factors:

```python
def calculate_communication_score(analysis):
    score = 100.0
    
    # Speaking speed
    if wpm < 100:
        score -= 10
    elif wpm > 180:
        score -= 15
    elif 120 <= wpm <= 150:
        score += 5  # Bonus
    
    # Filler words
    filler_ratio = filler_count / total_words
    if filler_ratio > 0.05:
        score -= min(20, filler_ratio * 100)
    
    # Vocabulary complexity
    if complexity > 0.5:
        score += 10
    elif complexity < 0.3:
        score -= 5
    
    # Sentence length
    if 15 <= avg_length <= 20:
        score += 5
    elif avg_length > 30:
        score -= 10
    elif avg_length < 8:
        score -= 5
    
    return max(0, min(100, score))
```

### Score Interpretation

| Score | Level | Description |
|-------|-------|-------------|
| 90-100 | Excellent | Professional communication |
| 80-89 | Very Good | Minor improvements possible |
| 70-79 | Good | Acceptable with room to grow |
| 60-69 | Fair | Noticeable issues |
| < 60 | Needs Work | Significant improvement needed |

## Performance

### Processing Time

For a 2-minute transcript (~250 words):

| Component | Time |
|-----------|------|
| spaCy processing | 0.5-1 second |
| Sentence analysis | 0.1 seconds |
| Vocabulary analysis | 0.1 seconds |
| Repeated phrases | 0.2 seconds |
| **Total** | **~1-2 seconds** |

### Memory Usage

- spaCy model: ~100MB RAM
- Document processing: Minimal (<10MB)

## Best Practices

### 1. Model Caching

```python
# Cache loaded model globally
_nlp_model = None

def load_spacy_model():
    global _nlp_model
    if _nlp_model is None:
        _nlp_model = spacy.load("en_core_web_sm")
    return _nlp_model
```

**Benefits**:
- Avoid reloading model (saves 1-2 seconds per analysis)
- Lower memory usage
- Faster processing

### 2. Batch Processing

For multiple transcripts:

```python
# Process in batch
docs = nlp.pipe(transcripts)
for doc in docs:
    analyze(doc)
```

**Advantages**:
- 2-3x faster than individual processing
- Better resource utilization

### 3. Disable Unused Components

If you don't need certain features:

```python
nlp = spacy.load("en_core_web_sm", disable=["ner"])
```

**Speeds up processing** by skipping unnecessary steps.

## Integration with Pipeline

Speech analysis is Stage 3 of the processing pipeline:

```python
# processing_service.py

async def _analyze_speech(self, submission, transcript_id):
    from app.services.speech_service import analyze_speech
    analysis_id = await analyze_speech(
        submission.id,
        transcript_id,
        self.db
    )
    return analysis_id
```

**Flow**:
1. Whisper completes transcription
2. Transcript saved to database
3. **Speech analysis begins** ← We are here
4. spaCy processes transcript
5. Metrics calculated and saved
6. Continue to video analysis

## Testing

Run tests:

```bash
pytest tests/test_speech_analysis.py -v
```

Test coverage:
- WPM calculation
- Filler word detection
- Sentence structure analysis
- Vocabulary metrics
- Repeated phrase detection
- Communication score calculation
- Model caching
- End-to-end analysis

## Common Issues

### "Can't find model 'en_core_web_sm'"

```bash
python -m spacy download en_core_web_sm
```

Or rebuild Docker image to include it.

### Poor Vocabulary Scores

**Cause**: Very short transcripts

**Solution**: Consider transcript length in scoring

```python
if word_count < 50:
    # Apply different thresholds for short answers
    pass
```

### High Filler Word Count

**False Positives**: Words like "so", "right", "actually" can be used appropriately

**Solution**: Context-aware filtering (advanced)

```python
# Check if "so" is used as conjunction vs. filler
if token.dep_ == "mark":  # Subordinating conjunction
    # Not a filler
    pass
```

## Advanced Features

### Custom Filler Words

Add domain-specific or language-specific fillers:

```python
custom_fillers = ["well", "anyway", "honestly"]
all_fillers = default_fillers + custom_fillers
```

### Semantic Similarity

Compare answer to question using word vectors:

```python
question_doc = nlp(question_text)
answer_doc = nlp(answer_text)

similarity = question_doc.similarity(answer_doc)
```

### Sentiment Analysis

Detect emotional tone (requires additional model):

```python
from spacytextblob.spacytextblob import SpacyTextBlob

nlp.add_pipe("spacytextblob")
doc = nlp(text)

print(doc._.polarity)  # -1 to 1
print(doc._.subjectivity)  # 0 to 1
```

## Limitations

### What We DON'T Analyze

- **Pronunciation**: spaCy works on text, not audio
- **Intonation**: Rising/falling tones
- **Emotion from speech**: Requires audio analysis
- **Accent strength**: Not detectable from text
- **Hesitations/restarts**: Lost in transcription

For these, use the original audio or video analysis.

### Transcription Errors

Poor Whisper transcription affects spaCy analysis:

```
Actual: "I think the SQL database..."
Transcribed: "I think the sequel database..."
```

**Impact**: Wrong named entity detection, vocabulary issues

**Mitigation**: Use better Whisper model, post-process common errors

## Examples

### Example 1: Excellent Communication

```
Transcript: "Database normalization is essential for maintaining data integrity. 
It involves organizing tables to reduce redundancy. The first normal form requires 
atomic values, while the third normal form eliminates transitive dependencies. 
This systematic approach ensures efficient data management."
```

**Analysis**:
- WPM: 135 ✓
- Filler words: 0 ✓
- Avg sentence length: 16 ✓
- Vocabulary complexity: 0.68 ✓
- **Score: 95/100**

### Example 2: Needs Improvement

```
Transcript: "Um, so like, the thing about databases is, you know, they store data. 
And, um, you can like query them. So basically, um, that's it."
```

**Analysis**:
- WPM: 110 (OK)
- Filler words: 7 out of 25 = 28% ✗
- Avg sentence length: 8 ✗
- Vocabulary complexity: 0.52 ✓
- **Score: 55/100**

## Resources

- [spaCy Documentation](https://spacy.io/)
- [spaCy 101 Guide](https://spacy.io/usage/spacy-101)
- [Linguistic Features](https://spacy.io/usage/linguistic-features)
- [Processing Pipelines](https://spacy.io/usage/processing-pipelines)

## Future Enhancements

1. **Answer Relevance**: Compare semantically to question
2. **Technical Term Detection**: Identify domain-specific vocabulary
3. **Grammar Checking**: Detect grammatical errors
4. **Readability Scores**: Flesch-Kincaid, Gunning Fog
5. **Topic Modeling**: Cluster similar responses
6. **Confidence Scoring**: Word-level confidence from Whisper

