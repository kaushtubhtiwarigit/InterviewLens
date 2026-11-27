const API_BASE_URL = 'http://localhost:8000/api';

export interface Question {
  id: number;
  question_text: string;
  category: string;
  difficulty: string;
  estimated_time: number;
  tags: string[];
}

export interface VideoSubmission {
  id: number;
  question_id: number;
  video_filename: string;
  duration: number;
  status: string;
  created_at: string;
}

export interface AssessmentReport {
  id: number;
  submission_id: number;
  overall_summary: string;
  overall_score: number;
  answer_quality_score: number;
  communication_score: number;
  presentation_score: number;
  answer_quality_feedback: string;
  communication_feedback: string;
  presentation_feedback: string;
  strengths: string[];
  improvements: string[];
  recommendations: string[];
  generated_at: string;
}

class ApiService {
  private getAuthHeaders(token: string): HeadersInit {
    return {
      'Authorization': `Bearer ${token}`
    };
  }

  async getQuestions(token: string, filters?: {
    category?: string;
    difficulty?: string;
  }): Promise<Question[]> {
    const params = new URLSearchParams();
    if (filters?.category) params.append('category', filters.category);
    if (filters?.difficulty) params.append('difficulty', filters.difficulty);

    const url = `${API_BASE_URL}/questions?${params.toString()}`;
    const response = await fetch(url, {
      headers: this.getAuthHeaders(token)
    });

    if (!response.ok) {
      throw new Error('Failed to fetch questions');
    }

    return response.json();
  }

  async getRandomQuestion(token: string): Promise<Question> {
    const response = await fetch(`${API_BASE_URL}/questions/random/one`, {
      headers: this.getAuthHeaders(token)
    });

    if (!response.ok) {
      throw new Error('Failed to fetch random question');
    }

    return response.json();
  }

  async uploadVideo(
    token: string,
    questionId: number,
    videoBlob: Blob
  ): Promise<VideoSubmission> {
    const formData = new FormData();
    formData.append('video', videoBlob, 'interview.webm');
    formData.append('question_id', questionId.toString());

    const response = await fetch(`${API_BASE_URL}/submissions/upload`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`
      },
      body: formData
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Failed to upload video');
    }

    return response.json();
  }

  async getSubmission(token: string, submissionId: number): Promise<VideoSubmission> {
    const response = await fetch(`${API_BASE_URL}/submissions/${submissionId}`, {
      headers: this.getAuthHeaders(token)
    });

    if (!response.ok) {
      throw new Error('Failed to fetch submission');
    }

    return response.json();
  }

  async getSubmissions(token: string): Promise<VideoSubmission[]> {
    const response = await fetch(`${API_BASE_URL}/submissions`, {
      headers: this.getAuthHeaders(token)
    });

    if (!response.ok) {
      throw new Error('Failed to fetch submissions');
    }

    return response.json();
  }

  async getAssessment(token: string, assessmentId: number): Promise<AssessmentReport> {
    const response = await fetch(`${API_BASE_URL}/reports/${assessmentId}`, {
      headers: this.getAuthHeaders(token)
    });

    if (!response.ok) {
      throw new Error('Failed to fetch assessment');
    }

    return response.json();
  }

  async getAssessmentBySubmission(token: string, submissionId: number): Promise<AssessmentReport> {
    const response = await fetch(`${API_BASE_URL}/reports/submission/${submissionId}`, {
      headers: this.getAuthHeaders(token)
    });

    if (!response.ok) {
      throw new Error('Failed to fetch assessment');
    }

    return response.json();
  }
}

export const api = new ApiService();
