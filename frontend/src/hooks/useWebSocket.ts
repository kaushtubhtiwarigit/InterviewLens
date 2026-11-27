import { useEffect, useState, useCallback, useRef } from 'react';
import { useAuth } from '../contexts/AuthContext';

interface ProcessingUpdate {
  type: string;
  submission_id?: number;
  stage?: string;
  progress?: number;
  message?: string;
  assessment_id?: number;
  error?: string;
  timestamp: string;
}

export function useWebSocket() {
  const { token } = useAuth();
  const [connected, setConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<ProcessingUpdate | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!token) return;

    const ws = new WebSocket(`ws://localhost:8000/api/ws?token=${token}`);

    ws.onopen = () => {
      console.log('WebSocket connected');
      setConnected(true);
    };

    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      console.log('WebSocket message:', message);
      setLastMessage(message);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setConnected(false);
    };

    wsRef.current = ws;

    return () => {
      ws.close();
    };
  }, [token]);

  const subscribe = useCallback((submissionId: number) => {
    if (wsRef.current && connected) {
      wsRef.current.send(JSON.stringify({
        type: 'subscribe',
        submission_id: submissionId
      }));
    }
  }, [connected]);

  const unsubscribe = useCallback((submissionId: number) => {
    if (wsRef.current && connected) {
      wsRef.current.send(JSON.stringify({
        type: 'unsubscribe',
        submission_id: submissionId
      }));
    }
  }, [connected]);

  return { connected, lastMessage, subscribe, unsubscribe };
}
