# Reports and History API

## Overview

The Reports API provides comprehensive access to assessment reports and interview history. Users can retrieve detailed feedback, track performance over time, compare assessments, and analyze trends.

## Endpoints

### 1. Get Assessment Report

```http
GET /api/reports/{assessment_id}
```

Retrieve a specific assessment report by ID.

**Authentication:** Required (JWT Bearer token)

**Path Parameters:**
- `assessment_id` (integer): ID of the assessment report

**Response:** `AssessmentReportResponse`

```json
{
  "id": 123,
  "submission_id": 456,
  "overall_summary": "Strong performance with clear communication...",
  "overall_score": 85.5,
  "answer_quality_score": 82.0,
  "communication_score": 87.0,
  "presentation_score": 88.0,
  "answer_quality_feedback": "Well-structured response addressing all key points...",
  "communication_feedback": "Clear articulation with minimal filler words...",
  "presentation_feedback": "Good lighting and professional appearance...",
  "strengths": [
    "Clear and concise explanations",
    "Good use of technical terminology",
    "Confident delivery"
  ],
  "improvements": [
    "Could provide more specific examples",
    "Reduce speaking pace slightly"
  ],
  "recommendations": [
    "Practice with real-world scenarios",
    "Work on maintaining consistent eye contact"
  ],
  "generated_at": "2024-01-15T10:30:00Z"
}
```

**Errors:**
- `404`: Assessment not found
- `403`: Access denied (assessment belongs to another user)
- `401`: Authentication required

**Example:**
```javascript
const response = await fetch('/api/reports/123', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});
const assessment = await response.json();
```

---

### 2. Get Detailed Assessment with Metrics

```http
GET /api/reports/{assessment_id}/detailed
```

Retrieve assessment report with all underlying analysis metrics.

**Authentication:** Required

**Path Parameters:**
- `assessment_id` (integer): ID of the assessment report

**Response:** `AssessmentWithMetrics`

```json
{
  "assessment": {
    "id": 123,
    "submission_id": 456,
    "overall_summary": "...",
    "overall_score": 85.5,
    ...
  },
  "metrics": {
    "transcript_language": "en",
    "transcript_duration": 120.5,
    "transcript_word_count": 250,
    "words_per_minute": 125,
    "filler_word_count": 8,
    "filler_word_percentage": 3.2,
    "unique_word_count": 180,
    "vocabulary_complexity": 8.5,
    "sentence_count": 12,
    "average_sentence_length": 20.8,
    "total_frames": 3600,
    "frames_analyzed": 120,
    "face_visibility_percentage": 92.0,
    "average_brightness": 145.0,
    "lighting_quality": "good",
    "frame_stability_score": 88.0,
    "named_entities": [
      {"text": "Python", "label": "PRODUCT"},
      {"text": "Google", "label": "ORG"}
    ],
    "key_topics": ["programming", "algorithms", "optimization"]
  },
  "submission_id": 456,
  "question_text": "Explain your approach to optimizing database queries.",
  "question_category": "technical",
  "question_difficulty": "hard"
}
```

**Use Cases:**
- Detailed performance analysis
- Metric-by-metric review
- Understanding AI assessment reasoning
- Exporting data for external analysis

**Errors:**
- `404`: Assessment or related data not found
- `403`: Access denied

---

### 3. Get Assessment by Submission

```http
GET /api/reports/submission/{submission_id}
```

Retrieve the assessment report for a specific video submission.

**Authentication:** Required

**Path Parameters:**
- `submission_id` (integer): ID of the video submission

**Response:** `AssessmentReportResponse` (same as endpoint #1)

**Use Cases:**
- Checking if assessment is ready after upload
- Direct navigation from submission to report
- WebSocket completion callback

**Errors:**
- `404`: Submission not found or assessment not yet generated
- `403`: Access denied

**Example:**
```javascript
// After receiving WebSocket "processing_complete" message
const response = await fetch(`/api/reports/submission/${submissionId}`, {
  headers: { 'Authorization': `Bearer ${token}` }
});
const report = await response.json();
// Navigate to report page
```

---

### 4. Get Assessment History

```http
GET /api/reports/history/list
```

Retrieve paginated assessment history with filters.

**Authentication:** Required

**Query Parameters:**
- `category` (string, optional): Filter by question category
- `difficulty` (string, optional): Filter by question difficulty  
- `min_score` (float, optional): Minimum overall score (0-100)
- `max_score` (float, optional): Maximum overall score (0-100)
- `start_date` (datetime, optional): Filter assessments after this date
- `end_date` (datetime, optional): Filter assessments before this date
- `limit` (integer, optional): Number of results (1-100, default 50)
- `offset` (integer, optional): Pagination offset (default 0)

**Response:** `List[AssessmentSummary]`

```json
[
  {
    "id": 123,
    "submission_id": 456,
    "overall_score": 85.5,
    "answer_quality_score": 82.0,
    "communication_score": 87.0,
    "presentation_score": 88.0,
    "generated_at": "2024-01-15T10:30:00Z",
    "question_text": "Explain your approach...",
    "question_category": "technical"
  },
  {
    "id": 122,
    "submission_id": 455,
    "overall_score": 78.0,
    ...
  }
]
```

**Sorting:** Results are sorted by `generated_at` descending (newest first)

**Example Queries:**

```bash
# Get all assessments (default limit 50)
GET /api/reports/history/list

# Get technical questions only
GET /api/reports/history/list?category=technical

# Get high-scoring assessments (>80)
GET /api/reports/history/list?min_score=80

# Get assessments from last month
GET /api/reports/history/list?start_date=2024-01-01T00:00:00Z

# Pagination: second page, 20 per page
GET /api/reports/history/list?limit=20&offset=20

# Combined filters
GET /api/reports/history/list?category=behavioral&difficulty=hard&min_score=75
```

**Use Cases:**
- Interview history page
- Performance dashboard
- Category-specific review
- Progress tracking over time

---

### 5. Get User Statistics

```http
GET /api/reports/statistics/summary
```

Retrieve comprehensive user performance statistics.

**Authentication:** Required

**Response:** `UserStatistics`

```json
{
  "total_submissions": 25,
  "total_assessments": 20,
  "average_overall_score": 82.5,
  "average_answer_quality": 80.0,
  "average_communication": 83.0,
  "average_presentation": 85.0,
  "recent_scores": [85.5, 82.0, 88.5, 79.0, 90.0, 83.5, 86.0, 81.0, 87.5, 84.0],
  "categories_attempted": {
    "technical": 12,
    "behavioral": 5,
    "problem_solving": 3
  },
  "best_category": "technical",
  "best_category_score": 85.2,
  "difficulties_attempted": {
    "easy": 5,
    "medium": 10,
    "hard": 5
  },
  "first_assessment_date": "2023-12-01T10:00:00Z",
  "last_assessment_date": "2024-01-15T10:30:00Z"
}
```

**Data Included:**
- **Totals**: Submissions and assessments count
- **Averages**: Overall, answer quality, communication, presentation scores
- **Trends**: Recent scores (last 10 assessments)
- **Breakdown**: Attempts by category and difficulty
- **Best Performance**: Highest-scoring category
- **Timeline**: First and last assessment dates

**Use Cases:**
- Dashboard overview
- Progress visualization
- Identifying strengths and weaknesses
- Goal setting and tracking

**Example:**
```javascript
const response = await fetch('/api/reports/statistics/summary', {
  headers: { 'Authorization': `Bearer ${token}` }
});
const stats = await response.json();

// Display on dashboard
console.log(`Average Score: ${stats.average_overall_score}`);
console.log(`Best Category: ${stats.best_category}`);
console.log(`Total Attempts: ${stats.total_assessments}`);
```

---

### 6. Compare Assessments

```http
GET /api/reports/compare/{assessment_id1}/{assessment_id2}
```

Compare two assessment reports to track improvement.

**Authentication:** Required

**Path Parameters:**
- `assessment_id1` (integer): First assessment ID (baseline)
- `assessment_id2` (integer): Second assessment ID (comparison)

**Response:** `ComparisonResponse`

```json
{
  "assessment1_id": 120,
  "assessment2_id": 125,
  "overall_score_diff": 7.5,
  "answer_quality_diff": 5.0,
  "communication_diff": 8.0,
  "presentation_diff": 10.0,
  "wpm_diff": 10.0,
  "filler_word_diff": -3.5,
  "vocabulary_diff": 1.2,
  "improved_areas": [
    "Communication improved by 8.0 points",
    "Presentation improved by 10.0 points",
    "Reduced filler words by 3.5%",
    "Vocabulary complexity improved by 1.2"
  ],
  "declined_areas": [],
  "recommendations": [
    "Great progress! Keep up the good work.",
    "Continue focusing on clear communication."
  ]
}
```

**Calculation:** 
- Positive differences indicate improvement (assessment2 > assessment1)
- Negative differences indicate decline
- Thresholds for significant changes:
  - Scores: ±2 points
  - Filler words: ±1%
  - Vocabulary: ±0.5

**Use Cases:**
- Track improvement over time
- Compare similar questions
- Identify areas of progress
- Set improvement goals

**Example:**
```javascript
// Compare most recent with first assessment
const response = await fetch(`/api/reports/compare/1/25`, {
  headers: { 'Authorization': `Bearer ${token}` }
});
const comparison = await response.json();

if (comparison.overall_score_diff > 0) {
  console.log(`You've improved by ${comparison.overall_score_diff} points!`);
}
```

**Errors:**
- `404`: One or both assessments not found
- `403`: Access denied (assessments belong to another user)

---

## Data Models

### AssessmentReportResponse

```typescript
interface AssessmentReportResponse {
  id: number;
  submission_id: number;
  overall_summary: string;
  overall_score: number;  // 0-100
  answer_quality_score: number;
  communication_score: number;
  presentation_score: number;
  answer_quality_feedback: string;
  communication_feedback: string;
  presentation_feedback: string;
  strengths: string[];
  improvements: string[];
  recommendations: string[];
  generated_at: string;  // ISO 8601 datetime
}
```

### AssessmentSummary

```typescript
interface AssessmentSummary {
  id: number;
  submission_id: number;
  overall_score: number;
  answer_quality_score: number;
  communication_score: number;
  presentation_score: number;
  generated_at: string;
  question_text: string;
  question_category: string;
}
```

### DetailedMetrics

```typescript
interface DetailedMetrics {
  // Transcript
  transcript_language: string;
  transcript_duration: number;
  transcript_word_count: number;
  
  // Speech
  words_per_minute: number;
  filler_word_count: number;
  filler_word_percentage: number;
  unique_word_count: number;
  vocabulary_complexity: number;
  sentence_count: number;
  average_sentence_length: number;
  
  // Video
  total_frames: number;
  frames_analyzed: number;
  face_visibility_percentage: number;
  average_brightness: number;
  lighting_quality: string;
  frame_stability_score: number;
  
  // Optional
  named_entities?: Array<{text: string, label: string}>;
  key_topics?: string[];
}
```

---

## Common Use Cases

### 1. Display Assessment Report

```javascript
async function loadAssessment(assessmentId) {
  const response = await fetch(`/api/reports/${assessmentId}`, {
    headers: { 'Authorization': `Bearer ${token}` }
  });
  
  if (response.ok) {
    const assessment = await response.json();
    displayReport(assessment);
  }
}

function displayReport(assessment) {
  document.getElementById('overall-score').textContent = assessment.overall_score;
  document.getElementById('summary').textContent = assessment.overall_summary;
  
  // Display strengths
  const strengthsList = document.getElementById('strengths');
  assessment.strengths.forEach(strength => {
    const li = document.createElement('li');
    li.textContent = strength;
    strengthsList.appendChild(li);
  });
}
```

### 2. Build Performance Dashboard

```javascript
async function buildDashboard() {
  const stats = await fetch('/api/reports/statistics/summary', {
    headers: { 'Authorization': `Bearer ${token}` }
  }).then(r => r.json());
  
  // Display key metrics
  document.getElementById('avg-score').textContent = stats.average_overall_score;
  document.getElementById('total-attempts').textContent = stats.total_assessments;
  document.getElementById('best-category').textContent = stats.best_category;
  
  // Plot trend chart
  plotScoresTrend(stats.recent_scores);
  
  // Category breakdown
  createCategoryChart(stats.categories_attempted);
}
```

### 3. Interview History Page

```javascript
async function loadHistory(page = 0, pageSize = 20, filters = {}) {
  const params = new URLSearchParams({
    limit: pageSize,
    offset: page * pageSize,
    ...filters
  });
  
  const response = await fetch(`/api/reports/history/list?${params}`, {
    headers: { 'Authorization': `Bearer ${token}` }
  });
  
  const history = await response.json();
  renderHistoryTable(history);
}

// Apply filters
function applyFilters() {
  const filters = {
    category: document.getElementById('category-filter').value,
    min_score: document.getElementById('min-score').value
  };
  
  loadHistory(0, 20, filters);
}
```

### 4. Progress Tracking

```javascript
async function trackProgress() {
  // Get first and latest assessments
  const history = await fetch('/api/reports/history/list?limit=100', {
    headers: { 'Authorization': `Bearer ${token}` }
  }).then(r => r.json());
  
  if (history.length >= 2) {
    const firstId = history[history.length - 1].id;
    const latestId = history[0].id;
    
    const comparison = await fetch(`/api/reports/compare/${firstId}/${latestId}`, {
      headers: { 'Authorization': `Bearer ${token}` }
    }).then(r => r.json());
    
    displayProgress(comparison);
  }
}
```

---

## Security

### Authentication

All endpoints require JWT authentication via Bearer token:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

### Authorization

- Users can only access their own assessments
- Submission ownership is verified on every request
- Cross-user access returns `403 Forbidden`

### Data Privacy

- No assessment data is shared between users
- Historical data respects user privacy
- Comparison only works for same-user assessments

---

## Performance Considerations

### Caching

Consider caching assessment reports since they don't change:

```javascript
const cache = new Map();

async function getCachedAssessment(id) {
  if (cache.has(id)) {
    return cache.get(id);
  }
  
  const assessment = await fetchAssessment(id);
  cache.set(id, assessment);
  return assessment;
}
```

### Pagination

Always use pagination for history lists:
- Default limit: 50
- Maximum limit: 100
- Use `offset` for page navigation

### Database Queries

The API uses optimized queries with:
- JOINs for related data
- Indexes on user_id, submission_id, generated_at
- Aggregation functions for statistics

---

## Error Handling

### Common Errors

```javascript
async function fetchAssessment(id) {
  try {
    const response = await fetch(`/api/reports/${id}`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    
    if (response.status === 404) {
      console.error('Assessment not found');
      return null;
    }
    
    if (response.status === 403) {
      console.error('Access denied');
      redirectToLogin();
      return null;
    }
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error('Failed to fetch assessment:', error);
    return null;
  }
}
```

---

## Testing

### Unit Tests

Located in `tests/test_reports.py`:
- 15 test cases covering all endpoints
- Authentication and authorization tests
- Filter and pagination tests
- Comparison logic tests

**Run tests:**
```bash
cd backend
pytest tests/test_reports.py -v
```

### Manual Testing

```bash
# Get assessment
curl -H "Authorization: Bearer TOKEN" \
  http://localhost:8000/api/reports/1

# Get history with filters
curl -H "Authorization: Bearer TOKEN" \
  "http://localhost:8000/api/reports/history/list?category=technical&min_score=80"

# Get statistics
curl -H "Authorization: Bearer TOKEN" \
  http://localhost:8000/api/reports/statistics/summary

# Compare assessments
curl -H "Authorization: Bearer TOKEN" \
  http://localhost:8000/api/reports/compare/1/5
```

---

## Future Enhancements

### Planned Features

1. **Export Reports**: PDF/CSV export of assessments
2. **Sharing**: Share reports with recruiters/mentors
3. **Benchmarking**: Compare against anonymized peer averages
4. **Goal Setting**: Track progress toward specific score targets
5. **Analytics Dashboard**: Advanced visualizations and trends
6. **Recommendations Engine**: Personalized practice suggestions

---

## References

- [Assessment Model](../app/models/assessment.py)
- [Schemas](../app/schemas/assessment.py)
- [API Implementation](../app/api/reports.py)
- [Test Suite](../tests/test_reports.py)
