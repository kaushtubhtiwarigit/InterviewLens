"""
WebSocket connection manager for real-time status updates.
"""
import logging
from typing import Dict, List, Set
from fastapi import WebSocket, WebSocketDisconnect
import json
from datetime import datetime

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections and broadcasts messages.
    
    Supports:
    - Per-user connections (multiple devices/tabs)
    - Per-submission connections (specific video processing updates)
    - Broadcast to all connections
    """
    
    def __init__(self):
        # Active connections by user_id
        self.active_connections: Dict[int, Set[WebSocket]] = {}
        
        # Active connections by submission_id
        self.submission_watchers: Dict[int, Set[WebSocket]] = {}
        
        # Map WebSocket to user_id for cleanup
        self.ws_to_user: Dict[WebSocket, int] = {}
    
    async def connect(self, websocket: WebSocket, user_id: int):
        """
        Accept and register a new WebSocket connection.
        
        Args:
            websocket: WebSocket connection
            user_id: ID of the authenticated user
        """
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        
        self.active_connections[user_id].add(websocket)
        self.ws_to_user[websocket] = user_id
        
        logger.info(f"User {user_id} connected via WebSocket. Total connections: {len(self.active_connections[user_id])}")
    
    def disconnect(self, websocket: WebSocket):
        """
        Remove a WebSocket connection.
        
        Args:
            websocket: WebSocket connection to remove
        """
        if websocket in self.ws_to_user:
            user_id = self.ws_to_user[websocket]
            
            # Remove from user connections
            if user_id in self.active_connections:
                self.active_connections[user_id].discard(websocket)
                
                # Clean up empty sets
                if not self.active_connections[user_id]:
                    del self.active_connections[user_id]
            
            # Remove from submission watchers
            for submission_id, watchers in list(self.submission_watchers.items()):
                watchers.discard(websocket)
                if not watchers:
                    del self.submission_watchers[submission_id]
            
            # Clean up mapping
            del self.ws_to_user[websocket]
            
            logger.info(f"User {user_id} disconnected from WebSocket")
    
    async def subscribe_to_submission(self, websocket: WebSocket, submission_id: int):
        """
        Subscribe a WebSocket to updates for a specific submission.
        
        Args:
            websocket: WebSocket connection
            submission_id: ID of the submission to watch
        """
        if submission_id not in self.submission_watchers:
            self.submission_watchers[submission_id] = set()
        
        self.submission_watchers[submission_id].add(websocket)
        
        logger.info(f"WebSocket subscribed to submission {submission_id}")
    
    async def unsubscribe_from_submission(self, websocket: WebSocket, submission_id: int):
        """
        Unsubscribe a WebSocket from submission updates.
        
        Args:
            websocket: WebSocket connection
            submission_id: ID of the submission
        """
        if submission_id in self.submission_watchers:
            self.submission_watchers[submission_id].discard(websocket)
            
            # Clean up empty sets
            if not self.submission_watchers[submission_id]:
                del self.submission_watchers[submission_id]
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """
        Send a message to a specific WebSocket connection.
        
        Args:
            message: Message data (will be JSON serialized)
            websocket: Target WebSocket connection
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            self.disconnect(websocket)
    
    async def broadcast_to_user(self, message: dict, user_id: int):
        """
        Broadcast a message to all connections of a specific user.
        
        Args:
            message: Message data (will be JSON serialized)
            user_id: Target user ID
        """
        if user_id not in self.active_connections:
            logger.debug(f"No active connections for user {user_id}")
            return
        
        disconnected = []
        
        for websocket in self.active_connections[user_id]:
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to user {user_id}: {e}")
                disconnected.append(websocket)
        
        # Clean up disconnected websockets
        for ws in disconnected:
            self.disconnect(ws)
    
    async def broadcast_to_submission_watchers(self, message: dict, submission_id: int):
        """
        Broadcast a message to all WebSockets watching a specific submission.
        
        Args:
            message: Message data (will be JSON serialized)
            submission_id: Target submission ID
        """
        if submission_id not in self.submission_watchers:
            logger.debug(f"No watchers for submission {submission_id}")
            return
        
        disconnected = []
        
        for websocket in self.submission_watchers[submission_id]:
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to submission {submission_id} watchers: {e}")
                disconnected.append(websocket)
        
        # Clean up disconnected websockets
        for ws in disconnected:
            self.disconnect(ws)
    
    async def broadcast_to_all(self, message: dict):
        """
        Broadcast a message to all connected clients.
        
        Args:
            message: Message data (will be JSON serialized)
        """
        disconnected = []
        
        for user_id, websockets in self.active_connections.items():
            for websocket in websockets:
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    logger.error(f"Error broadcasting to all: {e}")
                    disconnected.append(websocket)
        
        # Clean up disconnected websockets
        for ws in disconnected:
            self.disconnect(ws)
    
    def get_connection_count(self, user_id: int = None) -> int:
        """
        Get the number of active connections.
        
        Args:
            user_id: If provided, count connections for this user only
            
        Returns:
            Number of active connections
        """
        if user_id:
            return len(self.active_connections.get(user_id, set()))
        
        return sum(len(conns) for conns in self.active_connections.values())


# Global connection manager instance
manager = ConnectionManager()


# Message creation helpers

def create_processing_update(
    submission_id: int,
    stage: str,
    progress: int,
    message: str = None
) -> dict:
    """
    Create a processing status update message.
    
    Args:
        submission_id: ID of the submission being processed
        stage: Current processing stage
        progress: Progress percentage (0-100)
        message: Optional status message
        
    Returns:
        Message dict ready for sending
    """
    return {
        "type": "processing_update",
        "submission_id": submission_id,
        "stage": stage,
        "progress": progress,
        "message": message,
        "timestamp": datetime.utcnow().isoformat()
    }


def create_processing_complete(submission_id: int, assessment_id: int) -> dict:
    """
    Create a processing complete notification.
    
    Args:
        submission_id: ID of the completed submission
        assessment_id: ID of the generated assessment report
        
    Returns:
        Message dict ready for sending
    """
    return {
        "type": "processing_complete",
        "submission_id": submission_id,
        "assessment_id": assessment_id,
        "timestamp": datetime.utcnow().isoformat()
    }


def create_processing_failed(submission_id: int, error: str) -> dict:
    """
    Create a processing failure notification.
    
    Args:
        submission_id: ID of the failed submission
        error: Error message
        
    Returns:
        Message dict ready for sending
    """
    return {
        "type": "processing_failed",
        "submission_id": submission_id,
        "error": error,
        "timestamp": datetime.utcnow().isoformat()
    }


def create_notification(
    notification_type: str,
    title: str,
    message: str,
    severity: str = "info"
) -> dict:
    """
    Create a general notification message.
    
    Args:
        notification_type: Type of notification
        title: Notification title
        message: Notification message
        severity: Severity level (info, success, warning, error)
        
    Returns:
        Message dict ready for sending
    """
    return {
        "type": "notification",
        "notification_type": notification_type,
        "title": title,
        "message": message,
        "severity": severity,
        "timestamp": datetime.utcnow().isoformat()
    }
