"""
AI-powered analyzer for processing captured traffic and identifying relevant endpoints.
"""
import json
import os
import re
import asyncio
import aiohttp
import logging
from typing import List, Dict, Any, Optional, Union

from ..config import (
    AI_PROVIDER, OLLAMA_BASE_URL, OLLAMA_MODEL,
    ENDPOINT_ANALYSIS_PROMPT, WEBSOCKET_ANALYSIS_PROMPT
)
from ..utils.helpers import extract_json_from_response, format_json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AIAnalyzer:
    """
    Analyzes captured traffic using AI to identify and categorize endpoints.
    """
    
    def __init__(self, model: str = None):
        """Initialize the analyzer with the specified model."""
        self.model = model or OLLAMA_MODEL
        logger.info(f"Initialized AI Analyzer with model: {self.model}")
    
    async def analyze_endpoints(self, endpoints: List[Dict[str, Any]], user_query: str) -> List[Dict[str, Any]]:
        """
        Use AI to analyze endpoints based on user's natural language prompt.
        
        Args:
            endpoints: List of endpoint data to analyze
            user_query: Natural language description of what the user is looking for
            
        Returns:
            List of relevant endpoints with explanations
        """
        if not endpoints:
            logger.warning("No endpoints provided for analysis")
            return []
        
        # Prepare endpoint data for the AI
        endpoint_summaries = []
        for endpoint in endpoints:
            # Create a simplified representation of each endpoint
            endpoint_summary = {
                "url": endpoint.get("url", ""),
                "method": endpoint.get("method", ""),
                "status_code": endpoint.get("status", 0),
                "content_type": endpoint.get("content_type", ""),
            }
            
            # Add request body if available and not too large
            if "request_body" in endpoint and endpoint["request_body"]:
                if isinstance(endpoint["request_body"], dict):
                    endpoint_summary["request_body"] = endpoint["request_body"]
                elif isinstance(endpoint["request_body"], str) and len(endpoint["request_body"]) < 5000:
                    endpoint_summary["request_body"] = endpoint["request_body"][:5000]
            
            # Add response body if available and not too large
            if "response_body" in endpoint and endpoint["response_body"]:
                if isinstance(endpoint["response_body"], dict):
                    endpoint_summary["response_body"] = endpoint["response_body"]
                elif isinstance(endpoint["response_body"], str) and len(endpoint["response_body"]) < 5000:
                    endpoint_summary["response_body"] = endpoint["response_body"][:5000]
            
            endpoint_summaries.append(endpoint_summary)
        
        try:
            # Format the prompt with the user query and endpoint data
            prompt = ENDPOINT_ANALYSIS_PROMPT.format(
                user_query=user_query,
                endpoints_json=format_json(endpoint_summaries)
            )
            
            # Call the AI model
            return await self._analyze_with_ollama(prompt)
                
        except Exception as e:
            logger.error(f"Error in AI analysis: {e}")
            return []
    
    async def analyze_websocket_messages(self, messages: List[Dict[str, Any]], user_query: str) -> List[Dict[str, Any]]:
        """
        Use AI to analyze WebSocket messages based on user's natural language prompt.
        
        Args:
            messages: List of WebSocket messages to analyze
            user_query: Natural language description of what the user is looking for
            
        Returns:
            List of relevant messages with explanations
        """
        if not messages:
            logger.warning("No WebSocket messages provided for analysis")
            return []
        
        # Prepare message data for the AI
        message_summaries = []
        for msg in messages:
            # Create a simplified representation of each message
            message_summary = {
                "direction": msg.get("direction", ""),
                "time": msg.get("time", 0),
            }
            
            # Add message data if available
            if "data" in msg:
                if isinstance(msg["data"], dict):
                    message_summary["data"] = msg["data"]
                elif isinstance(msg["data"], str) and len(msg["data"]) < 5000:
                    message_summary["data"] = msg["data"][:5000]
                else:
                    message_summary["data"] = str(msg["data"])[:5000]
            
            message_summaries.append(message_summary)
        
        try:
            # Format the prompt with the user query and message data
            prompt = WEBSOCKET_ANALYSIS_PROMPT.format(
                user_query=user_query,
                messages_json=format_json(message_summaries)
            )
            
            # Call the AI model
            return await self._analyze_with_ollama(prompt)
                
        except Exception as e:
            logger.error(f"Error in WebSocket message analysis: {e}")
            return []
    
    async def _analyze_with_ollama(self, prompt: str) -> List[Dict[str, Any]]:
        """Use local Ollama model for analysis."""
        logger.info(f"Analyzing with Ollama model: {self.model}")
        
        # Prepare the request
        url = f"{OLLAMA_BASE_URL}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "temperature": 0.3,
            "num_predict": 2000
        }
        
        # Make the request
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    result_text = result.get("response", "")
                    logger.debug(f"Ollama response: {result_text[:200]}...")
                    return extract_json_from_response(result_text)
                else:
                    error_text = await response.text()
                    logger.error(f"Error from Ollama API: {error_text}")
                    return []
