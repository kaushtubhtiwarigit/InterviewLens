"""
WebSocket endpoints for real-time notifications.
"""
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
import json

from app.core.database import get_db
from app.core.dependencies import get_current_user_ws
from app.services.websocket_manager import manager
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT authentication token"),
    db: Session = Depends(get_db)
):
    """
    WebSocket endpoint for real-time notifications.
    
    Authentication:
    - Pass JWT token as query parameter: ws://host/ws?token=YOUR_JWT_TOKEN
    
    Message Types (from server):
    - processing_update: Video processing status updates
    - processing_complete: Processing finished successfully
    - processing_failed: Processing encountered an error
    - notification: General notifications
    
    Message Types (from client):
    - subscribe: Subscribe to updates for a specific submission
    - unsubscribe: Unsubscribe from submission updates
    - ping: Keep-alive ping (server responds with pong)
    
    Example client messages:
    ```json
    {"type": "subscribe", "submission_id": 123}
    {"type": "unsubscribe", "submission_id": 123}
    {"type": "ping"}
    ```
    """
    # Authenticate user
    try:
        user = await get_current_user_ws(token, db)
        if not user:
            await websocket.close(code=1008, reason="Authentication failed")
            return
    except Exception as e:
        logger.error(f"WebSocket authentication error: {e}")
        await websocket.close(code=1008, reason="Authentication error")
        return
    
    # Connect the WebSocket
    await manager.connect(websocket, user.id)
    
    # Send connection confirmation
    await manager.send_personal_message({
        "type": "connected",
        "message": "WebSocket connection established",
        "user_id": user.id
    }, websocket)
    
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                message_type = message.get("type")
                
                if message_type == "subscribe":
                    submission_id = message.get("submission_id")
                    if submission_id:
                        await manager.subscribe_to_submission(websocket, submission_id)
                        await manager.send_personal_message({
                            "type": "subscribed",
                            "submission_id": submission_id
                        }, websocket)
                        logger.info(f"User {user.id} subscribed to submission {submission_id}")
                
                elif message_type == "unsubscribe":
                    submission_id = message.get("submission_id")
                    if submission_id:
                        await manager.unsubscribe_from_submission(websocket, submission_id)
                        await manager.send_personal_message({
                            "type": "unsubscribed",
                            "submission_id": submission_id
                        }, websocket)
                        logger.info(f"User {user.id} unsubscribed from submission {submission_id}")
                
                elif message_type == "ping":
                    await manager.send_personal_message({
                        "type": "pong"
                    }, websocket)
                
                else:
                    await manager.send_personal_message({
                        "type": "error",
                        "message": f"Unknown message type: {message_type}"
                    }, websocket)
            
            except json.JSONDecodeError:
                await manager.send_personal_message({
                    "type": "error",
                    "message": "Invalid JSON format"
                }, websocket)
            
            except Exception as e:
                logger.error(f"Error processing WebSocket message: {e}")
                await manager.send_personal_message({
                    "type": "error",
                    "message": "Error processing message"
                }, websocket)
    
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info(f"User {user.id} WebSocket disconnected")
    
    except Exception as e:
        logger.error(f"WebSocket error for user {user.id}: {e}")
        manager.disconnect(websocket)


@router.get("/ws/stats")
async def get_websocket_stats():
    """
    Get WebSocket connection statistics.
    
    Returns:
    - total_connections: Total number of active WebSocket connections
    - users_connected: Number of users with at least one active connection
    """
    total_connections = manager.get_connection_count()
    users_connected = len(manager.active_connections)
    
    return {
        "total_connections": total_connections,
        "users_connected": users_connected,
        "submission_watchers": len(manager.submission_watchers)
    }
