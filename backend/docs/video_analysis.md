# Video Analysis Documentation

## Overview

The Video Analysis module uses OpenCV to analyze visual presentation quality from interview recordings. It focuses on **objective, measurable characteristics** rather than subjective interpretations.

## Important: What We Analyze

This system analyzes **observable visual characteristics** only:

✅ **What we analyze**:
- Face visibility and position
- Lighting conditions (brightness, consistency)
- Video quality and stability
- Frame composition

❌ **What we DON'T analyze**:
- Emotions or feelings
- Honesty or deception
- Personality traits
- Confidence levels
- Eye contact patterns (unreliable indicators)

**Why**: Facial expression analysis for personality/emotion assessment is scientifically unreliable and can introduce bias.

## Metrics Analyzed

### 1. Face Visibility

**Purpose**: Ensure the candidate is visible in the frame

**Measurement**:
```python
face_visibility_percentage = (frames_with_face / total_frames) * 100
```

**Interpretation**:

| Visibility | Assessment |
|------------|------------|
| > 90% | Excellent - consistently visible |
| 70-90% | Good - mostly visible |
| 50-70% | Fair - partially visible |
| < 50% | Poor - not consistently in frame |

**Example Scenarios**:
- ✅ **95% visible**: Candidate stays centered in frame
- ⚠️ **60% visible**: Candidate moves in and out of frame
- ❌ **30% visible**: Camera pointed wrong direction or poor positioning

**Technical Details**:
- Uses Haar Cascade face detector
- Samples every 30th frame (~1 frame per second at 30fps)
- Detects frontal faces only

---

### 2. Lighting Quality

**Purpose**: Assess if the environment has adequate lighting

**Measurements**:

**a) Average Brightness**
```python
brightness = mean(grayscale_values)  # 0-255 scale
```

**Optimal Range**: 100-180

| Brightness | Assessment |
|------------|------------|
| < 80 | Too dark |
| 80-100 | Slightly dark |
| **100-180** | **Optimal** |
| 180-200 | Slightly bright |
| > 200 | Too bright |

**b) Brightness Consistency**
```python
consistency = 1.0 - (std_deviation / 50.0)
```

| Consistency | Assessment |
|-------------|------------|
| > 0.8 | Very consistent |
| 0.6-0.8 | Good |
| 0.4-0.6 | Variable |
| < 0.4 | Highly variable |

**Example Issues**:
- ❌ **Too dark (brightness=60)**: "Please use better lighting"
- ❌ **Too bright (brightness=230)**: "May cause overexposure"
- ⚠️ **Inconsistent**: "Lighting changes during video"

---

### 3. Frame Stability

**Purpose**: Detect camera shake or excessive movement

**Measurement**:
```python
# Calculate frame-to-frame differences
diff = abs(frame[i+1] - frame[i])
stability_score = 1.0 - (mean(diff) / 50.0)  # 0-1 scale
```

**Interpretation**:

| Score | Assessment |
|-------|------------|
| > 0.9 | Very stable - minimal movement |
| 0.7-0.9 | Good - stable camera |
| 0.5-0.7 | Fair - some movement |
| < 0.5 | Poor - unstable/shaky |

**Common Causes**:
- ❌ **Low stability (0.4)**: Handheld phone, no tripod
- ✅ **High stability (0.95)**: Fixed camera position

---

### 4. Overall Video Quality

**Calculation**:
```python
video_quality = (
    face_visibility * 0.4 +      # 40% weight
    lighting_quality * 0.3 +      # 30% weight
    lighting_consistency * 0.15 + # 15% weight
    frame_stability * 0.15        # 15% weight
)
```

**Score Range**: 0.0 - 1.0

| Score | Quality |
|-------|---------|
| > 0.8 | Excellent |
| 0.6-0.8 | Good |
| 0.4-0.6 | Fair |
| < 0.4 | Poor |

---

## Implementation

### OpenCV Setup

```python
import cv2
import numpy as np

# Load video
cap = cv2.VideoCapture("video.mp4")

# Read frame
ret, frame = cap.read()

# Process frame
gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
brightness = np.mean(gray)

# Release
cap.release()
```

### Face Detection

Uses **Haar Cascade Classifier**:

```python
# Load classifier
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
)

# Detect faces
faces = face_cascade.detectMultiScale(
    gray_frame,
    scaleFactor=1.1,    # Image scale
    minNeighbors=5,     # Detection threshold
    minSize=(30, 30)    # Minimum face size
)

# faces is array of [x, y, width, height]
for (x, y, w, h) in faces:
    # Face detected at position (x, y) with size (w, h)
    pass
```

**Why Haar Cascade?**
- Fast (real-time capable)
- No GPU required
- Reliable for frontal faces
- Pre-trained, no additional models needed

**Limitations**:
- Only detects frontal faces
- Less accurate than deep learning methods
- May miss faces at extreme angles

---

### Frame Sampling

```python
def sample_video_frames(video_path, sample_rate=30):
    """Sample every Nth frame"""
    frames = []
    cap = cv2.VideoCapture(video_path)
    
    frame_count = 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        if frame_count % sample_rate == 0:
            frames.append(frame)
        
        frame_count += 1
    
    cap.release()
    return frames
```

**Sample Rate Selection**:
- **sample_rate=30**: 1 frame per second at 30fps
- **sample_rate=15**: 2 frames per second at 30fps
- **sample_rate=60**: 1 frame every 2 seconds at 30fps

**Recommendation**: sample_rate=30 (balances speed and accuracy)

---

## Performance

### Processing Time

For a 2-minute video at 30fps (3600 frames):

| Component | Time |
|-----------|------|
| Frame sampling (every 30th) | 2-3 seconds |
| Face detection (120 frames) | 2-3 seconds |
| Brightness calculation | 0.5 seconds |
| Stability analysis | 1 second |
| **Total** | **~6-8 seconds** |

### Memory Usage

- Video loading: Minimal (frames loaded one at a time)
- Frame storage: ~10-20MB for sampled frames
- Haar Cascade: ~1MB

### Optimization Tips

**1. Adjust Sample Rate**
```python
# Faster (fewer frames)
sample_rate = 60  # 1 frame every 2 seconds

# More accurate (more frames)
sample_rate = 15  # 2 frames per second
```

**2. Resize Frames for Processing**
```python
# Resize to smaller resolution for faster processing
small_frame = cv2.resize(frame, (320, 240))
```

**3. Skip Stability Analysis if Not Needed**
```python
# Stability analysis is slowest part
# Skip if only face/lighting needed
```

---

## Presentation Score

### Calculation

```python
def calculate_presentation_score(analysis):
    score = 100.0
    
    # Face visibility (most important)
    if face_visibility < 50%:
        score -= 30
    elif face_visibility < 70%:
        score -= 15
    elif consistently_visible:
        score += 5  # Bonus
    
    # Lighting quality
    if lighting_quality < 0.5:
        score -= 20
    elif lighting_quality > 0.8:
        score += 5  # Bonus
    
    # Frame stability
    if stability < 0.6:
        score -= 15
    elif stability > 0.9:
        score += 5  # Bonus
    
    # Brightness consistency
    if consistency < 0.5:
        score -= 10
    
    return max(0, min(100, score))
```

### Score Interpretation

| Score | Level | Recommendation |
|-------|-------|----------------|
| 90-100 | Excellent | Professional setup |
| 80-89 | Very Good | Minor improvements possible |
| 70-79 | Good | Acceptable for most purposes |
| 60-69 | Fair | Consider better setup |
| < 60 | Needs Work | Improve lighting/positioning |

---

## Common Issues & Solutions

### Issue 1: Face Not Detected

**Symptoms**: face_visibility_percentage = 0%

**Possible Causes**:
1. Camera pointed away from face
2. Face at extreme angle
3. Very low lighting
4. Face too small in frame

**Solutions**:
- Position camera at eye level
- Ensure face fills 20-30% of frame
- Improve lighting
- Use frontal view

---

### Issue 2: Poor Lighting

**Symptoms**: brightness < 80 or > 200

**Solutions for Too Dark**:
- Use natural light (window in front)
- Add lamp or ring light
- Avoid backlighting

**Solutions for Too Bright**:
- Reduce direct light sources
- Use curtains/blinds
- Move away from bright windows

---

### Issue 3: Unstable Video

**Symptoms**: stability_score < 0.6

**Solutions**:
- Use tripod or phone stand
- Rest device on stable surface
- Avoid handheld recording

---

### Issue 4: Inconsistent Lighting

**Symptoms**: brightness_consistency < 0.5

**Causes**:
- Moving past windows
- Auto-brightness adjustments
- Flickering lights

**Solutions**:
- Use stable lighting source
- Disable camera auto-adjust
- Record in consistent environment

---

## Integration with Pipeline

Video analysis is Stage 4 of the processing pipeline:

```python
# processing_service.py

async def _analyze_video(self, submission):
    from app.services.video_service import analyze_video_frames
    analysis_id = await analyze_video_frames(
        submission.id,
        submission.video_path,
        self.db
    )
    return analysis_id
```

**Flow**:
1. Speech analysis completes
2. **Video analysis begins** ← We are here
3. Sample frames from video
4. Detect faces in each frame
5. Calculate lighting and stability
6. Save analysis to database
7. Continue to AI assessment

---

## Testing

Run video analysis tests:

```bash
pytest tests/test_video_analysis.py -v
```

Test coverage:
- Frame sampling
- Face detection
- Brightness calculation
- Lighting assessment
- Stability analysis
- Visibility metrics
- Presentation score
- End-to-end analysis

---

## Advanced Features

### Head Pose Estimation (Future Enhancement)

Could add orientation detection:

```python
# Requires additional model (dlib or MediaPipe)
# Estimates head rotation angles
pose = estimate_head_pose(frame)
# Returns: pitch, yaw, roll angles
```

**Use Cases**:
- Detect if looking at camera
- Measure head movement patterns

### Background Analysis

Could analyze background quality:

```python
# Blur detection
variance = cv2.Laplacian(gray, cv2.CV_64F).var()
if variance < 100:
    # Blurry background (good for privacy)
    pass
```

### Multiple Face Detection

Handle group interviews:

```python
if len(faces) > 1:
    # Multiple people in frame
    # Could track specific person
    pass
```

---

## Ethical Considerations

### What We Avoid

**No Emotion Detection**: 
- Facial expression → emotion mapping is unreliable
- Can introduce bias
- Not scientifically validated for hiring

**No Micro-expression Analysis**:
- Claims of "lie detection" are pseudoscience
- Cannot reliably detect deception from facial movements

**No Attractiveness Scoring**:
- Highly subjective
- Introduces bias
- Irrelevant to job performance

### What We Report

✅ **Observable Facts**:
- "Face visible in 85% of frames"
- "Lighting is too dark (brightness=65)"
- "Camera is stable (score=0.92)"

❌ **Subjective Interpretations**:
- "Candidate appears nervous"
- "Seems untrustworthy"
- "Lacks confidence"

---

## Limitations

### Technical Limitations

1. **Frontal Face Only**: Haar Cascade only detects faces looking at camera
2. **Resolution Dependent**: Low-resolution video may miss faces
3. **Lighting Sensitive**: Extreme lighting affects detection
4. **No Tracking**: Doesn't track specific person across frames

### Contextual Limitations

1. **Cultural Differences**: Eye contact norms vary by culture
2. **Disabilities**: Visual impairments may affect metrics
3. **Environment**: Not everyone has professional setup
4. **Privacy**: Background visibility may reveal personal information

### Mitigation Strategies

1. **Don't Over-weight**: Visual metrics are only 20-30% of overall score
2. **Provide Context**: Explain what metrics mean
3. **Allow Exceptions**: Manual review for special cases
4. **User Education**: Provide setup guidelines before recording

---

## Best Practices

### For Candidates

**Before Recording**:
1. Test camera angle and lighting
2. Ensure face is visible and centered
3. Use stable surface or tripod
4. Choose well-lit, quiet space
5. Avoid backlighting (windows behind you)

**During Recording**:
1. Stay in frame
2. Look at camera
3. Avoid excessive movement
4. Maintain consistent position

### For System Administrators

**Scoring Weights**:
```python
# Don't over-emphasize visual metrics
overall_score = (
    answer_quality * 0.5 +      # Content most important
    communication * 0.3 +        # Delivery second
    presentation * 0.2           # Visual least important
)
```

**Threshold Selection**:
- Set reasonable minimums (e.g., 40% face visibility)
- Don't reject based solely on video quality
- Consider technical limitations

---

## Resources

- [OpenCV Documentation](https://docs.opencv.org/)
- [Face Detection Tutorial](https://docs.opencv.org/master/d7/d8b/tutorial_py_face_detection.html)
- [Haar Cascades](https://github.com/opencv/opencv/tree/master/data/haarcascades)
- [Video Processing Guide](https://docs.opencv.org/master/dd/d43/tutorial_py_video_display.html)

## Future Enhancements

1. **Deep Learning Detection**: Use MTCNN or RetinaFace for better accuracy
2. **Pose Estimation**: Track head orientation
3. **Background Blur**: Detect professional background
4. **Quality Metrics**: Add more sophisticated quality measures
5. **Real-time Feedback**: Provide setup guidance before recording

