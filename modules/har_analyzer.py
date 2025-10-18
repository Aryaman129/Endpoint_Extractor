"""
Module for analyzing HAR files to extract and analyze endpoints.
"""
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Union

from ..config import DATA_DIR
from .traffic_capture import HarFileCapture
from .ai_analyzer import AIAnalyzer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class HarAnalyzer:
    """
    Analyzes HAR files to extract and analyze endpoints.
    """
    
    def __init__(self, model: str = None):
        """Initialize the HAR analyzer."""
        self.har_capture = HarFileCapture()
        self.ai_analyzer = AIAnalyzer(model)
        logger.info("Initialized HAR analyzer")
    
    async def analyze_har_file(self, har_content: Union[str, Dict[str, Any]], user_query: str) -> Dict[str, Any]:
        """
        Analyze a HAR file to find endpoints matching the user's query.
        
        Args:
            har_content: HAR file content as string or parsed JSON
            user_query: Natural language description of what the user is looking for
            
        Returns:
            Dictionary with analysis results
        """
        try:
            # Process the HAR file to extract endpoints
            endpoints = self.har_capture.process_har_file(har_content)
            logger.info(f"Extracted {len(endpoints)} endpoints from HAR file")
            
            # Group endpoints by URL and method
            grouped_endpoints = self._group_endpoints(endpoints)
            logger.info(f"Grouped into {len(grouped_endpoints)} unique endpoints")
            
            # Extract WebSocket messages
            websocket_messages = [e for e in endpoints if e.get("type") == "websocket"]
            logger.info(f"Found {len(websocket_messages)} WebSocket messages")
            
            # Analyze endpoints with AI
            relevant_endpoints = await self.ai_analyzer.analyze_endpoints(grouped_endpoints, user_query)
            logger.info(f"Found {len(relevant_endpoints)} relevant endpoints")
            
            # Analyze WebSocket messages with AI if there are any
            relevant_ws_messages = []
            if websocket_messages:
                relevant_ws_messages = await self.ai_analyzer.analyze_websocket_messages(websocket_messages, user_query)
                logger.info(f"Found {len(relevant_ws_messages)} relevant WebSocket messages")
            
            # Return the analysis results
            return {
                "total_endpoints": len(grouped_endpoints),
                "total_ws_messages": len(websocket_messages),
                "relevant_endpoints": relevant_endpoints,
                "relevant_ws_messages": relevant_ws_messages,
                "user_query": user_query
            }
            
        except Exception as e:
            logger.error(f"Error analyzing HAR file: {e}")
            return {
                "error": str(e),
                "total_endpoints": 0,
                "total_ws_messages": 0,
                "relevant_endpoints": [],
                "relevant_ws_messages": [],
                "user_query": user_query
            }
    
    def _group_endpoints(self, endpoints: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Group endpoints by URL and method to avoid duplicates.
        Combines request and response data for each endpoint.
        """
        endpoint_map = {}
        
        for entry in endpoints:
            # Skip WebSocket messages
            if entry.get("type") == "websocket":
                continue
            
            url = entry.get("url", "")
            method = entry.get("method", "")
            
            # Create a unique key for this endpoint
            key = f"{method} {url}"
            
            # Initialize endpoint if not exists
            if key not in endpoint_map:
                endpoint_map[key] = {
                    "url": url,
                    "method": method,
                    "requests": [],
                    "responses": [],
                    "categories": set()
                }
            
            # Add this entry to the appropriate list
            if entry.get("type") == "request":
                endpoint_map[key]["requests"].append(entry)
                
                # Add request body if available
                if "body" in entry and entry["body"] and "request_body" not in endpoint_map[key]:
                    endpoint_map[key]["request_body"] = entry["body"]
                
            elif entry.get("type") == "response":
                endpoint_map[key]["responses"].append(entry)
                
                # Add response body if available
                if "body" in entry and entry["body"] and "response_body" not in endpoint_map[key]:
                    endpoint_map[key]["response_body"] = entry["body"]
                
                # Add status code if available
                if "status_code" in entry and "status" not in endpoint_map[key]:
                    endpoint_map[key]["status"] = entry["status_code"]
            
            # Add categories
            if "categories" in entry:
                if isinstance(entry["categories"], list):
                    endpoint_map[key]["categories"].update(entry["categories"])
                elif isinstance(entry["categories"], str):
                    endpoint_map[key]["categories"].add(entry["categories"])
        
        # Convert sets to lists for JSON serialization
        for endpoint in endpoint_map.values():
            endpoint["categories"] = list(endpoint["categories"])
        
        return list(endpoint_map.values())
