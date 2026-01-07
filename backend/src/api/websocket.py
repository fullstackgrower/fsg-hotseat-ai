"""WebSocket manager for real-time interview sessions."""

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from weakref import WeakSet

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


@dataclass
class WebSocketMessage:
    """WebSocket message structure."""

    type: str
    timestamp: int
    payload: dict[str, Any]

    def to_json(self) -> str:
        return json.dumps({
            "type": self.type,
            "timestamp": self.timestamp,
            "payload": self.payload,
        })

    @classmethod
    def from_json(cls, data: str) -> "WebSocketMessage":
        parsed = json.loads(data)
        return cls(
            type=parsed["type"],
            timestamp=parsed.get("timestamp", int(time.time() * 1000)),
            payload=parsed.get("payload", {}),
        )


@dataclass
class SessionConnection:
    """Active WebSocket connection for a session."""

    websocket: WebSocket
    session_id: str
    connected_at: float = field(default_factory=time.time)
    last_activity: float = field(default_factory=time.time)

    async def send(self, message: WebSocketMessage) -> None:
        """Send a message to the client."""
        try:
            await self.websocket.send_text(message.to_json())
            self.last_activity = time.time()
        except Exception as e:
            logger.error(f"Failed to send message: {e}")

    async def send_json(self, data: dict) -> None:
        """Send raw JSON to the client."""
        try:
            await self.websocket.send_json(data)
            self.last_activity = time.time()
        except Exception as e:
            logger.error(f"Failed to send JSON: {e}")


class WebSocketManager:
    """
    Manages WebSocket connections for interview sessions.

    Handles:
    - Connection lifecycle
    - Message routing
    - Session state broadcasting
    - Reconnection support
    """

    def __init__(self):
        self._connections: dict[str, SessionConnection] = {}
        self._message_handlers: dict[str, list[Callable]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, session_id: str) -> SessionConnection:
        """
        Accept a new WebSocket connection.

        Args:
            websocket: FastAPI WebSocket
            session_id: Interview session ID

        Returns:
            SessionConnection object
        """
        await websocket.accept()

        async with self._lock:
            # Close existing connection for this session (if any)
            if session_id in self._connections:
                old_conn = self._connections[session_id]
                try:
                    await old_conn.websocket.close()
                except Exception as e:
                    logger.debug(f"Error closing old websocket during reconnect: {e}")

            # Create new connection
            connection = SessionConnection(
                websocket=websocket,
                session_id=session_id,
            )
            self._connections[session_id] = connection

        logger.info(f"WebSocket connected for session: {session_id}")
        return connection

    async def disconnect(self, session_id: str) -> None:
        """
        Handle client disconnection.

        Args:
            session_id: Interview session ID
        """
        async with self._lock:
            if session_id in self._connections:
                del self._connections[session_id]
                logger.info(f"WebSocket disconnected for session: {session_id}")

    def get_connection(self, session_id: str) -> Optional[SessionConnection]:
        """Get active connection for a session."""
        return self._connections.get(session_id)

    def is_connected(self, session_id: str) -> bool:
        """Check if a session has an active connection."""
        return session_id in self._connections

    async def send_to_session(
        self,
        session_id: str,
        message_type: str,
        payload: dict,
    ) -> bool:
        """
        Send a message to a specific session.

        Args:
            session_id: Target session ID
            message_type: Message type
            payload: Message payload

        Returns:
            True if message was sent
        """
        connection = self.get_connection(session_id)
        if not connection:
            return False

        message = WebSocketMessage(
            type=message_type,
            timestamp=int(time.time() * 1000),
            payload=payload,
        )

        await connection.send(message)
        return True

    async def broadcast(self, message_type: str, payload: dict) -> int:
        """
        Broadcast a message to all connected sessions.

        Args:
            message_type: Message type
            payload: Message payload

        Returns:
            Number of sessions that received the message
        """
        message = WebSocketMessage(
            type=message_type,
            timestamp=int(time.time() * 1000),
            payload=payload,
        )

        sent_count = 0
        for connection in list(self._connections.values()):
            try:
                await connection.send(message)
                sent_count += 1
            except Exception as e:
                logger.debug(f"Error broadcasting to connection: {e}")

        return sent_count

    def on_message(self, message_type: str):
        """
        Decorator to register a message handler.

        Usage:
            @ws_manager.on_message("AUDIO_CHUNK")
            async def handle_audio(session_id: str, payload: dict):
                ...
        """
        def decorator(handler: Callable):
            if message_type not in self._message_handlers:
                self._message_handlers[message_type] = []
            self._message_handlers[message_type].append(handler)
            return handler
        return decorator

    async def handle_message(
        self,
        session_id: str,
        message: WebSocketMessage,
    ) -> None:
        """
        Route a message to registered handlers.

        Args:
            session_id: Source session ID
            message: Received message
        """
        handlers = self._message_handlers.get(message.type, [])

        for handler in handlers:
            try:
                await handler(session_id, message.payload)
            except Exception as e:
                logger.error(f"Handler error for {message.type}: {e}")

    async def listen(self, connection: SessionConnection) -> None:
        """
        Listen for messages from a connection.

        Args:
            connection: Active WebSocket connection
        """
        try:
            while True:
                data = await connection.websocket.receive_text()
                message = WebSocketMessage.from_json(data)
                connection.last_activity = time.time()

                await self.handle_message(connection.session_id, message)

        except WebSocketDisconnect:
            await self.disconnect(connection.session_id)
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
            await self.disconnect(connection.session_id)

    @property
    def active_sessions(self) -> list[str]:
        """Get list of sessions with active connections."""
        return list(self._connections.keys())

    @property
    def connection_count(self) -> int:
        """Get number of active connections."""
        return len(self._connections)


# Global WebSocket manager
ws_manager = WebSocketManager()
manager = ws_manager  # Alias for backward compatibility
