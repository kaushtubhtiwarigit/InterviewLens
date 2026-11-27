import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useMediaRecorder } from '../hooks/useMediaRecorder';
import { useWebSocket } from '../hooks/useWebSocket';
import { api, Question } from '../services/api';

export function RecordInterviewPage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const videoRef = useRef<HTMLVideoElement>(null);
  
  const [step, setStep] = useState<'select' | 'prepare' | 'record' | 'review' | 'upload' | 'processing'>('select');
  const [selectedQuestion, setSelectedQuestion] = useState<Question | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [submissionId, setSubmissionId] = useState<number | null>(null);
  const [recordingTime, setRecordingTime] = useState(0);
  
  const { isRecording, recordedBlob, error, stream, startRecording, stopRecording, resetRecording, stopStream } = useMediaRecorder();
  const { connected, lastMessage, subscribe } = useWebSocket();

  // Timer for recording
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (isRecording) {
      interval = setInterval(() => {
        setRecordingTime(prev => prev + 1);
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [isRecording]);

  // Load questions
  useEffect(() => {
    if (token && step === 'select') {
      loadQuestions();
    }
  }, [token, step]);

  // Display stream in video element
  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream;
    }
  }, [stream]);

  // Display recorded video
  useEffect(() => {
    if (videoRef.current && recordedBlob && step === 'review') {
      videoRef.current.srcObject = null;
      videoRef.current.src = URL.createObjectURL(recordedBlob);
    }
  }, [recordedBlob, step]);

  // Handle WebSocket messages
  useEffect(() => {
    if (!lastMessage) return;

    if (lastMessage.type === 'processing_complete' && lastMessage.assessment_id) {
      navigate(`/assessment/${lastMessage.assessment_id}`);
    } else if (lastMessage.type === 'processing_failed') {
      alert('Processing failed: ' + lastMessage.error);
      setStep('select');
    }
  }, [lastMessage, navigate]);

  const loadQuestions = async () => {
    if (!token) return;
    
    setLoading(true);
    try {
      const data = await api.getQuestions(token);
      setQuestions(data);
    } catch (err) {
      console.error('Failed to load questions:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectQuestion = (question: Question) => {
    setSelectedQuestion(question);
    setStep('prepare');
  };

  const handleStartRecording = async () => {
    setRecordingTime(0);
    await startRecording();
    setStep('record');
  };

  const handleStopRecording = () => {
    stopRecording();
    setStep('review');
  };

  const handleRetake = () => {
    resetRecording();
    stopStream();
    setStep('prepare');
  };

  const handleUpload = async () => {
    if (!token || !recordedBlob || !selectedQuestion) return;

    setStep('upload');
    setUploadProgress(0);

    try {
      const submission = await api.uploadVideo(token, selectedQuestion.id, recordedBlob);
      setSubmissionId(submission.id);
      
      // Subscribe to WebSocket updates
      if (connected) {
        subscribe(submission.id);
      }
      
      setStep('processing');
    } catch (err) {
      alert('Upload failed: ' + (err instanceof Error ? err.message : 'Unknown error'));
      setStep('review');
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-bold text-gray-900">Record Interview</h1>
            <button
              onClick={() => navigate('/dashboard')}
              className="text-gray-600 hover:text-gray-900"
            >
              Back to Dashboard
            </button>
          </div>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Step: Select Question */}
        {step === 'select' && (
          <div>
            <h2 className="text-xl font-semibold text-gray-900 mb-6">Select a Question</h2>
            
            {loading ? (
              <div className="text-center py-12">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
              </div>
            ) : (
              <div className="space-y-4">
                {questions.map((question) => (
                  <div
                    key={question.id}
                    className="bg-white rounded-lg shadow p-6 hover:shadow-lg transition-shadow cursor-pointer"
                    onClick={() => handleSelectQuestion(question)}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <p className="text-lg font-medium text-gray-900 mb-2">
                          {question.question_text}
                        </p>
                        <div className="flex items-center space-x-4 text-sm text-gray-600">
                          <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded">
                            {question.category}
                          </span>
                          <span className="px-2 py-1 bg-green-100 text-green-800 rounded">
                            {question.difficulty}
                          </span>
                          <span>{question.estimated_time} min</span>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Step: Prepare */}
        {step === 'prepare' && selectedQuestion && (
          <div className="space-y-6">
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">Your Question</h2>
              <p className="text-lg text-gray-700 mb-4">{selectedQuestion.question_text}</p>
              <div className="flex items-center space-x-4 text-sm text-gray-600">
                <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded">
                  {selectedQuestion.category}
                </span>
                <span className="px-2 py-1 bg-green-100 text-green-800 rounded">
                  {selectedQuestion.difficulty}
                </span>
                <span>Estimated time: {selectedQuestion.estimated_time} min</span>
              </div>
            </div>

            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Tips for Success</h3>
              <ul className="space-y-2 text-gray-700">
                <li>• Find a quiet, well-lit location</li>
                <li>• Position yourself in the center of the frame</li>
                <li>• Speak clearly and at a moderate pace</li>
                <li>• Take a moment to think before responding</li>
                <li>• Be concise but thorough in your answer</li>
              </ul>
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
                {error}
              </div>
            )}

            <div className="flex justify-between">
              <button
                onClick={() => setStep('select')}
                className="px-6 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50"
              >
                Change Question
              </button>
              <button
                onClick={handleStartRecording}
                className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
              >
                Start Recording
              </button>
            </div>
          </div>
        )}

        {/* Step: Recording */}
        {(step === 'record' || step === 'review') && (
          <div className="space-y-6">
            {selectedQuestion && (
              <div className="bg-white rounded-lg shadow p-4">
                <p className="text-gray-900 font-medium">{selectedQuestion.question_text}</p>
              </div>
            )}

            <div className="bg-black rounded-lg overflow-hidden">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted={step === 'record'}
                controls={step === 'review'}
                className="w-full"
              />
            </div>

            {step === 'record' && (
              <div className="text-center">
                <div className="text-3xl font-bold text-red-600 mb-4">
                  <span className="inline-block w-3 h-3 bg-red-600 rounded-full animate-pulse mr-2"></span>
                  Recording: {formatTime(recordingTime)}
                </div>
                <button
                  onClick={handleStopRecording}
                  className="px-8 py-3 bg-red-600 text-white rounded-md hover:bg-red-700 font-semibold"
                >
                  Stop Recording
                </button>
              </div>
            )}

            {step === 'review' && (
              <div className="flex justify-between">
                <button
                  onClick={handleRetake}
                  className="px-6 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50"
                >
                  Retake
                </button>
                <button
                  onClick={handleUpload}
                  className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                >
                  Submit for Analysis
                </button>
              </div>
            )}
          </div>
        )}

        {/* Step: Uploading */}
        {step === 'upload' && (
          <div className="bg-white rounded-lg shadow p-8">
            <div className="text-center">
              <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600 mx-auto mb-4"></div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">Uploading Video...</h3>
              <p className="text-gray-600">Please wait while we upload your response</p>
            </div>
          </div>
        )}

        {/* Step: Processing */}
        {step === 'processing' && (
          <div className="bg-white rounded-lg shadow p-8">
            <div className="text-center">
              <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600 mx-auto mb-4"></div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                Analyzing Your Response
              </h3>
              <p className="text-gray-600 mb-4">
                Our AI is processing your video. This may take a few minutes.
              </p>
              
              {lastMessage && lastMessage.type === 'processing_update' && (
                <div className="mt-6">
                  <div className="mb-2 text-sm text-gray-600">
                    {lastMessage.message || lastMessage.stage}
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                      style={{ width: `${lastMessage.progress || 0}%` }}
                    ></div>
                  </div>
                  <div className="mt-2 text-sm text-gray-600">
                    {lastMessage.progress || 0}% complete
                  </div>
                </div>
              )}

              {!connected && (
                <p className="text-sm text-yellow-600 mt-4">
                  Connecting to live updates...
                </p>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
