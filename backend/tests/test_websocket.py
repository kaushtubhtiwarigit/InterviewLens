import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from fastapi import WebSocket
from datetime import datetime

from app.services.websocket_manager import (
    ConnectionManager,
    manager,
    create_processing_update,
    create_processing_complete,
    create_processing_failed,
    create_notification
)


@pytest.fixture
def connection_manager():
    """Create a fresh ConnectionManager instance for each test."""
    return ConnectionManager()


@pytest.fixture
def mock_websocket():
    """Create a mock WebSocket."""
    ws = AsyncMock(spec=WebSocket)
    ws.send_json = AsyncMock()
    return ws


@pytest.fixture
def mock_websocket2():
    """Create a second mock WebSocket."""
    ws = AsyncMock(spec=WebSocket)
    ws.send_json = AsyncMock()
    return ws


class TestConnectionManager:
    
    @pytest.mark.asyncio
    async def test_connect_new_user(self, connection_manager, mock_websocket):
        """Test connecting a new user."""
        await connection_manager.connect(mock_websocket, user_id=1)
        
        assert 1 in connection_manager.active_connections
        assert mock_websocket in connection_manager.active_connections[1]
        assert connection_manager.ws_to_user[mock_websocket] == 1
        mock_websocket.accept.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_connect_multiple_devices(self, connection_manager, mock_websocket, mock_websocket2):
        """Test connecting the same user from multiple devices."""
        await connection_manager.connect(mock_websocket, user_id=1)
        await connection_manager.connect(mock_websocket2, user_id=1)
        
        assert len(connection_manager.active_connections[1]) == 2
        assert mock_websocket in connection_manager.active_connections[1]
        assert mock_websocket2 in connection_manager.active_connections[1]
    
    def test_disconnect(self, connection_manager, mock_websocket):
        """Test disconnecting a WebSocket."""
        # Manually set up connection (without calling accept)
        connection_manager.active_connections[1] = {mock_websocket}
        connection_manager.ws_to_user[mock_websocket] = 1
        
        connection_manager.disconnect(mock_websocket)
        
        assert 1 not in connection_manager.active_connections
        assert mock_websocket not in connection_manager.ws_to_user
    
    def test_disconnect_one_of_multiple(self, connection_manager, mock_websocket, mock_websocket2):
        """Test disconnecting one WebSocket when user has multiple connections."""
        connection_manager.active_connections[1] = {mock_websocket, mock_websocket2}
        connection_manager.ws_to_user[mock_websocket] = 1
        connection_manager.ws_to_user[mock_websocket2] = 1
        
        connection_manager.disconnect(mock_websocket)
        
        assert 1 in connection_manager.active_connections
        assert mock_websocket not in connection_manager.active_connections[1]
        assert mock_websocket2 in connection_manager.active_connections[1]
    
    @pytest.mark.asyncio
    async def test_subscribe_to_submission(self, connection_manager, mock_websocket):
        """Test subscribing to submission updates."""
        await connection_manager.subscribe_to_submission(mock_websocket, submission_id=100)
        
        assert 100 in connection_manager.submission_watchers
        assert mock_websocket in connection_manager.submission_watchers[100]
    
    @pytest.mark.asyncio
    async def test_unsubscribe_from_submission(self, connection_manager, mock_websocket):
        """Test unsubscribing from submission updates."""
        # Subscribe first
        await connection_manager.subscribe_to_submission(mock_websocket, submission_id=100)
        
        # Then unsubscribe
        await connection_manager.unsubscribe_from_submission(mock_websocket, submission_id=100)
        
        assert 100 not in connection_manager.submission_watchers
    
    @pytest.mark.asyncio
    async def test_send_personal_message(self, connection_manager, mock_websocket):
        """Test sending a message to a specific WebSocket."""
        message = {"type": "test", "data": "hello"}
        
        await connection_manager.send_personal_message(message, mock_websocket)
        
        mock_websocket.send_json.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_send_personal_message_error(self, connection_manager, mock_websocket):
        """Test error handling when sending personal message fails."""
        connection_manager.ws_to_user[mock_websocket] = 1
        connection_manager.active_connections[1] = {mock_websocket}
        
        mock_websocket.send_json.side_effect = Exception("Connection error")
        
        message = {"type": "test", "data": "hello"}
        await connection_manager.send_personal_message(message, mock_websocket)
        
        # Should disconnect on error
        assert mock_websocket not in connection_manager.ws_to_user
    
    @pytest.mark.asyncio
    async def test_broadcast_to_user(self, connection_manager, mock_websocket, mock_websocket2):
        """Test broadcasting to all connections of a user."""
        connection_manager.active_connections[1] = {mock_websocket, mock_websocket2}
        connection_manager.ws_to_user[mock_websocket] = 1
        connection_manager.ws_to_user[mock_websocket2] = 1
        
        message = {"type": "broadcast", "data": "hello all"}
        
        await connection_manager.broadcast_to_user(message, user_id=1)
        
        mock_websocket.send_json.assert_called_once_with(message)
        mock_websocket2.send_json.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_broadcast_to_user_no_connections(self, connection_manager):
        """Test broadcasting to a user with no active connections."""
        message = {"type": "broadcast", "data": "hello"}
        
        # Should not raise an exception
        await connection_manager.broadcast_to_user(message, user_id=999)
    
    @pytest.mark.asyncio
    async def test_broadcast_to_submission_watchers(self, connection_manager, mock_websocket, mock_websocket2):
        """Test broadcasting to all submission watchers."""
        connection_manager.submission_watchers[100] = {mock_websocket, mock_websocket2}
        connection_manager.ws_to_user[mock_websocket] = 1
        connection_manager.ws_to_user[mock_websocket2] = 2
        
        message = {"type": "processing_update", "submission_id": 100}
        
        await connection_manager.broadcast_to_submission_watchers(message, submission_id=100)
        
        mock_websocket.send_json.assert_called_once_with(message)
        mock_websocket2.send_json.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_broadcast_to_all(self, connection_manager, mock_websocket, mock_websocket2):
        """Test broadcasting to all connected clients."""
        connection_manager.active_connections[1] = {mock_websocket}
        connection_manager.active_connections[2] = {mock_websocket2}
        
        message = {"type": "announcement", "data": "system update"}
        
        await connection_manager.broadcast_to_all(message)
        
        mock_websocket.send_json.assert_called_once_with(message)
        mock_websocket2.send_json.assert_called_once_with(message)
    
    def test_get_connection_count_all(self, connection_manager, mock_websocket, mock_websocket2):
        """Test getting total connection count."""
        connection_manager.active_connections[1] = {mock_websocket}
        connection_manager.active_connections[2] = {mock_websocket2}
        
        count = connection_manager.get_connection_count()
        
        assert count == 2
    
    def test_get_connection_count_specific_user(self, connection_manager, mock_websocket, mock_websocket2):
        """Test getting connection count for a specific user."""
        connection_manager.active_connections[1] = {mock_websocket, mock_websocket2}
        
        count = connection_manager.get_connection_count(user_id=1)
        
        assert count == 2
    
    def test_get_connection_count_no_connections(self, connection_manager):
        """Test getting connection count when no connections exist."""
        count = connection_manager.get_connection_count()
        assert count == 0
        
        count = connection_manager.get_connection_count(user_id=1)
        assert count == 0


class TestMessageHelpers:
    
    def test_create_processing_update(self):
        """Test creating a processing update message."""
        message = create_processing_update(
            submission_id=123,
            stage="transcribing",
            progress=50,
            message="Transcribing audio"
        )
        
        assert message["type"] == "processing_update"
        assert message["submission_id"] == 123
        assert message["stage"] == "transcribing"
        assert message["progress"] == 50
        assert message["message"] == "Transcribing audio"
        assert "timestamp" in message
    
    def test_create_processing_update_no_message(self):
        """Test creating a processing update without optional message."""
        message = create_processing_update(
            submission_id=123,
            stage="transcribing",
            progress=50
        )
        
        assert message["message"] is None
    
    def test_create_processing_complete(self):
        """Test creating a processing complete message."""
        message = create_processing_complete(
            submission_id=123,
            assessment_id=456
        )
        
        assert message["type"] == "processing_complete"
        assert message["submission_id"] == 123
        assert message["assessment_id"] == 456
        assert "timestamp" in message
    
    def test_create_processing_failed(self):
        """Test creating a processing failed message."""
        message = create_processing_failed(
            submission_id=123,
            error="Audio extraction failed"
        )
        
        assert message["type"] == "processing_failed"
        assert message["submission_id"] == 123
        assert message["error"] == "Audio extraction failed"
        assert "timestamp" in message
    
    def test_create_notification(self):
        """Test creating a general notification."""
        message = create_notification(
            notification_type="system",
            title="System Update",
            message="New features available",
            severity="info"
        )
        
        assert message["type"] == "notification"
        assert message["notification_type"] == "system"
        assert message["title"] == "System Update"
        assert message["message"] == "New features available"
        assert message["severity"] == "info"
        assert "timestamp" in message
    
    def test_create_notification_default_severity(self):
        """Test creating a notification with default severity."""
        message = create_notification(
            notification_type="system",
            title="Update",
            message="Something happened"
        )
        
        assert message["severity"] == "info"


class TestWebSocketIntegration:
    
    @pytest.mark.asyncio
    async def test_full_subscription_flow(self, connection_manager, mock_websocket):
        """Test complete subscription workflow."""
        # Connect
        await connection_manager.connect(mock_websocket, user_id=1)
        
        # Subscribe to submission
        await connection_manager.subscribe_to_submission(mock_websocket, submission_id=100)
        
        # Send update to submission watchers
        message = create_processing_update(100, "transcribing", 50)
        await connection_manager.broadcast_to_submission_watchers(message, submission_id=100)
        
        # Verify message was sent
        mock_websocket.send_json.assert_called_with(message)
        
        # Unsubscribe
        await connection_manager.unsubscribe_from_submission(mock_websocket, submission_id=100)
        
        # Reset mock
        mock_websocket.send_json.reset_mock()
        
        # Send another update (should not be received)
        await connection_manager.broadcast_to_submission_watchers(message, submission_id=100)
        
        # Verify no message was sent
        mock_websocket.send_json.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_multiple_users_same_submission(self, connection_manager, mock_websocket, mock_websocket2):
        """Test multiple users watching the same submission."""
        await connection_manager.connect(mock_websocket, user_id=1)
        await connection_manager.connect(mock_websocket2, user_id=2)
        
        await connection_manager.subscribe_to_submission(mock_websocket, submission_id=100)
        await connection_manager.subscribe_to_submission(mock_websocket2, submission_id=100)
        
        message = create_processing_update(100, "analyzing_speech", 70)
        await connection_manager.broadcast_to_submission_watchers(message, submission_id=100)
        
        # Both should receive the update
        mock_websocket.send_json.assert_called_once_with(message)
        mock_websocket2.send_json.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_error_recovery_during_broadcast(self, connection_manager, mock_websocket, mock_websocket2):
        """Test that one failed connection doesn't affect others."""
        connection_manager.active_connections[1] = {mock_websocket}
        connection_manager.active_connections[2] = {mock_websocket2}
        connection_manager.ws_to_user[mock_websocket] = 1
        connection_manager.ws_to_user[mock_websocket2] = 2
        
        # Make first websocket fail
        mock_websocket.send_json.side_effect = Exception("Connection lost")
        
        message = {"type": "test"}
        await connection_manager.broadcast_to_all(message)
        
        # First should be disconnected
        assert mock_websocket not in connection_manager.ws_to_user
        
        # Second should still receive message
        mock_websocket2.send_json.assert_called_once_with(message)
