## Video Submission API Documentation

## Overview

The Video Submission API handles uploading video interview responses, managing submissions, and providing access to user's submission history. All endpoints require JWT authentication.

## Security & Access Control

- Users can only upload videos to their own account
- Users can only view and manage their own submissions
- Attempting to access another user's submission returns 403 Forbidden
- Video files are stored with user-specific naming to prevent conflicts

## Supported Video Formats

**Allowed Extensions:**
- `.mp4` (recommended)
- `.webm`
- `.mov`
- `.avi`
- `.mkv`

**Allowed MIME Types:**
- `video/mp4`
- `video/webm`
- `video/quicktime`
- `video/x-msvideo`
- `video/x-matroska`

**File Size Limit:** 100MB (default, configurable via `MAX_UPLOAD_SIZE`)

## API Endpoints

### 1. Upload Video

**Endpoint**: `POST /api/submissions/upload`

**Authentication**: Required

**Content-Type**: `multipart/form-data`

**Form Data**:
- `question_id` (required): ID of the interview question being answered
- `video` (required): Video file to upload

**Example Request** (curl):
```bash
curl -X POST "http://localhost:8000/api/submissions/upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "question_id=1" \
  -F "video=@/path/to/interview_response.mp4"
```

**Example Request** (JavaScript):
```javascript
const formData = new FormData();
formData.append('question_id', questionId);
formData.append('video', videoFile);

const response = await fetch('/api/submissions/upload', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`
  },
  body: formData
});
```

**Response** (201 Created):
```json
{
  "submission_id": 42,
  "message": "Video uploaded successfully. Processing will begin shortly.",
  "status": "uploaded"
}
```

**What Happens After Upload:**
1. File is validated (format, size)
2. Unique filename is generated
3. File is saved to storage
4. Video duration is extracted (if FFmpeg available)
5. Submission record is created in database
6. Processing job is initialized
7. Background processing begins (covered in later sections)

**Error Responses:**
- `400 Bad Request`: Invalid file type or format
- `404 Not Found`: Question ID doesn't exist
- `413 Request Entity Too Large`: File exceeds maximum size
- `500 Internal Server Error`: Upload processing failed

---

### 2. List User Submissions

**Endpoint**: `GET /api/submissions/`

**Authentication**: Required

**Query Parameters:**
- `limit` (optional): Number of submissions to return (default: 50)
- `offset` (optional): Number of submissions to skip (default: 0)

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/submissions/?limit=20&offset=0" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
[
  {
    "id": 42,
    "question_id": 1,
    "status": "completed",
    "submitted_at": "2024-01-15T10:30:00",
    "video_duration": 125
  },
  {
    "id": 41,
    "question_id": 5,
    "status": "processing",
    "submitted_at": "2024-01-14T15:20:00",
    "video_duration": 180
  }
]
```

**Note**: Results are ordered by submission date (most recent first).

---

### 3. Get Submission Details

**Endpoint**: `GET /api/submissions/{submission_id}`

**Authentication**: Required

**Path Parameters:**
- `submission_id`: Unique identifier of the submission

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/submissions/42" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
{
  "id": 42,
  "user_id": 10,
  "question_id": 1,
  "video_filename": "10_a1b2c3d4e5f6_interview_response.mp4",
  "video_duration": 125,
  "file_size": 15728640,
  "status": "completed",
  "submitted_at": "2024-01-15T10:30:00",
  "processing_started_at": "2024-01-15T10:30:05",
  "processing_completed_at": "2024-01-15T10:33:20"
}
```

**Error Responses:**
- `404 Not Found`: Submission doesn't exist
- `403 Forbidden`: Submission belongs to another user

---

### 4. Delete Submission

**Endpoint**: `DELETE /api/submissions/{submission_id}`

**Authentication**: Required

**Path Parameters:**
- `submission_id`: Unique identifier of the submission to delete

**Example Request**:
```bash
curl -X DELETE "http://localhost:8000/api/submissions/42" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (204 No Content): Empty response body

**What Gets Deleted:**
1. Video file from storage
2. Transcript record
3. Speech analysis record
4. Video analysis record
5. Assessment report
6. Processing job record
7. Submission record

**Note**: This operation is permanent and cannot be undone.

**Error Responses:**
- `404 Not Found`: Submission doesn't exist
- `403 Forbidden`: Submission belongs to another user

---

### 5. Get Submissions by Question

**Endpoint**: `GET /api/submissions/question/{question_id}/submissions`

**Authentication**: Required

**Path Parameters:**
- `question_id`: ID of the interview question

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/submissions/question/1/submissions" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
[
  {
    "id": 42,
    "question_id": 1,
    "status": "completed",
    "submitted_at": "2024-01-15T10:30:00",
    "video_duration": 125
  },
  {
    "id": 35,
    "question_id": 1,
    "status": "completed",
    "submitted_at": "2024-01-10T14:15:00",
    "video_duration": 115
  }
]
```

**Use Case**: Track multiple attempts at the same question to compare performance over time.

---

### 6. Get Submission Statistics

**Endpoint**: `GET /api/submissions/stats/summary`

**Authentication**: Required

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/submissions/stats/summary" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
{
  "total_submissions": 25,
  "by_status": {
    "uploaded": 2,
    "processing": 1,
    "completed": 20,
    "failed": 2
  }
}
```

**Use Case**: Display dashboard statistics showing user's overall progress and activity.

---

## Submission Status Lifecycle

Submissions progress through the following statuses:

```
uploaded → processing → completed
                ↓
              failed
```

**Status Descriptions:**

| Status | Description |
|--------|-------------|
| `uploaded` | Video has been uploaded and saved, waiting for processing to start |
| `processing` | AI analysis pipeline is currently running |
| `completed` | Analysis complete, report is available |
| `failed` | Processing encountered an error |

---

## File Storage

### Storage Path

Videos are stored in the configured `UPLOAD_DIR` (default: `/app/videos`)

### Filename Format

Files are saved with a unique name to prevent conflicts:

```
{user_id}_{unique_uuid}_{original_filename}
```

**Example:**
```
10_a1b2c3d4e5f6_my_interview_response.mp4
```

**Benefits:**
- Prevents filename collisions
- Easy to identify file owner
- Maintains original filename for reference

### Storage Security

- Files are only accessible through authenticated API endpoints
- No direct file serving (prevents unauthorized access)
- User-specific naming prevents cross-user access
- Deleted submissions remove files immediately

---

## Upload Best Practices

### Client-Side

1. **Validate Before Upload**
   ```javascript
   function validateVideo(file) {
     const allowedTypes = ['video/mp4', 'video/webm', 'video/quicktime'];
     const maxSize = 100 * 1024 * 1024; // 100MB
     
     if (!allowedTypes.includes(file.type)) {
       throw new Error('Invalid file type');
     }
     
     if (file.size > maxSize) {
       throw new Error('File too large');
     }
   }
   ```

2. **Show Upload Progress**
   ```javascript
   const xhr = new XMLHttpRequest();
   
   xhr.upload.addEventListener('progress', (e) => {
     const percent = (e.loaded / e.total) * 100;
     updateProgressBar(percent);
   });
   
   xhr.open('POST', '/api/submissions/upload');
   xhr.setRequestHeader('Authorization', `Bearer ${token}`);
   xhr.send(formData);
   ```

3. **Handle Errors Gracefully**
   ```javascript
   try {
     const response = await uploadVideo(file, questionId);
     showSuccess('Upload complete! Processing started.');
     redirectToStatus(response.submission_id);
   } catch (error) {
     if (error.status === 413) {
       showError('File is too large. Maximum size is 100MB.');
     } else if (error.status === 400) {
       showError('Invalid file format. Please upload MP4 or WebM.');
     } else {
       showError('Upload failed. Please try again.');
     }
   }
   ```

### Server-Side Considerations

1. **File Size Limits**: Adjust `MAX_UPLOAD_SIZE` in environment variables if needed

2. **Storage Capacity**: Monitor disk space in the `UPLOAD_DIR`

3. **Cleanup**: Implement periodic cleanup of failed/incomplete uploads

---

## Common Integration Patterns

### 1. Complete Upload Flow

```javascript
async function submitInterview(videoBlob, questionId) {
  // Step 1: Stop recording
  stopRecording();
  
  // Step 2: Prepare form data
  const formData = new FormData();
  formData.append('question_id', questionId);
  formData.append('video', videoBlob, 'interview_response.webm');
  
  // Step 3: Upload with progress tracking
  const response = await fetch('/api/submissions/upload', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${getToken()}`
    },
    body: formData
  });
  
  if (!response.ok) {
    throw new Error('Upload failed');
  }
  
  const data = await response.json();
  
  // Step 4: Redirect to processing status page
  window.location.href = `/submissions/${data.submission_id}`;
}
```

### 2. Submission History Display

```javascript
async function loadSubmissionHistory() {
  const response = await fetch('/api/submissions/', {
    headers: {
      'Authorization': `Bearer ${getToken()}`
    }
  });
  
  const submissions = await response.json();
  
  submissions.forEach(submission => {
    displaySubmissionCard({
      id: submission.id,
      questionId: submission.question_id,
      status: submission.status,
      date: new Date(submission.submitted_at),
      duration: submission.video_duration
    });
  });
}
```

### 3. Retry Failed Upload

```javascript
async function retryFailedSubmission(questionId, videoFile) {
  // Check if previous upload failed
  const previousSubmissions = await fetch(
    `/api/submissions/question/${questionId}/submissions`,
    {
      headers: { 'Authorization': `Bearer ${getToken()}` }
    }
  ).then(r => r.json());
  
  const failedSubmission = previousSubmissions.find(
    s => s.status === 'failed'
  );
  
  if (failedSubmission) {
    // Delete failed submission before retrying
    await fetch(`/api/submissions/${failedSubmission.id}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${getToken()}` }
    });
  }
  
  // Upload new video
  return uploadVideo(videoFile, questionId);
}
```

---

## Error Handling

### Client-Side Error Handling

```javascript
async function handleUpload(file, questionId) {
  try {
    const response = await uploadVideo(file, questionId);
    return response;
  } catch (error) {
    switch (error.status) {
      case 400:
        return { error: 'Invalid file format or parameters' };
      case 401:
        return { error: 'Please log in again', redirect: '/login' };
      case 404:
        return { error: 'Question not found' };
      case 413:
        return { error: 'File is too large (max 100MB)' };
      case 500:
        return { error: 'Server error. Please try again later.' };
      default:
        return { error: 'Upload failed. Please check your connection.' };
    }
  }
}
```

### Server-Side Error Recovery

The API includes automatic cleanup for failed uploads:

- If database transaction fails, uploaded file is deleted
- If file save fails, no database record is created
- Orphaned files can be cleaned up with periodic maintenance

---

## Testing

Run submission API tests:

```bash
cd backend
pytest tests/test_submissions.py -v
```

Test coverage includes:
- Successful video upload
- File validation (type, size)
- Authentication requirements
- Listing submissions
- Getting specific submissions
- Access control (user isolation)
- Deletion
- Statistics

---

## Performance Considerations

1. **Chunked Upload**: Large files are read in 1MB chunks to avoid memory issues

2. **Async Processing**: File upload is asynchronous, allowing concurrent requests

3. **Database Indexing**: Submissions are indexed by user_id and submission date

4. **Pagination**: Use limit/offset to avoid loading all submissions at once

---

## Monitoring & Maintenance

### Monitor These Metrics

- Upload success rate
- Average upload time
- Storage disk usage
- Failed upload count
- Processing queue length

### Periodic Maintenance Tasks

1. **Clean up orphaned files** (files without database records)
2. **Archive old submissions** (optionally move to cold storage)
3. **Delete failed uploads** (after a grace period)
4. **Monitor disk space** and alert when low

---

## Example: Complete Video Recording & Upload Component

```javascript
class VideoRecorder {
  constructor(questionId) {
    this.questionId = questionId;
    this.mediaRecorder = null;
    this.chunks = [];
  }
  
  async startRecording() {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: true,
      audio: true
    });
    
    this.mediaRecorder = new MediaRecorder(stream, {
      mimeType: 'video/webm'
    });
    
    this.mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) {
        this.chunks.push(e.data);
      }
    };
    
    this.mediaRecorder.start();
  }
  
  stopRecording() {
    return new Promise((resolve) => {
      this.mediaRecorder.onstop = () => {
        const blob = new Blob(this.chunks, { type: 'video/webm' });
        resolve(blob);
      };
      
      this.mediaRecorder.stop();
      this.mediaRecorder.stream.getTracks().forEach(track => track.stop());
    });
  }
  
  async uploadRecording() {
    const videoBlob = await this.stopRecording();
    
    const formData = new FormData();
    formData.append('question_id', this.questionId);
    formData.append('video', videoBlob, 'interview_response.webm');
    
    const response = await fetch('/api/submissions/upload', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      },
      body: formData
    });
    
    if (!response.ok) {
      throw new Error('Upload failed');
    }
    
    return response.json();
  }
}
```

