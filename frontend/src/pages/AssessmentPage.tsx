import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { api, AssessmentReport } from '../services/api';
import { ScoreCard } from '../components/ScoreCard';
import { MetricCard } from '../components/MetricCard';

interface DetailedMetrics {
  transcript_language: string;
  transcript_duration: number;
  transcript_word_count: number;
  words_per_minute: number;
  filler_word_count: number;
  filler_word_percentage: number;
  unique_word_count: number;
  vocabulary_complexity: number;
  sentence_count: number;
  average_sentence_length: number;
  total_frames: number;
  frames_analyzed: number;
  face_visibility_percentage: number;
  average_brightness: number;
  lighting_quality: string;
  frame_stability_score: number;
  named_entities?: Array<{ text: string; label: string }>;
  key_topics?: string[];
}

interface DetailedAssessment {
  assessment: AssessmentReport;
  metrics: DetailedMetrics;
  submission_id: number;
  question_text: string;
  question_category: string;
  question_difficulty: string;
}

export function AssessmentPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const { token } = useAuth();
  const navigate = useNavigate();
  
  const [assessment, setAssessment] = useState<DetailedAssessment | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (token && assessmentId) {
      loadAssessment();
    }
  }, [token, assessmentId]);

  const loadAssessment = async () => {
    if (!token || !assessmentId) return;

    setLoading(true);
    setError(null);

    try {
      const response = await fetch(
        `http://localhost:8000/api/reports/${assessmentId}/detailed`,
        {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        }
      );

      if (!response.ok) {
        throw new Error('Failed to load assessment');
      }

      const data = await response.json();
      setAssessment(data);
    } catch (err) {
      console.error('Error loading assessment:', err);
      setError(err instanceof Error ? err.message : 'Failed to load assessment');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (error || !assessment) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Error Loading Assessment</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <button
            onClick={() => navigate('/dashboard')}
            className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
          >
            Back to Dashboard
          </button>
        </div>
      </div>
    );
  }

  const { assessment: report, metrics } = assessment;

  const getWPMStatus = (wpm: number): 'good' | 'warning' | 'neutral' => {
    if (wpm >= 120 && wpm <= 150) return 'good';
    if (wpm < 100 || wpm > 180) return 'warning';
    return 'neutral';
  };

  const getFillerStatus = (pct: number): 'good' | 'warning' | 'neutral' => {
    if (pct <= 3) return 'good';
    if (pct > 8) return 'warning';
    return 'neutral';
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Assessment Report</h1>
              <p className="text-gray-600 mt-1">
                Generated on {new Date(report.generated_at).toLocaleDateString()}
              </p>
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
        {/* Question */}
        <div className="bg-white rounded-lg shadow-sm p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Interview Question</h2>
          <p className="text-gray-700 mb-4">{assessment.question_text}</p>
          <div className="flex items-center space-x-4 text-sm">
            <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full">
              {assessment.question_category}
            </span>
            <span className="px-3 py-1 bg-green-100 text-green-800 rounded-full">
              {assessment.question_difficulty}
            </span>
          </div>
        </div>

        {/* Overall Summary */}
        <div className="bg-gradient-to-r from-blue-500 to-indigo-600 rounded-lg shadow-lg p-8 mb-6 text-white">
          <h2 className="text-2xl font-bold mb-4">Overall Assessment</h2>
          <p className="text-lg leading-relaxed mb-4">{report.overall_summary}</p>
          <div className="text-5xl font-bold">
            {report.overall_score.toFixed(1)}
            <span className="text-2xl font-normal opacity-90">/100</span>
          </div>
        </div>

        {/* Score Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <ScoreCard
            title="Answer Quality"
            score={report.answer_quality_score}
            color="blue"
          />
          <ScoreCard
            title="Communication"
            score={report.communication_score}
            color="green"
          />
          <ScoreCard
            title="Presentation"
            score={report.presentation_score}
            color="purple"
          />
        </div>

        {/* Detailed Feedback */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          {/* Answer Quality */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-3">
              Answer Quality
            </h3>
            <p className="text-gray-700 text-sm leading-relaxed">
              {report.answer_quality_feedback}
            </p>
          </div>

          {/* Communication */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-3">
              Communication
            </h3>
            <p className="text-gray-700 text-sm leading-relaxed">
              {report.communication_feedback}
            </p>
          </div>

          {/* Presentation */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-3">
              Presentation
            </h3>
            <p className="text-gray-700 text-sm leading-relaxed">
              {report.presentation_feedback}
            </p>
          </div>
        </div>

        {/* Strengths and Improvements */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* Strengths */}
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center mb-4">
              <svg className="w-6 h-6 text-green-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <h3 className="text-lg font-semibold text-gray-900">Strengths</h3>
            </div>
            <ul className="space-y-2">
              {report.strengths.map((strength, index) => (
                <li key={index} className="flex items-start">
                  <span className="text-green-600 mr-2">•</span>
                  <span className="text-gray-700">{strength}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Improvements */}
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center mb-4">
              <svg className="w-6 h-6 text-orange-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
              <h3 className="text-lg font-semibold text-gray-900">Areas for Improvement</h3>
            </div>
            <ul className="space-y-2">
              {report.improvements.map((improvement, index) => (
                <li key={index} className="flex items-start">
                  <span className="text-orange-600 mr-2">•</span>
                  <span className="text-gray-700">{improvement}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Recommendations */}
        <div className="bg-blue-50 border-2 border-blue-200 rounded-lg p-6 mb-8">
          <div className="flex items-center mb-4">
            <svg className="w-6 h-6 text-blue-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
            </svg>
            <h3 className="text-lg font-semibold text-gray-900">Recommendations</h3>
          </div>
          <ul className="space-y-2">
            {report.recommendations.map((recommendation, index) => (
              <li key={index} className="flex items-start">
                <span className="text-blue-600 mr-2">→</span>
                <span className="text-gray-700">{recommendation}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Detailed Metrics */}
        <div className="bg-white rounded-lg shadow p-6 mb-8">
          <h3 className="text-xl font-semibold text-gray-900 mb-6">Detailed Metrics</h3>
          
          {/* Speech Metrics */}
          <div className="mb-6">
            <h4 className="text-lg font-medium text-gray-900 mb-4">Speech Analysis</h4>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <MetricCard
                label="Speaking Speed"
                value={Math.round(metrics.words_per_minute)}
                unit="WPM"
                status={getWPMStatus(metrics.words_per_minute)}
              />
              <MetricCard
                label="Filler Words"
                value={metrics.filler_word_percentage.toFixed(1)}
                unit="%"
                status={getFillerStatus(metrics.filler_word_percentage)}
              />
              <MetricCard
                label="Vocabulary"
                value={metrics.vocabulary_complexity.toFixed(1)}
                unit="/10"
                status={metrics.vocabulary_complexity >= 7 ? 'good' : 'neutral'}
              />
              <MetricCard
                label="Total Words"
                value={metrics.transcript_word_count}
              />
            </div>
          </div>

          {/* Sentence Structure */}
          <div className="mb-6">
            <h4 className="text-lg font-medium text-gray-900 mb-4">Sentence Structure</h4>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
              <MetricCard
                label="Sentences"
                value={metrics.sentence_count}
              />
              <MetricCard
                label="Avg Length"
                value={metrics.average_sentence_length.toFixed(1)}
                unit="words"
              />
              <MetricCard
                label="Unique Words"
                value={metrics.unique_word_count}
              />
            </div>
          </div>

          {/* Video Metrics */}
          <div>
            <h4 className="text-lg font-medium text-gray-900 mb-4">Video Analysis</h4>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <MetricCard
                label="Face Visibility"
                value={metrics.face_visibility_percentage.toFixed(1)}
                unit="%"
                status={metrics.face_visibility_percentage >= 80 ? 'good' : 'warning'}
              />
              <MetricCard
                label="Lighting Quality"
                value={metrics.lighting_quality}
                status={metrics.lighting_quality === 'good' ? 'good' : 'warning'}
              />
              <MetricCard
                label="Frame Stability"
                value={metrics.frame_stability_score.toFixed(1)}
                unit="/100"
                status={metrics.frame_stability_score >= 85 ? 'good' : 'neutral'}
              />
              <MetricCard
                label="Brightness"
                value={Math.round(metrics.average_brightness)}
              />
            </div>
          </div>

          {/* Key Topics */}
          {metrics.key_topics && metrics.key_topics.length > 0 && (
            <div className="mt-6">
              <h4 className="text-lg font-medium text-gray-900 mb-3">Key Topics Mentioned</h4>
              <div className="flex flex-wrap gap-2">
                {metrics.key_topics.map((topic, index) => (
                  <span
                    key={index}
                    className="px-3 py-1 bg-indigo-100 text-indigo-800 rounded-full text-sm"
                  >
                    {topic}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Named Entities */}
          {metrics.named_entities && metrics.named_entities.length > 0 && (
            <div className="mt-6">
              <h4 className="text-lg font-medium text-gray-900 mb-3">Named Entities</h4>
              <div className="flex flex-wrap gap-2">
                {metrics.named_entities.map((entity, index) => (
                  <span
                    key={index}
                    className="px-3 py-1 bg-purple-100 text-purple-800 rounded-full text-sm"
                  >
                    {entity.text} <span className="text-purple-600 text-xs">({entity.label})</span>
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Action Buttons */}
        <div className="flex justify-center space-x-4">
          <button
            onClick={() => navigate('/record')}
            className="px-6 py-3 bg-blue-600 text-white rounded-md hover:bg-blue-700 font-medium"
          >
            Try Another Question
          </button>
          <button
            onClick={() => navigate('/history')}
            className="px-6 py-3 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50 font-medium"
          >
            View All Assessments
          </button>
        </div>
      </div>
    </div>
  );
}
