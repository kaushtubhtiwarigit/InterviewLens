# Interview Questions API Documentation

## Overview

The Interview Questions API provides endpoints for browsing, filtering, and retrieving predefined interview questions. All endpoints require authentication via JWT token.

## Question Structure

Each interview question contains:

- **id**: Unique identifier
- **question_text**: The actual question text
- **category**: One of: `technical`, `behavioral`, `situational`, `general`
- **difficulty**: One of: `easy`, `medium`, `hard`
- **description**: Additional context or hints (optional)
- **expected_duration**: Expected answer length in seconds

## API Endpoints

### 1. List Questions

**Endpoint**: `GET /api/questions/`

**Authentication**: Required

**Query Parameters**:
- `category` (optional): Filter by category
- `difficulty` (optional): Filter by difficulty
- `limit` (optional): Number of questions to return (default: 20, max: 100)
- `offset` (optional): Number of questions to skip (default: 0)

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/questions/?category=technical&difficulty=medium&limit=10" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
[
  {
    "id": 1,
    "question_text": "Explain the concept of RESTful APIs and their key principles.",
    "category": "technical",
    "difficulty": "medium",
    "description": "Describe REST architecture and its principles.",
    "expected_duration": 150
  },
  {
    "id": 2,
    "question_text": "What is the difference between SQL and NoSQL databases?",
    "category": "technical",
    "difficulty": "medium",
    "description": "Compare SQL and NoSQL databases.",
    "expected_duration": 180
  }
]
```

---

### 2. Get Question by ID

**Endpoint**: `GET /api/questions/{question_id}`

**Authentication**: Required

**Path Parameters**:
- `question_id`: The unique identifier of the question

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/questions/1" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
{
  "id": 1,
  "question_text": "Explain the concept of RESTful APIs and their key principles.",
  "category": "technical",
  "difficulty": "medium",
  "description": "Describe REST architecture and its principles.",
  "expected_duration": 150
}
```

**Error Responses**:
- `404 Not Found`: Question with the specified ID doesn't exist

---

### 3. Get Random Question

**Endpoint**: `GET /api/questions/random/one`

**Authentication**: Required

**Query Parameters**:
- `category` (optional): Filter by category
- `difficulty` (optional): Filter by difficulty

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/questions/random/one?category=technical" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
{
  "id": 5,
  "question_text": "What is dependency injection and why is it useful?",
  "category": "technical",
  "difficulty": "medium",
  "description": "Explain dependency injection pattern.",
  "expected_duration": 120
}
```

**Use Case**: Useful for practice sessions or when you want to surprise yourself with a random question.

---

### 4. Get Categories

**Endpoint**: `GET /api/questions/categories`

**Authentication**: Required

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/questions/categories" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
[
  "technical",
  "behavioral",
  "situational",
  "general"
]
```

---

### 5. Get Difficulty Levels

**Endpoint**: `GET /api/questions/difficulties`

**Authentication**: Required

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/questions/difficulties" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
[
  "easy",
  "medium",
  "hard"
]
```

---

### 6. Get Question Statistics

**Endpoint**: `GET /api/questions/stats`

**Authentication**: Required

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/questions/stats" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response** (200 OK):
```json
{
  "total": 18,
  "by_category": {
    "technical": 9,
    "behavioral": 5,
    "situational": 2,
    "general": 2
  },
  "by_difficulty": {
    "easy": 8,
    "medium": 7,
    "hard": 3
  }
}
```

**Use Case**: Display question distribution on the dashboard or help users understand what's available.

---

### 7. Create Question

**Endpoint**: `POST /api/questions/`

**Authentication**: Required

**Request Body**:
```json
{
  "question_text": "Explain the concept of microservices architecture.",
  "category": "technical",
  "difficulty": "hard",
  "description": "Discuss the advantages and challenges of microservices.",
  "expected_duration": 180
}
```

**Validation Rules**:
- `question_text`: 10-1000 characters
- `category`: Must be one of the valid categories
- `difficulty`: Must be one of the valid difficulties
- `description`: Optional, max 500 characters
- `expected_duration`: 30-600 seconds

**Response** (201 Created):
```json
{
  "id": 19,
  "question_text": "Explain the concept of microservices architecture.",
  "category": "technical",
  "difficulty": "hard",
  "description": "Discuss the advantages and challenges of microservices.",
  "expected_duration": 180
}
```

**Error Responses**:
- `422 Unprocessable Entity`: Validation errors

**Note**: In a production system, this endpoint might be restricted to admin users only.

---

## Categories Explained

### Technical
Questions about programming languages, frameworks, algorithms, system design, databases, and other technical topics.

**Examples**:
- "What is the difference between a list and a tuple in Python?"
- "Explain REST APIs and their key principles"
- "Design a URL shortening service"

### Behavioral
Questions about past experiences, work style, and interpersonal skills.

**Examples**:
- "Tell me about yourself"
- "Describe a challenging bug you resolved"
- "Tell me about working with a difficult team member"

### Situational
Hypothetical scenarios testing problem-solving and decision-making.

**Examples**:
- "If you discovered a security vulnerability, what would you do?"
- "How would you prioritize multiple urgent deadlines?"

### General
Questions about career goals, strengths, and general professional topics.

**Examples**:
- "What are your career goals for the next 3-5 years?"
- "What is your greatest professional strength?"

---

## Difficulty Levels

### Easy
- Basic concepts and definitions
- Expected duration: 60-90 seconds
- Suitable for entry-level candidates

### Medium
- More detailed explanations
- Expected duration: 120-180 seconds
- Requires practical experience

### Hard
- Complex topics and system design
- Expected duration: 180-300 seconds
- Advanced knowledge required

---

## Pagination

For large result sets, use `limit` and `offset` parameters:

```bash
# Get first 10 questions
GET /api/questions/?limit=10&offset=0

# Get next 10 questions
GET /api/questions/?limit=10&offset=10

# Get questions 21-30
GET /api/questions/?limit=10&offset=20
```

**Best Practices**:
- Use reasonable limit values (10-50) for better performance
- Cache results on the frontend to reduce API calls
- Display total count to help users understand pagination

---

## Filtering Best Practices

### Single Filter
```bash
# Get all technical questions
GET /api/questions/?category=technical

# Get all easy questions
GET /api/questions/?difficulty=easy
```

### Multiple Filters
```bash
# Get easy behavioral questions
GET /api/questions/?category=behavioral&difficulty=easy

# Get medium technical questions, paginated
GET /api/questions/?category=technical&difficulty=medium&limit=20&offset=0
```

### No Filters
```bash
# Get all questions (default limit: 20)
GET /api/questions/
```

---

## Common Use Cases

### 1. Display Question Selection UI
```javascript
// Fetch all categories and difficulties
const categories = await fetch('/api/questions/categories', {
  headers: { 'Authorization': `Bearer ${token}` }
}).then(r => r.json());

const difficulties = await fetch('/api/questions/difficulties', {
  headers: { 'Authorization': `Bearer ${token}` }
}).then(r => r.json());

// Get stats for dashboard
const stats = await fetch('/api/questions/stats', {
  headers: { 'Authorization': `Bearer ${token}` }
}).then(r => r.json());
```

### 2. Browse Questions with Filters
```javascript
async function getQuestions(category, difficulty, page = 1) {
  const limit = 20;
  const offset = (page - 1) * limit;
  
  let url = `/api/questions/?limit=${limit}&offset=${offset}`;
  if (category) url += `&category=${category}`;
  if (difficulty) url += `&difficulty=${difficulty}`;
  
  const response = await fetch(url, {
    headers: { 'Authorization': `Bearer ${token}` }
  });
  
  return response.json();
}
```

### 3. Start Interview with Specific Question
```javascript
async function startInterview(questionId) {
  const question = await fetch(`/api/questions/${questionId}`, {
    headers: { 'Authorization': `Bearer ${token}` }
  }).then(r => r.json());
  
  // Display question and start recording
  displayQuestion(question);
  startRecording();
}
```

### 4. Practice Mode with Random Questions
```javascript
async function practiceMode(category = null, difficulty = null) {
  let url = '/api/questions/random/one';
  const params = [];
  
  if (category) params.push(`category=${category}`);
  if (difficulty) params.push(`difficulty=${difficulty}`);
  
  if (params.length > 0) {
    url += '?' + params.join('&');
  }
  
  const question = await fetch(url, {
    headers: { 'Authorization': `Bearer ${token}` }
  }).then(r => r.json());
  
  return question;
}
```

---

## Error Handling

All endpoints return standard HTTP status codes:

| Status | Meaning |
|--------|---------|
| 200 | Success |
| 201 | Created (new question) |
| 401 | Unauthorized (invalid token) |
| 403 | Forbidden (missing token) |
| 404 | Not Found (question doesn't exist) |
| 422 | Validation Error |

Error response format:
```json
{
  "detail": "Human-readable error message"
}
```

---

## Testing

Run the question API tests:

```bash
cd backend
pytest tests/test_questions.py -v
```

Test coverage includes:
- Listing questions with/without filters
- Pagination
- Getting specific questions
- Random question selection
- Categories and difficulties endpoints
- Question statistics
- Creating new questions
- Authentication requirements

---

## Seed Data

The application comes with 18 predefined questions:

- **Technical**: 9 questions (3 easy, 4 medium, 2 hard)
- **Behavioral**: 5 questions (2 easy, 3 medium)
- **Situational**: 2 questions (2 medium)
- **General**: 2 questions (2 easy)

Seed data is automatically loaded on application startup via the `/app/core/seed_data.py` module.
