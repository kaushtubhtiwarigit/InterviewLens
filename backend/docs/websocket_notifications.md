# WebSocket Real-Time Notifications

## Overview

The WebSocket notification system provides real-time updates for video processing status, allowing clients to receive immediate notifications without polling. This enables responsive user interfaces that show live progress during video analysis.

## Architecture

### Components

1. **ConnectionManager** (`app/services/websocket_manager.py`)
   - Manages all active WebSocket connections
   - Routes messages to appropriate recipients
   - Handles connection lifecycle (connect, disconnect, cleanup)

2. **WebSocket Endpoint** (`app/api/websocket.py`)
   - Accepts WebSocket connections with JWT authentication
   - Handles client messages (subscribe, unsubscribe, ping)
   - Provides connection statistics

3. **Processing Integration** (`app/services/processing_service.py`)
   - Sends notifications at each processing stage
   - Broadcasts completion and failure messages
   - Updates progress percentages

## Connection Flow

### 1. Client Connection

```javascript
// Frontend connection example
const token = localStorage.getItem('access_token');
const ws = new WebSocket(`ws://localhost:8000/api/ws?token=${token}`);

ws.onopen = () => {
  console.log('WebSocket connected');
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log('Received:', message);
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('WebSocket disconnected');
};
```

### 2. Authentication

- JWT token passed as query parameter: `?token=YOUR_JWT_TOKEN`
- Server validates token and extracts user ID
- Invalid tokens result in connection closure with code 1008

### 3. Connection Confirmation

Upon successful connection, server sends:

```json
{
  "type": "connected",
  "message": "WebSocket connection established",
  "user_id": 123
}
```

## Message Types

### Client to Server

#### Subscribe to Submission

Watch for updates on a specific video submission:

```json
{
  "type": "subscribe",
  "submission_id": 456
}
```

**Response:**
```json
{
  "type": "subscribed",
  "submission_id": 456
}
```

#### Unsubscribe from Submission

Stop watching a submission:

```json
{
  "type": "unsubscribe",
  "submission_id": 456
}
```

**Response:**
```json
{
  "type": "unsubscribed",
  "submission_id": 456
}
```

#### Ping

Keep-alive ping to maintain connection:

```json
{
  "type": "ping"
}
```

**Response:**
```json
{
  "type": "pong"
}
```

### Server to Client

#### Processing Update

Sent during video processing with progress information:

```json
{
  "type": "processing_update",
  "submission_id": 456,
  "stage": "transcribing",
  "progress": 30,
  "message": "Processing: Transcribing",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

**Stages and Progress:**
- `extracting_audio`: 15%
- `transcribing`: 30%
- `analyzing_speech`: 50%
- `analyzing_video`: 70%
- `generating_assessment`: 85%
- `completed`: 100%

#### Processing Complete

Sent when processing finishes successfully:

```json
{
  "type": "processing_complete",
  "submission_id": 456,
  "assessment_id": 789,
  "timestamp": "2024-01-15T10:35:00.000Z"
}
```

#### Processing Failed

Sent when processing encounters an error:

```json
{
  "type": "processing_failed",
  "submission_id": 456,
  "error": "Audio extraction failed",
  "timestamp": "2024-01-15T10:32:00.000Z"
}
```

#### General Notification

System-wide or user-specific notifications:

```json
{
  "type": "notification",
  "notification_type": "system",
  "title": "System Update",
  "message": "New features available",
  "severity": "info",
  "timestamp": "2024-01-15T10:00:00.000Z"
}
```

**Severity levels:** `info`, `success`, `warning`, `error`

## Connection Management

### Multiple Devices

Users can connect from multiple devices/tabs simultaneously:
- Each connection is tracked independently
- Broadcasts are sent to all user connections
- Closing one tab doesn't affect others

### Automatic Cleanup

Disconnected sockets are automatically cleaned up:
- Removed from user connections
- Removed from submission watchers
- Memory freed

### Error Handling

Send failures trigger automatic disconnect:
- Failed sends remove the connection
- Other connections remain active
- Errors are logged for debugging

## Broadcasting Strategies

### 1. Personal Message

Send to a specific WebSocket:

```python
await manager.send_personal_message(message, websocket)
```

**Use case:** Connection confirmation, error responses

### 2. User Broadcast

Send to all connections of a user:

```python
await manager.broadcast_to_user(message, user_id)
```

**Use case:** Personal notifications, account updates

### 3. Submission Watchers

Send to all WebSockets watching a submission:

```python
await manager.broadcast_to_submission_watchers(message, submission_id)
```

**Use case:** Processing updates for specific videos

### 4. Global Broadcast

Send to all connected clients:

```python
await manager.broadcast_to_all(message)
```

**Use case:** System announcements, maintenance notices

## Integration with Processing Pipeline

The processing service automatically sends notifications:

```python
# Update stage and notify
await self._update_stage(processing_job, "transcribing")

# On completion
complete_message = create_processing_complete(submission_id, assessment_id)
await manager.broadcast_to_submission_watchers(complete_message, submission_id)
await manager.broadcast_to_user(complete_message, user_id)

# On failure
fail_message = create_processing_failed(submission_id, error)
await manager.broadcast_to_submission_watchers(fail_message, submission_id)
await manager.broadcast_to_user(fail_message, user_id)
```

## Frontend Integration

### React Hook Example

```typescript
import { useEffect, useState, useCallback } from 'react';

interface ProcessingUpdate {
  type: string;
  submission_id: number;
  stage?: string;
  progress?: number;
  message?: string;
  assessment_id?: number;
  error?: string;
  timestamp: string;
}

export function useWebSocket(token: string) {
  const [ws, setWs] = useState<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<ProcessingUpdate | null>(null);

  useEffect(() => {
    if (!token) return;

    const websocket = new WebSocket(
      `ws://localhost:8000/api/ws?token=${token}`
    );

    websocket.onopen = () => {
      setConnected(true);
      console.log('WebSocket connected');
    };

    websocket.onmessage = (event) => {
      const message = JSON.parse(event.data);
      setLastMessage(message);
    };

    websocket.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    websocket.onclose = () => {
      setConnected(false);
      console.log('WebSocket disconnected');
    };

    setWs(websocket);

    return () => {
      websocket.close();
    };
  }, [token]);

  const subscribe = useCallback((submissionId: number) => {
    if (ws && connected) {
      ws.send(JSON.stringify({
        type: 'subscribe',
        submission_id: submissionId
      }));
    }
  }, [ws, connected]);

  const unsubscribe = useCallback((submissionId: number) => {
    if (ws && connected) {
      ws.send(JSON.stringify({
        type: 'unsubscribe',
        submission_id: submissionId
      }));
    }
  }, [ws, connected]);

  return { connected, lastMessage, subscribe, unsubscribe };
}
```

### Usage in Component

```typescript
function VideoProcessingStatus({ submissionId }: { submissionId: number }) {
  const token = localStorage.getItem('access_token');
  const { connected, lastMessage, subscribe, unsubscribe } = useWebSocket(token);
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState('');

  useEffect(() => {
    if (connected) {
      subscribe(submissionId);
    }
    return () => {
      if (connected) {
        unsubscribe(submissionId);
      }
    };
  }, [connected, submissionId, subscribe, unsubscribe]);

  useEffect(() => {
    if (lastMessage?.submission_id === submissionId) {
      if (lastMessage.type === 'processing_update') {
        setProgress(lastMessage.progress || 0);
        setStage(lastMessage.stage || '');
      } else if (lastMessage.type === 'processing_complete') {
        setProgress(100);
        // Navigate to assessment report
      } else if (lastMessage.type === 'processing_failed') {
        // Show error message
      }
    }
  }, [lastMessage, submissionId]);

  return (
    <div>
      <div>Status: {connected ? 'Connected' : 'Disconnected'}</div>
      <div>Stage: {stage}</div>
      <div>Progress: {progress}%</div>
      <progress value={progress} max={100} />
    </div>
  );
}
```

## Monitoring and Statistics

### Connection Statistics Endpoint

```http
GET /api/ws/stats
```

**Response:**
```json
{
  "total_connections": 15,
  "users_connected": 8,
  "submission_watchers": 5
}
```

**Use cases:**
- Monitor system load
- Track active users
- Debug connection issues

## Security Considerations

### Authentication

- JWT tokens required for all connections
- Tokens validated on connection
- Invalid tokens immediately close connection
- Tokens not logged for security

### Authorization

- Users only receive notifications for their own submissions
- Submission watchers verified against user ownership
- No cross-user data leakage

### Rate Limiting

Consider implementing:
- Maximum connections per user (prevent abuse)
- Message frequency limits (prevent spam)
- Automatic disconnect after inactivity

## Performance Considerations

### Scalability

**Current Implementation:**
- In-memory connection storage
- Single-server design
- Suitable for small to medium deployments

**For Large Scale:**
- Use Redis for distributed connection tracking
- Implement Redis Pub/Sub for cross-server messaging
- Consider WebSocket load balancer (sticky sessions)

### Memory Usage

- Each WebSocket: ~4-8 KB
- 1000 connections: ~4-8 MB
- Automatic cleanup prevents memory leaks

### Message Size

- Keep messages small (< 1 KB)
- Use compression for large payloads
- Avoid sending large binary data

## Error Handling

### Connection Errors

**Client-side:**
- Implement automatic reconnection with exponential backoff
- Show connection status to user
- Queue messages during disconnection

**Server-side:**
- Log all connection errors
- Clean up failed connections
- Monitor error rates

### Send Failures

- Failed sends trigger automatic disconnect
- Error logged with details
- Other connections unaffected

## Testing

### Unit Tests

Located in `tests/test_websocket.py`:

1. **Connection Tests** (4 tests)
   - Connect new user
   - Multiple devices
   - Disconnect
   - Disconnect one of multiple

2. **Subscription Tests** (2 tests)
   - Subscribe to submission
   - Unsubscribe from submission

3. **Message Tests** (3 tests)
   - Personal message
   - Personal message error handling
   - Broadcast to user

4. **Broadcasting Tests** (3 tests)
   - Broadcast to submission watchers
   - Broadcast to all
   - Error recovery during broadcast

5. **Helper Tests** (5 tests)
   - Create processing update
   - Create processing complete
   - Create processing failed
   - Create notification
   - Default severity

6. **Integration Tests** (3 tests)
   - Full subscription flow
   - Multiple users same submission
   - Error recovery during broadcast

**Run tests:**
```bash
cd backend
pytest tests/test_websocket.py -v
```

### Manual Testing

```bash
# Install wscat for WebSocket testing
npm install -g wscat

# Connect with authentication
wscat -c "ws://localhost:8000/api/ws?token=YOUR_JWT_TOKEN"

# After connection, send messages:
{"type": "subscribe", "submission_id": 1}
{"type": "ping"}
{"type": "unsubscribe", "submission_id": 1}
```

## Troubleshooting

### "WebSocket connection failed"

- Check server is running
- Verify WebSocket port is open
- Check firewall settings
- Ensure token is valid

### "Authentication failed"

- Verify JWT token is correct
- Check token hasn't expired
- Ensure user exists in database

### "No messages received"

- Verify subscription to correct submission_id
- Check server logs for errors
- Confirm processing is actually running
- Test with ping/pong

### High Memory Usage

- Check for connection leaks
- Verify cleanup on disconnect
- Monitor active connection count
- Review subscription cleanup

## Future Enhancements

### Planned Features

1. **Message Acknowledgment**: Confirm message delivery
2. **Message History**: Replay missed messages on reconnect
3. **Compression**: Reduce bandwidth for large messages
4. **Binary Messages**: Support for image/video thumbnails
5. **Rooms**: Group subscriptions by category or team

### Advanced Features

1. **Redis Integration**: Distributed connection management
2. **Horizontal Scaling**: Multi-server WebSocket support
3. **Message Queue**: Reliable delivery with persistence
4. **Analytics**: Track message patterns and user engagement

## References

- [WebSocket API Specification](https://websockets.spec.whatwg.org/)
- [FastAPI WebSocket Documentation](https://fastapi.tiangolo.com/advanced/websockets/)
- [WebSocket Client Testing](https://github.com/websockets/wscat)

## Support

For WebSocket-related issues:
- Check server logs for connection errors
- Monitor connection statistics endpoint
- Review client console for connection status
- Test with wscat for server-side debugging
