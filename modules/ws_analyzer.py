"""
Module for analyzing WebSocket messages.
"""
import json
import logging
import base64
from typing import Dict, List, Any, Optional, Union

from ..utils.helpers import is_json
from .ai_analyzer import AIAnalyzer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class WebSocketAnalyzer:
    """
    Analyzes WebSocket messages to identify relevant data.
    """
    
    def __init__(self, model: str = None):
        """Initialize the WebSocket analyzer."""
        self.ai_analyzer = AIAnalyzer(model)
        logger.info("Initialized WebSocket analyzer")
    
    async def analyze_messages(self, messages: List[Dict[str, Any]], user_query: str) -> List[Dict[str, Any]]:
        """
        Analyze WebSocket messages to find those matching the user's query.
        
        Args:
            messages: List of WebSocket messages to analyze
            user_query: Natural language description of what the user is looking for
            
        Returns:
            List of relevant messages with explanations
        """
        try:
            # Preprocess messages
            processed_messages = self._preprocess_messages(messages)
            logger.info(f"Preprocessed {len(processed_messages)} WebSocket messages")
            
            # Use AI to analyze messages
            relevant_messages = await self.ai_analyzer.analyze_websocket_messages(processed_messages, user_query)
            logger.info(f"Found {len(relevant_messages)} relevant WebSocket messages")
            
            return relevant_messages
            
        except Exception as e:
            logger.error(f"Error analyzing WebSocket messages: {e}")
            return []
    
    def _preprocess_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Preprocess WebSocket messages for analysis.
        Attempts to parse message content and extract structured data.
        """
        processed_messages = []
        
        for msg in messages:
            processed_msg = {
                "url": msg.get("url", ""),
                "direction": msg.get("direction", ""),
                "timestamp": msg.get("timestamp", ""),
                "type": "websocket",
            }
            
            # Process content
            if "content" in msg:
                content = msg["content"]
                processed_msg["data"] = content
                
                # Try to parse as JSON if not already parsed
                if "json" not in msg and isinstance(content, str) and is_json(content):
                    try:
                        processed_msg["data"] = json.loads(content)
                    except:
                        pass
                elif "json" in msg and msg["json"]:
                    processed_msg["data"] = msg["json"]
            
            # Handle base64 encoded data
            elif "base64" in msg:
                try:
                    decoded = base64.b64decode(msg["base64"]).decode("utf-8", errors="replace")
                    processed_msg["data"] = decoded
                    
                    # Try to parse as JSON
                    if is_json(decoded):
                        try:
                            processed_msg["data"] = json.loads(decoded)
                        except:
                            pass
                except:
                    processed_msg["data"] = f"Base64 encoded data: {msg['base64'][:100]}..."
            
            processed_messages.append(processed_msg)
        
        return processed_messages
