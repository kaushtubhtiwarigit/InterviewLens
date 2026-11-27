# Video Recording Interface

## Overview

The video recording interface allows users to select interview questions, record video responses using their webcam and microphone, review recordings, and submit them for AI analysis. The system uses the MediaRecorder API for video capture and WebSocket for real-time processing updates.

## Components

### 1. RecordInterviewPage (`src/pages/RecordInterviewPage.tsx`)

Main component managing the entire recording workflow.

**Steps:**
1. **Select**: Choose from available interview questions
2. **Prepare**: Review question and camera setup tips
3. **Record**: Record video response with live preview
4. **Review**: Watch recording and decide to retake or submit
5. **Upload**: Upload video to backend
6. **Processing**: Monitor AI analysis progress via WebSocket

**State Management:**
- `step`: Current workflow step
- `selectedQuestion`: Chosen interview question
- `recordingTime`: Real-time recording duration
- `submissionId`: ID after successful upload
- `uploadProgress`: Upload completion percentage

**Key Features:**
- Multi-step wizard interface
- Real-time recording timer
- Video preview during recording
- Playback controls for review
- WebSocket integration for live updates
- Progress bar during processing

---

### 2. useMediaRecorder Hook (`src/hooks/useMediaRecorder.ts`)

Custom React hook for managing MediaRecorder API.

**Returns:**
```typescript
{
  isRecording: boolean;          // Currently recording
  recordedBlob: Blob | null;     // Recorded video data
  error: string | null;          // Error message if any
  stream: MediaStream | null;    // Active media stream
  startRecording: () => Promise<void>;
  stopRecording: () => void;
  resetRecording: () => void;    // Clear recorded data
  stopStream: () => void;        // Stop camera/microphone
}
```

**Media Constraints:**
```javascript
video: {
  width: { ideal: 1280 },
  height: { ideal: 720 },
  facingMode: 'user'           // Front camera on mobile
}
audio: {
  echoCancellation: true,      // Reduce echo
  noiseSuppression: true,      // Reduce background noise
  sampleRate: 44100            // High-quality audio
}
```

**Recording Format:**
- Codec: VP9 (video) + Opus (audio)
- Container: WebM
- Data collection: Every 1 second (for progressive upload potential)

**Error Handling:**
- Permission denied
- Hardware not available
- Unsupported browser/codec
- Recording interrupted

---

### 3. useWebSocket Hook (`src/hooks/useWebSocket.ts`)

Custom React hook for WebSocket connection and processing updates.

**Returns:**
```typescript
{
  connected: boolean;                    // WebSocket connection status
  lastMessage: ProcessingUpdate | null;  // Latest message received
  subscribe: (submissionId: number) => void;
  unsubscribe: (submissionId: number) => void;
}
```

**Message Types:**
```typescript
interface ProcessingUpdate {
  type: string;              // Message type
  submission_id?: number;
  stage?: string;            // Processing stage name
  progress?: number;         // 0-100 percentage
  message?: string;          // Human-readable status
  assessment_id?: number;    // Final assessment ID
  error?: string;            // Error message if failed
  timestamp: string;
}
```

**Connection:**
- URL: `ws://localhost:8000/api/ws?token=${JWT_TOKEN}`
- Automatic reconnection on disconnect (future enhancement)
- Authentication via query parameter

---

### 4. API Service (`src/services/api.ts`)

Centralized API client for backend communication.

**Methods:**

#### `getQuestions(token, filters?)`
Fetch available interview questions with optional filters.

```typescript
await api.getQuestions(token, {
  category: 'technical',
  difficulty: 'medium'
});
```

#### `getRandomQuestion(token)`
Get a random interview question.

```typescript
const question = await api.getRandomQuestion(token);
```

#### `uploadVideo(token, questionId, videoBlob)`
Upload recorded video for processing.

```typescript
const submission = await api.uploadVideo(
  token,
  questionId,
  recordedBlob
);
```

**Returns:** `VideoSubmission` with `id`, `status`, `created_at`, etc.

#### `getSubmission(token, submissionId)`
Get submission details.

#### `getAssessmentBySubmission(token, submissionId)`
Get assessment report after processing completes.

---

## User Flow

### Step 1: Question Selection

**UI:**
- Grid of question cards
- Each card shows:
  - Question text
  - Category badge (blue)
  - Difficulty badge (green)
  - Estimated time
- Click to select

**Data:**
- Fetched from `/api/questions`
- Filtered by user preferences (future)
- Sorted by popularity/difficulty (future)

### Step 2: Preparation

**UI:**
- Selected question displayed prominently
- Tips for successful recording
- Change Question button
- Start Recording button

**Tips Shown:**
- Find quiet, well-lit location
- Center yourself in frame
- Speak clearly at moderate pace
- Think before responding
- Be concise but thorough

**Camera Permission:**
- Requested when user clicks "Start Recording"
- Browser shows permission prompt
- If denied, error message shown

### Step 3: Recording

**UI:**
- Full-width video preview (black background)
- Recording indicator (red dot, pulsing)
- Timer showing elapsed time (MM:SS format)
- Question text above video
- Stop Recording button (red)

**Functionality:**
- Live video feed from camera
- Real-time audio input
- Timer updates every second
- Video preview is muted (no echo)

**Recording:**
- Starts immediately when permission granted
- Collects data in 1-second chunks
- Stored in memory until stopped
- No time limit enforced (but recommended 2-5 min)

### Step 4: Review

**UI:**
- Recorded video with playback controls
- Retake button (left)
- Submit for Analysis button (right, blue)

**Video Playback:**
- HTML5 video element with controls
- Play/pause, seek, volume
- Full-screen option
- Downloaded blob used as source

**Actions:**
- **Retake**: Clears recording, returns to Prepare step
- **Submit**: Uploads video and proceeds to Processing

### Step 5: Upload

**UI:**
- Loading spinner
- "Uploading Video..." message
- Progress indication (future enhancement)

**Process:**
- Video blob converted to FormData
- Sent to `/api/submissions/upload` via POST
- Includes JWT token and question_id
- Returns submission object with ID

**Error Handling:**
- Network failures
- File size too large
- Invalid file format
- Server errors

### Step 6: Processing

**UI:**
- Loading spinner
- "Analyzing Your Response" title
- Real-time progress bar (from WebSocket)
- Stage name (e.g., "Transcribing")
- Percentage complete (0-100%)

**WebSocket Updates:**
```javascript
{
  type: "processing_update",
  submission_id: 123,
  stage: "transcribing",
  progress: 30,
  message: "Processing: Transcribing"
}
```

**Completion:**
- Receives `processing_complete` message with `assessment_id`
- Automatically navigates to assessment report page
- Assessment ID used to fetch full report

**Failure:**
- Receives `processing_failed` message with error
- Shows alert with error details
- Returns to question selection

---

## Technical Details

### MediaRecorder API

**Browser Support:**
- Chrome/Edge: Full support
- Firefox: Full support
- Safari: 14.1+ (limited codec support)
- Mobile: iOS 14.3+, Android Chrome

**Codec Selection:**
```javascript
const mimeType = 'video/webm;codecs=vp9,opus';
if (MediaRecorder.isTypeSupported(mimeType)) {
  new MediaRecorder(stream, { mimeType });
} else {
  // Fallback to default
  new MediaRecorder(stream);
}
```

**Data Collection:**
```javascript
recorder.ondataavailable = (event) => {
  if (event.data.size > 0) {
    chunks.push(event.data);
  }
};

recorder.start(1000); // Collect every second
```

**Stopping:**
```javascript
recorder.onstop = () => {
  const blob = new Blob(chunks, { type: 'video/webm' });
  // Use blob for playback or upload
};
```

### File Upload

**FormData Construction:**
```javascript
const formData = new FormData();
formData.append('video', videoBlob, 'interview.webm');
formData.append('question_id', questionId.toString());
```

**Fetch Request:**
```javascript
await fetch('/api/submissions/upload', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`
  },
  body: formData
});
```

**Response:**
```json
{
  "id": 123,
  "question_id": 45,
  "video_filename": "user1_question45_1234567890.webm",
  "duration": 120.5,
  "status": "pending",
  "created_at": "2024-01-15T10:30:00Z"
}
```

### WebSocket Communication

**Connection:**
```javascript
const ws = new WebSocket(`ws://localhost:8000/api/ws?token=${token}`);
```

**Subscribe to Submission:**
```javascript
ws.send(JSON.stringify({
  type: 'subscribe',
  submission_id: 123
}));
```

**Receive Updates:**
```javascript
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  
  if (message.type === 'processing_update') {
    updateProgress(message.progress);
  } else if (message.type === 'processing_complete') {
    navigateToAssessment(message.assessment_id);
  }
};
```

---

## Styling

### Layout
- Max width: 4xl (56rem)
- Centered with auto margins
- Responsive padding

### Colors
- Primary: Blue 600 (#2563eb)
- Background: Gray 50 (#f9fafb)
- Cards: White with shadows
- Recording indicator: Red 600 (#dc2626)

### Components
- **Question Cards**: Hover shadow, cursor pointer
- **Video Container**: Black background, rounded corners
- **Progress Bar**: Gray background, blue fill
- **Buttons**: 
  - Primary: Blue background, white text
  - Secondary: Gray border, gray text
  - Danger: Red background (stop recording)

---

## Error Handling

### Camera/Microphone Errors

**Permission Denied:**
```
"Failed to access camera/microphone: 
Permission denied by system"
```

**Solution:** Guide user to browser settings

**Hardware Not Found:**
```
"No camera or microphone detected"
```

**Solution:** Check device connections

**Already in Use:**
```
"Camera is being used by another application"
```

**Solution:** Close other apps using camera

### Upload Errors

**File Too Large:**
```
"Upload failed: File size exceeds 100MB limit"
```

**Solution:** Record shorter video or compress

**Network Error:**
```
"Upload failed: Network request failed"
```

**Solution:** Check internet connection, retry

**Server Error:**
```
"Upload failed: Internal server error"
```

**Solution:** Try again later

### Processing Errors

**WebSocket Disconnected:**
```
"Connecting to live updates..."
```

**Solution:** Automatic reconnection attempt

**Processing Failed:**
```
"Processing failed: Audio extraction failed"
```

**Solution:** Contact support or retry upload

---

## Browser Compatibility

### Desktop
- **Chrome 90+**: ✅ Full support
- **Firefox 85+**: ✅ Full support
- **Safari 14.1+**: ⚠️ Limited codec support
- **Edge 90+**: ✅ Full support

### Mobile
- **iOS Safari 14.3+**: ⚠️ WebM not supported (use MP4)
- **Android Chrome 90+**: ✅ Full support
- **Samsung Internet**: ✅ Full support

### Fallbacks

**Safari Codec:**
```javascript
let mimeType = 'video/webm;codecs=vp9,opus';

if (!MediaRecorder.isTypeSupported(mimeType)) {
  mimeType = 'video/mp4'; // Safari fallback
}
```

---

## Performance Optimization

### Video Quality

**Current Settings:**
- Resolution: 1280x720 (720p)
- Frame rate: 30 fps (browser default)
- Bitrate: Auto (browser managed)

**Optimization:**
```javascript
video: {
  width: { ideal: 1280, max: 1920 },
  height: { ideal: 720, max: 1080 },
  frameRate: { ideal: 30, max: 60 }
}
```

### Memory Management

- Chunks collected every second
- Blob created only on stop
- Previous blobs cleaned up on retake
- Video element src revoked after upload

### Upload Optimization

**Current:** Single upload request
**Future:**
- Chunked uploads for large files
- Progress tracking
- Resume capability
- Compression before upload

---

## Future Enhancements

### 1. Practice Mode
- Record without submitting
- Self-review with no AI analysis
- Save local copy

### 2. Timer Warning
- Visual/audio alert at time limits
- Countdown display
- Auto-stop option

### 3. Multiple Takes
- Record multiple attempts
- Select best take
- Compare side-by-side

### 4. Live Feedback
- Real-time speaking pace indicator
- Filler word counter
- Volume level meter
- Face position guide

### 5. Mobile Optimizations
- Portrait mode support
- Touch-friendly controls
- Reduced quality for bandwidth
- Offline recording with later upload

### 6. Advanced Features
- Screen sharing option
- Presentation mode
- Whiteboard/drawing tools
- Code editor integration

---

## Testing

### Manual Testing

1. **Happy Path:**
   ```
   1. Click "Start New Interview"
   2. Select a question
   3. Grant camera/microphone permission
   4. Click "Start Recording"
   5. Speak for 30 seconds
   6. Click "Stop Recording"
   7. Review video playback
   8. Click "Submit for Analysis"
   9. Watch processing progress
   10. Verify navigation to assessment
   ```

2. **Permission Denied:**
   ```
   1. Start recording
   2. Deny camera permission
   3. Verify error message shown
   4. Grant permission in browser settings
   5. Retry
   ```

3. **Retake Flow:**
   ```
   1. Record a video
   2. Click "Retake"
   3. Verify recording cleared
   4. Record again
   5. Submit
   ```

4. **WebSocket Disconnect:**
   ```
   1. Start recording and upload
   2. Disconnect internet
   3. Verify "Connecting..." message
   4. Reconnect internet
   5. Verify updates resume
   ```

### Browser Testing

Test in multiple browsers:
- Chrome (Windows, Mac, Linux)
- Firefox (Windows, Mac)
- Safari (Mac, iOS)
- Edge (Windows)
- Mobile browsers (iOS Safari, Android Chrome)

---

## Troubleshooting

### "Camera not working"

1. Check browser permissions
2. Verify camera not in use by other app
3. Try different browser
4. Restart browser
5. Restart computer

### "Video not uploading"

1. Check file size (< 100MB)
2. Verify internet connection
3. Check browser console for errors
4. Try different browser
5. Contact support

### "Processing stuck"

1. Refresh page
2. Check WebSocket connection
3. Wait 5-10 minutes (processing can be slow)
4. Check backend logs
5. Verify Ollama is running

---

## References

- [MediaRecorder API](https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder)
- [getUserMedia](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)
- [WebSocket API](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket)
- [FormData](https://developer.mozilla.org/en-US/docs/Web/API/FormData)
- [WebRTC Best Practices](https://webrtc.org/getting-started/media-devices)
