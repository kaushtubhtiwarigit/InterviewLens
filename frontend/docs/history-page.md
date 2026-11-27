# Interview History Page

## Overview

The Interview History page provides a comprehensive view of all past interview assessments with statistics, filtering, and easy navigation to detailed reports. Users can track their progress over time and identify patterns in their performance.

## Features

### 1. Statistics Dashboard

**Four Key Metrics:**
- **Total Interviews**: Count of completed assessments
- **Average Score**: Overall average across all interviews
- **Best Category**: Highest-performing category with average score
- **Recent Trend**: Mini bar chart showing last 10 scores

**Visual Design:**
- 4-column grid on desktop
- White cards with shadows
- Color-coded values (blue for scores, green for best category)
- Interactive trend visualization

### 2. Advanced Filtering

**Filter Options:**
- **Category**: Filter by question category (technical, behavioral, etc.)
- **Difficulty**: Filter by easy/medium/hard
- **Min Score**: Minimum overall score threshold
- **Max Score**: Maximum overall score threshold

**Features:**
- Real-time filtering (triggers API call on change)
- Clear all filters button
- Persistent during session
- Combined with AND logic

**UI Elements:**
- Dropdown selects for category/difficulty
- Number inputs for score range
- Clear visual indication of active filters

### 3. Assessment List

**Display Format:**
- Large score badge (color-coded)
- Question text (truncated, 2 lines max)
- Date generated
- Category badge
- Three sub-scores (Answer, Communication, Presentation)
- Chevron icon indicating clickable

**List Features:**
- Sorted by date (newest first)
- Hover effect for interactivity
- Click anywhere on row to view details
- Responsive layout (stacks on mobile)
- Divide lines between items

**Empty States:**
- No assessments: Prompt to record first interview
- Filtered with no results: Suggest clearing filters
- Icon + message + action button

### 4. Score Color Coding

**Color Ranges:**
```typescript
90-100: Green (Excellent)
80-89:  Blue (Very Good)
70-79:  Yellow (Good)
<70:    Orange (Needs Improvement)
```

**Applied To:**
- Score badges in list
- Background and text colors

## Page Structure

### Header
- Title: "Interview History"
- Subtitle: "Track your progress over time"
- Back to Dashboard button

### Statistics Section
- 4-column grid of metric cards
- Prominent display of key numbers
- Trend visualization

### Filters Section
- White card with shadow
- "Filters" heading with "Clear All" button
- 4-column grid of filter controls
- Responsive stacking on mobile

### Assessment List Section
- White card with shadow
- Header showing count
- Scrollable list of assessments
- Empty state handling

### Action Button
- "Record Another Interview" button
- Centered below list
- Only shown when assessments exist

## Data Flow

### API Calls

**1. Load Statistics:**
```typescript
GET /api/reports/statistics/summary
Authorization: Bearer ${token}
```

**Response:**
```json
{
  "total_submissions": 25,
  "total_assessments": 20,
  "average_overall_score": 82.5,
  "average_answer_quality": 80.0,
  "average_communication": 83.0,
  "average_presentation": 85.0,
  "recent_scores": [85.5, 82.0, 88.5, 79.0, 90.0],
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
  }
}
```

**2. Load Assessments:**
```typescript
GET /api/reports/history/list?category=technical&min_score=80
Authorization: Bearer ${token}
```

**Response:**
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
  }
]
```

### State Management

```typescript
const [assessments, setAssessments] = useState<AssessmentSummary[]>([]);
const [stats, setStats] = useState<UserStats | null>(null);
const [loading, setLoading] = useState(true);
const [error, setError] = useState<string | null>(null);

// Filters
const [categoryFilter, setCategoryFilter] = useState<string>('');
const [difficultyFilter, setDifficultyFilter] = useState<string>('');
const [minScore, setMinScore] = useState<string>('');
const [maxScore, setMaxScore] = useState<string>('');
```

### Filter Effect

```typescript
useEffect(() => {
  if (token) {
    loadData();
  }
}, [token, categoryFilter, difficultyFilter, minScore, maxScore]);
```

**Behavior:**
- Triggers on any filter change
- Debouncing not implemented (could be added)
- Fetches filtered results from backend

## Component Details

### Statistics Cards

**Total Interviews:**
```tsx
<div className="bg-white rounded-lg shadow p-6">
  <div className="text-sm font-medium text-gray-600">
    Total Interviews
  </div>
  <div className="text-3xl font-bold text-gray-900 mt-2">
    {stats.total_assessments}
  </div>
</div>
```

**Average Score:**
```tsx
<div className="text-3xl font-bold text-blue-600 mt-2">
  {stats.average_overall_score.toFixed(1)}
</div>
```

**Best Category:**
```tsx
<div className="text-xl font-bold text-green-600 mt-2 capitalize">
  {stats.best_category || 'N/A'}
</div>
{stats.best_category_score && (
  <div className="text-sm text-gray-500">
    {stats.best_category_score.toFixed(1)} avg
  </div>
)}
```

**Recent Trend (Mini Chart):**
```tsx
<div className="mt-2 flex items-end space-x-1 h-12">
  {stats.recent_scores.slice(0, 10).reverse().map((score, index) => (
    <div
      key={index}
      className="flex-1 bg-blue-500 rounded-t"
      style={{ height: `${(score / 100) * 100}%` }}
      title={`Score: ${score.toFixed(1)}`}
    />
  ))}
</div>
```

**Features:**
- Last 10 scores displayed
- Reversed order (oldest to newest left-to-right)
- Height proportional to score
- Tooltip on hover showing exact score

### Filter Controls

**Category Select:**
```tsx
<select
  value={categoryFilter}
  onChange={(e) => setCategoryFilter(e.target.value)}
  className="w-full px-3 py-2 border border-gray-300 rounded-md"
>
  <option value="">All Categories</option>
  <option value="technical">Technical</option>
  <option value="behavioral">Behavioral</option>
  <option value="problem_solving">Problem Solving</option>
  <option value="system_design">System Design</option>
  <option value="leadership">Leadership</option>
  <option value="communication">Communication</option>
</select>
```

**Score Range Inputs:**
```tsx
<input
  type="number"
  min="0"
  max="100"
  value={minScore}
  onChange={(e) => setMinScore(e.target.value)}
  placeholder="0"
  className="w-full px-3 py-2 border border-gray-300 rounded-md"
/>
```

### Assessment List Item

```tsx
<div
  onClick={() => navigate(`/assessment/${assessment.id}`)}
  className="p-6 hover:bg-gray-50 cursor-pointer transition-colors"
>
  <div className="flex items-start justify-between">
    <div className="flex-1">
      {/* Score Badge */}
      <div className="flex items-center space-x-3 mb-2">
        <span className={`text-2xl font-bold px-3 py-1 rounded ${getScoreColor(assessment.overall_score)}`}>
          {assessment.overall_score.toFixed(1)}
        </span>
        
        {/* Question & Date */}
        <div>
          <h3 className="text-base font-medium text-gray-900 line-clamp-2">
            {assessment.question_text}
          </h3>
          <p className="text-sm text-gray-500">
            {formatDate(assessment.generated_at)}
          </p>
        </div>
      </div>

      {/* Category & Sub-scores */}
      <div className="flex items-center space-x-4 mt-3">
        <span className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded capitalize">
          {assessment.question_category.replace('_', ' ')}
        </span>
        
        <div className="flex items-center space-x-2 text-sm text-gray-600">
          <span>Answer: {assessment.answer_quality_score.toFixed(1)}</span>
          <span>•</span>
          <span>Communication: {assessment.communication_score.toFixed(1)}</span>
          <span>•</span>
          <span>Presentation: {assessment.presentation_score.toFixed(1)}</span>
        </div>
      </div>
    </div>

    {/* Chevron Icon */}
    <div className="ml-4">
      <svg className="w-5 h-5 text-gray-400">
        <path d="M9 5l7 7-7 7" />
      </svg>
    </div>
  </div>
</div>
```

## Helper Functions

### getScoreColor

```typescript
const getScoreColor = (score: number) => {
  if (score >= 90) return 'text-green-600 bg-green-50';
  if (score >= 80) return 'text-blue-600 bg-blue-50';
  if (score >= 70) return 'text-yellow-600 bg-yellow-50';
  return 'text-orange-600 bg-orange-50';
};
```

### formatDate

```typescript
const formatDate = (dateString: string) => {
  const date = new Date(dateString);
  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  });
};
```

**Output Examples:**
- "Jan 15, 2024"
- "Dec 1, 2023"

### clearFilters

```typescript
const clearFilters = () => {
  setCategoryFilter('');
  setDifficultyFilter('');
  setMinScore('');
  setMaxScore('');
};
```

## Responsive Design

### Mobile (<640px)
- Statistics: Single column stack
- Filters: Single column stack
- List items: Full width, reduced padding
- Sub-scores: Wrap to next line if needed

### Tablet (640px-1024px)
- Statistics: 2x2 grid
- Filters: 2x2 grid
- List items: Comfortable spacing

### Desktop (>1024px)
- Statistics: 4-column grid
- Filters: 4-column grid
- List items: Full layout with all elements visible

## User Interactions

### Click Assessment
**Action:** Navigate to assessment detail page
**URL:** `/assessment/:assessmentId`

### Change Filter
**Action:** 
1. Update state
2. Trigger useEffect
3. API call with new filters
4. Update assessment list

### Clear Filters
**Action:**
1. Reset all filter states to empty
2. Trigger useEffect
3. Load unfiltered assessments

### Record Another Interview
**Action:** Navigate to `/record`

### Back to Dashboard
**Action:** Navigate to `/dashboard`

## Empty States

### No Assessments (Unfiltered)

```tsx
<div className="text-center py-12">
  <svg className="mx-auto h-12 w-12 text-gray-400">
    {/* Document icon */}
  </svg>
  <h3 className="mt-2 text-sm font-medium text-gray-900">
    No assessments found
  </h3>
  <p className="mt-1 text-sm text-gray-500">
    Get started by recording your first interview
  </p>
  <button onClick={() => navigate('/record')}>
    Record Interview
  </button>
</div>
```

### No Results (Filtered)

```tsx
<p className="mt-1 text-sm text-gray-500">
  Try adjusting your filters
</p>
<button onClick={clearFilters}>
  Clear Filters
</button>
```

## Performance Optimization

### Pagination
**Current:** Loads up to 50 assessments
**Future Enhancement:**
```typescript
const [page, setPage] = useState(0);
const [hasMore, setHasMore] = useState(true);

// Load more button or infinite scroll
```

### Debounced Filters
**Current:** Immediate API call on filter change
**Future Enhancement:**
```typescript
const debouncedLoadData = useDebounce(loadData, 500);
```

### Memoization
**Future Enhancement:**
```typescript
const sortedAssessments = useMemo(() => {
  return assessments.sort((a, b) => 
    new Date(b.generated_at) - new Date(a.generated_at)
  );
}, [assessments]);
```

## Error Handling

### API Failure
```tsx
{error && (
  <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-6">
    {error}
  </div>
)}
```

### No Network
- Error message displayed
- Retry button (future)
- Cached data fallback (future)

## Future Enhancements

### 1. Comparison Mode
```tsx
<button onClick={() => setCompareMode(true)}>
  Compare Assessments
</button>

{/* Checkbox selection for multiple assessments */}
{compareMode && (
  <input type="checkbox" value={assessment.id} />
)}
```

### 2. Export Data
```tsx
<button onClick={exportToCSV}>
  Export to CSV
</button>
```

### 3. Sorting Options
```tsx
<select onChange={e => setSortBy(e.target.value)}>
  <option value="date_desc">Newest First</option>
  <option value="date_asc">Oldest First</option>
  <option value="score_desc">Highest Score</option>
  <option value="score_asc">Lowest Score</option>
</select>
```

### 4. Advanced Charts
- Score trend line chart
- Category performance radar chart
- Difficulty distribution pie chart

### 5. Search
```tsx
<input
  type="text"
  placeholder="Search questions..."
  value={searchQuery}
  onChange={e => setSearchQuery(e.target.value)}
/>
```

### 6. Date Range Picker
```tsx
<DateRangePicker
  startDate={startDate}
  endDate={endDate}
  onChange={handleDateChange}
/>
```

### 7. Bulk Actions
```tsx
<button onClick={deleteSelected}>
  Delete Selected
</button>
<button onClick={downloadSelected}>
  Download Selected
</button>
```

## Testing

### Manual Testing Checklist

1. **Statistics Display:**
   - Verify all 4 cards show correct data
   - Check trend chart displays properly
   - Confirm best category updates

2. **Filtering:**
   - Test each filter individually
   - Test combined filters
   - Verify clear all works
   - Check empty states

3. **Assessment List:**
   - Click assessment navigates correctly
   - Hover effects work
   - Scores color-coded properly
   - Date formatting correct

4. **Responsive Design:**
   - Test mobile layout
   - Test tablet layout
   - Test desktop layout
   - Check all breakpoints

5. **Error Handling:**
   - Disconnect network, verify error
   - Invalid token, verify redirect
   - Empty responses handled

## Troubleshooting

### "No assessments found" (but assessments exist)

**Causes:**
- Filters too restrictive
- API not returning data
- Authentication issue

**Solutions:**
1. Click "Clear Filters"
2. Check network tab
3. Verify token valid
4. Check backend logs

### Statistics not loading

**Causes:**
- API endpoint down
- Database query failing
- No assessments exist yet

**Solutions:**
1. Check browser console
2. Verify API endpoint
3. Record first assessment
4. Check backend health

### Trend chart empty

**Causes:**
- Less than 1 assessment
- recent_scores array empty
- Chart rendering issue

**Solutions:**
1. Record more assessments
2. Check API response structure
3. Verify CSS height set

## Code Examples

### Custom Hook for History

```typescript
function useAssessmentHistory(filters: FilterState) {
  const { token } = useAuth();
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token) return;

    const fetchHistory = async () => {
      setLoading(true);
      try {
        const params = new URLSearchParams(filters);
        const response = await fetch(
          `/api/reports/history/list?${params}`,
          { headers: { Authorization: `Bearer ${token}` } }
        );
        const data = await response.json();
        setData(data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchHistory();
  }, [token, filters]);

  return { data, loading };
}
```

### Debounced Filter

```typescript
function useDebouncedValue(value: string, delay: number) {
  const [debouncedValue, setDebouncedValue] = useState(value);

  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    return () => clearTimeout(handler);
  }, [value, delay]);

  return debouncedValue;
}

// Usage
const debouncedMinScore = useDebouncedValue(minScore, 500);
```

## References

- [React useEffect](https://react.dev/reference/react/useEffect)
- [URLSearchParams](https://developer.mozilla.org/en-US/docs/Web/API/URLSearchParams)
- [CSS Grid Layout](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_grid_layout)
- [Tailwind Responsive Design](https://tailwindcss.com/docs/responsive-design)
