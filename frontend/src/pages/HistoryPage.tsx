import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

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

interface UserStats {
  total_submissions: number;
  total_assessments: number;
  average_overall_score: number;
  average_answer_quality: number;
  average_communication: number;
  average_presentation: number;
  recent_scores: number[];
  categories_attempted: Record<string, number>;
  best_category: string | null;
  best_category_score: number | null;
  difficulties_attempted: Record<string, number>;
  first_assessment_date: string | null;
  last_assessment_date: string | null;
}

export function HistoryPage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  
  const [assessments, setAssessments] = useState<AssessmentSummary[]>([]);
  const [stats, setStats] = useState<UserStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Filters
  const [categoryFilter, setCategoryFilter] = useState<string>('');
  const [difficultyFilter, setDifficultyFilter] = useState<string>('');
  const [minScore, setMinScore] = useState<string>('');
  const [maxScore, setMaxScore] = useState<string>('');

  useEffect(() => {
    if (token) {
      loadData();
    }
  }, [token, categoryFilter, difficultyFilter, minScore, maxScore]);

  const loadData = async () => {
    if (!token) return;

    setLoading(true);
    setError(null);

    try {
      // Load statistics
      const statsResponse = await fetch(
        'http://localhost:8000/api/reports/statistics/summary',
        {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        }
      );

      if (statsResponse.ok) {
        const statsData = await statsResponse.json();
        setStats(statsData);
      }

      // Load assessments with filters
      const params = new URLSearchParams();
      if (categoryFilter) params.append('category', categoryFilter);
      if (difficultyFilter) params.append('difficulty', difficultyFilter);
      if (minScore) params.append('min_score', minScore);
      if (maxScore) params.append('max_score', maxScore);
      params.append('limit', '50');

      const historyResponse = await fetch(
        `http://localhost:8000/api/reports/history/list?${params.toString()}`,
        {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        }
      );

      if (historyResponse.ok) {
        const historyData = await historyResponse.json();
        setAssessments(historyData);
      } else {
        throw new Error('Failed to load history');
      }
    } catch (err) {
      console.error('Error loading data:', err);
      setError(err instanceof Error ? err.message : 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const clearFilters = () => {
    setCategoryFilter('');
    setDifficultyFilter('');
    setMinScore('');
    setMaxScore('');
  };

  const getScoreColor = (score: number) => {
    if (score >= 90) return 'text-green-600 bg-green-50';
    if (score >= 80) return 'text-blue-600 bg-blue-50';
    if (score >= 70) return 'text-yellow-600 bg-yellow-50';
    return 'text-orange-600 bg-orange-50';
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    });
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Interview History</h1>
              <p className="text-gray-600 mt-1">Track your progress over time</p>
            </div>
            <button
              onClick={() => navigate('/dashboard')}
              className="px-4 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50"
            >
              Back to Dashboard
            </button>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-6">
            {error}
          </div>
        )}

        {/* Statistics Cards */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <div className="bg-white rounded-lg shadow p-6">
              <div className="text-sm font-medium text-gray-600">Total Interviews</div>
              <div className="text-3xl font-bold text-gray-900 mt-2">
                {stats.total_assessments}
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow p-6">
              <div className="text-sm font-medium text-gray-600">Average Score</div>
              <div className="text-3xl font-bold text-blue-600 mt-2">
                {stats.average_overall_score.toFixed(1)}
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow p-6">
              <div className="text-sm font-medium text-gray-600">Best Category</div>
              <div className="text-xl font-bold text-green-600 mt-2 capitalize">
                {stats.best_category || 'N/A'}
              </div>
              {stats.best_category_score && (
                <div className="text-sm text-gray-500">
                  {stats.best_category_score.toFixed(1)} avg
                </div>
              )}
            </div>
            
            <div className="bg-white rounded-lg shadow p-6">
              <div className="text-sm font-medium text-gray-600">Recent Trend</div>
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
            </div>
          </div>
        )}

        {/* Filters */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Filters</h2>
            {(categoryFilter || difficultyFilter || minScore || maxScore) && (
              <button
                onClick={clearFilters}
                className="text-sm text-blue-600 hover:text-blue-700"
              >
                Clear All
              </button>
            )}
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {/* Category Filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Category
              </label>
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="">All Categories</option>
                <option value="technical">Technical</option>
                <option value="behavioral">Behavioral</option>
                <option value="problem_solving">Problem Solving</option>
                <option value="system_design">System Design</option>
                <option value="leadership">Leadership</option>
                <option value="communication">Communication</option>
              </select>
            </div>

            {/* Difficulty Filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Difficulty
              </label>
              <select
                value={difficultyFilter}
                onChange={(e) => setDifficultyFilter(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="">All Difficulties</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>

            {/* Min Score */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Min Score
              </label>
              <input
                type="number"
                min="0"
                max="100"
                value={minScore}
                onChange={(e) => setMinScore(e.target.value)}
                placeholder="0"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            {/* Max Score */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Max Score
              </label>
              <input
                type="number"
                min="0"
                max="100"
                value={maxScore}
                onChange={(e) => setMaxScore(e.target.value)}
                placeholder="100"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>
        </div>

        {/* Assessments List */}
        <div className="bg-white rounded-lg shadow">
          <div className="px-6 py-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900">
              All Assessments ({assessments.length})
            </h2>
          </div>

          {assessments.length === 0 ? (
            <div className="text-center py-12">
              <svg
                className="mx-auto h-12 w-12 text-gray-400"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              <h3 className="mt-2 text-sm font-medium text-gray-900">No assessments found</h3>
              <p className="mt-1 text-sm text-gray-500">
                {categoryFilter || difficultyFilter || minScore || maxScore
                  ? 'Try adjusting your filters'
                  : 'Get started by recording your first interview'}
              </p>
              <div className="mt-6">
                {categoryFilter || difficultyFilter || minScore || maxScore ? (
                  <button
                    onClick={clearFilters}
                    className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                  >
                    Clear Filters
                  </button>
                ) : (
                  <button
                    onClick={() => navigate('/record')}
                    className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                  >
                    Record Interview
                  </button>
                )}
              </div>
            </div>
          ) : (
            <div className="divide-y divide-gray-200">
              {assessments.map((assessment) => (
                <div
                  key={assessment.id}
                  onClick={() => navigate(`/assessment/${assessment.id}`)}
                  className="p-6 hover:bg-gray-50 cursor-pointer transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center space-x-3 mb-2">
                        <span className={`text-2xl font-bold px-3 py-1 rounded ${getScoreColor(assessment.overall_score)}`}>
                          {assessment.overall_score.toFixed(1)}
                        </span>
                        <div>
                          <h3 className="text-base font-medium text-gray-900 line-clamp-2">
                            {assessment.question_text}
                          </h3>
                          <p className="text-sm text-gray-500">
                            {formatDate(assessment.generated_at)}
                          </p>
                        </div>
                      </div>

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

                    <div className="ml-4">
                      <svg
                        className="w-5 h-5 text-gray-400"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M9 5l7 7-7 7"
                        />
                      </svg>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Action Buttons */}
        {assessments.length > 0 && (
          <div className="mt-8 text-center">
            <button
              onClick={() => navigate('/record')}
              className="px-6 py-3 bg-blue-600 text-white rounded-md hover:bg-blue-700 font-medium"
            >
              Record Another Interview
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
