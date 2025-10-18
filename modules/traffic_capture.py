"""
Traffic capture module for intercepting HTTP/HTTPS requests and WebSocket messages.
"""
import json
import datetime
import base64
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Union

from ..config import DATA_DIR
from ..utils.helpers import is_json, is_api_endpoint, categorize_endpoint

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# File to store captured traffic
TRAFFIC_LOG = DATA_DIR / "traffic_log.json"

class TrafficCapture:
    """
    Base class for traffic capture implementations.
    """

    def __init__(self, output_file: Path = TRAFFIC_LOG):
        """Initialize the traffic capture."""
        self.output_file = output_file
        logger.info(f"Initialized traffic capture. Output file: {output_file}")

    def save_request(self, request_data: Dict[str, Any]) -> None:
        """Save a request to the traffic log."""
        self._save_to_log(request_data)

    def save_response(self, response_data: Dict[str, Any]) -> None:
        """Save a response to the traffic log."""
        self._save_to_log(response_data)

    def save_websocket_message(self, message_data: Dict[str, Any]) -> None:
        """Save a WebSocket message to the traffic log."""
        self._save_to_log(message_data)

    def _save_to_log(self, data: Dict[str, Any]) -> None:
        """Save data to the traffic log file."""
        try:
            with open(self.output_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(data) + "\n")
        except Exception as e:
            logger.error(f"Error saving to traffic log: {e}")

    def load_traffic(self) -> List[Dict[str, Any]]:
        """Load captured traffic from the log file."""
        if not self.output_file.exists():
            logger.warning(f"Traffic log file not found: {self.output_file}")
            return []

        try:
            entries = []
            with open(self.output_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        entries.append(entry)
                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON in traffic log: {line[:100]}...")

            logger.info(f"Loaded {len(entries)} entries from traffic log")
            return entries
        except Exception as e:
            logger.error(f"Error loading traffic log: {e}")
            return []

    def clear_traffic_log(self) -> None:
        """Clear the traffic log file."""
        try:
            if self.output_file.exists():
                self.output_file.unlink()

            # Create an empty file
            self.output_file.touch()
            logger.info(f"Cleared traffic log: {self.output_file}")
        except Exception as e:
            logger.error(f"Error clearing traffic log: {e}")

class MitmproxyCapture:
    """
    Traffic capture implementation using mitmproxy.
    This class is designed to be used as a mitmproxy addon.
    """

    def __init__(self):
        """Initialize the mitmproxy capture."""
        self.traffic_capture = TrafficCapture()
        logger.info("Initialized mitmproxy capture")

    def request(self, flow):
        """
        Capture and log HTTP/HTTPS requests.
        This method is called by mitmproxy for each request.
        """
        try:
            # Extract request data
            request_data = {
                "timestamp": datetime.datetime.now().isoformat(),
                "type": "request",
                "method": flow.request.method,
                "url": flow.request.pretty_url,
                "path": flow.request.path,
                "host": flow.request.host,
                "port": flow.request.port,
                "headers": dict(flow.request.headers),
                "content_type": flow.request.headers.get("Content-Type", ""),
            }

            # Add request body if available and not binary
            if flow.request.content:
                try:
                    content_type = flow.request.headers.get("Content-Type", "")
                    if "json" in content_type.lower():
                        request_data["body"] = json.loads(flow.request.content.decode("utf-8", errors="replace"))
                    elif "form" in content_type.lower():
                        request_data["body"] = flow.request.urlencoded_form
                    elif "text" in content_type.lower() or "javascript" in content_type.lower():
                        request_data["body"] = flow.request.content.decode("utf-8", errors="replace")
                except Exception as e:
                    request_data["body_error"] = str(e)

            # Categorize the endpoint
            request_data["categories"] = categorize_endpoint(
                request_data["url"],
                request_data["method"]
            )

            # Save to log file
            self.traffic_capture.save_request(request_data)

        except Exception as e:
            logger.error(f"Error processing request: {e}")

    def response(self, flow):
        """
        Capture and log HTTP/HTTPS responses.
        This method is called by mitmproxy for each response.
        """
        try:
            # Extract response data
            response_data = {
                "timestamp": datetime.datetime.now().isoformat(),
                "type": "response",
                "url": flow.request.pretty_url,
                "path": flow.request.path,
                "host": flow.request.host,
                "method": flow.request.method,
                "status_code": flow.response.status_code,
                "headers": dict(flow.response.headers),
                "content_type": flow.response.headers.get("Content-Type", ""),
            }

            # Add response body if available and not binary
            if flow.response.content:
                try:
                    content_type = flow.response.headers.get("Content-Type", "")
                    if "json" in content_type.lower():
                        response_data["body"] = json.loads(flow.response.content.decode("utf-8", errors="replace"))
                    elif "text" in content_type.lower() or "javascript" in content_type.lower() or "xml" in content_type.lower():
                        response_data["body"] = flow.response.content.decode("utf-8", errors="replace")
                except Exception as e:
                    response_data["body_error"] = str(e)

            # Categorize the endpoint based on response
            response_data["categories"] = categorize_endpoint(
                response_data["url"],
                response_data["method"],
                response_data.get("body", "")
            )

            # Save to log file
            self.traffic_capture.save_response(response_data)

        except Exception as e:
            logger.error(f"Error processing response: {e}")

    def websocket_message(self, flow):
        """
        Capture and log WebSocket messages.
        This method is called by mitmproxy for each WebSocket message.
        """
        try:
            if not hasattr(flow, "websocket"):
                return

            for message in flow.websocket.messages:
                message_data = {
                    "timestamp": datetime.datetime.now().isoformat(),
                    "type": "websocket",
                    "url": flow.request.pretty_url,
                    "direction": "sent" if message.from_client else "received",
                }

                # Try to decode and parse the message
                try:
                    content = message.content.decode("utf-8")
                    message_data["content"] = content

                    # Try to parse as JSON
                    try:
                        message_data["json"] = json.loads(content)
                    except:
                        pass
                except:
                    # If we can't decode as UTF-8, it might be binary data
                    message_data["content"] = "Binary data"

                    # Try to decode as base64
                    try:
                        message_data["base64"] = base64.b64encode(message.content).decode("utf-8")
                    except:
                        pass

                # Save to log file
                self.traffic_capture.save_websocket_message(message_data)

        except Exception as e:
            logger.error(f"Error processing WebSocket message: {e}")

class HarFileCapture:
    """
    Traffic capture implementation for HAR files.
    """

    def __init__(self, output_file: Path = TRAFFIC_LOG):
        """Initialize the HAR file capture."""
        self.traffic_capture = TrafficCapture(output_file)
        logger.info("Initialized HAR file capture")

    def process_har_file(self, har_content: Union[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Process a HAR file and extract endpoints.

        Args:
            har_content: HAR file content as string or parsed JSON

        Returns:
            List of extracted endpoints
        """
        try:
            # Parse HAR content if it's a string
            if isinstance(har_content, str):
                har_data = json.loads(har_content)
            else:
                har_data = har_content

            entries = har_data.get("log", {}).get("entries", [])
            logger.info(f"Processing HAR file with {len(entries)} entries")

            # Clear existing traffic log
            self.traffic_capture.clear_traffic_log()

            # Process each entry
            for entry in entries:
                self._process_har_entry(entry)

            # Return the processed traffic
            return self.traffic_capture.load_traffic()

        except Exception as e:
            logger.error(f"Error processing HAR file: {e}")
            return []

    def _process_har_entry(self, entry: Dict[str, Any]) -> None:
        """Process a single HAR entry."""
        try:
            request = entry.get("request", {})
            response = entry.get("response", {})

            # Process request
            url = request.get("url", "")
            method = request.get("method", "")

            # Include all endpoints for more comprehensive analysis
            # We'll let the AI determine relevance instead of filtering here

            # Extract request headers
            request_headers = {}
            for header in request.get("headers", []):
                request_headers[header.get("name", "")] = header.get("value", "")

            # Extract request body
            request_body = None
            if "postData" in request:
                post_data = request.get("postData", {})
                if "text" in post_data:
                    text = post_data.get("text", "")
                    mime_type = post_data.get("mimeType", "")

                    if "json" in mime_type.lower() and is_json(text):
                        request_body = json.loads(text)
                    else:
                        request_body = text

            # Create request data
            request_data = {
                "timestamp": entry.get("startedDateTime", ""),
                "type": "request",
                "method": method,
                "url": url,
                "headers": request_headers,
                "content_type": request_headers.get("Content-Type", ""),
                "body": request_body
            }

            # Categorize the endpoint
            request_data["categories"] = categorize_endpoint(url, method)

            # Save request
            self.traffic_capture.save_request(request_data)

            # Process response
            status = response.get("status", 0)

            # Extract response headers
            response_headers = {}
            for header in response.get("headers", []):
                response_headers[header.get("name", "")] = header.get("value", "")

            # Extract response body
            response_body = None
            if "content" in response:
                content = response.get("content", {})
                if "text" in content:
                    text = content.get("text", "")
                    mime_type = content.get("mimeType", "")

                    if "json" in mime_type.lower() and is_json(text):
                        response_body = json.loads(text)
                    else:
                        response_body = text

            # Create response data
            response_data = {
                "timestamp": entry.get("startedDateTime", ""),
                "type": "response",
                "method": method,
                "url": url,
                "status_code": status,
                "headers": response_headers,
                "content_type": response_headers.get("Content-Type", ""),
                "body": response_body
            }

            # Categorize the endpoint based on response
            response_data["categories"] = categorize_endpoint(
                url,
                method,
                response_body
            )

            # Save response
            self.traffic_capture.save_response(response_data)

            # Process WebSocket messages if available
            if "_webSocketMessages" in entry:
                self._process_websocket_messages(entry, url)

        except Exception as e:
            logger.error(f"Error processing HAR entry: {e}")

    def _process_websocket_messages(self, entry: Dict[str, Any], url: str) -> None:
        """Process WebSocket messages from a HAR entry."""
        try:
            ws_messages = entry.get("_webSocketMessages", [])

            if not ws_messages and "_ws" in entry:
                # Try alternative WebSocket format
                ws_messages = entry.get("_ws", {}).get("messages", [])

            # If still no messages, create a placeholder message to indicate WebSocket activity
            if not ws_messages:
                # Create a placeholder message
                placeholder_data = {
                    "timestamp": entry.get("startedDateTime", ""),
                    "type": "websocket",
                    "url": url,
                    "direction": "received",  # Default direction
                    "content": "WebSocket connection detected but no message content available",
                    "data": {
                        "info": "WebSocket connection detected",
                        "url": url,
                        "timestamp": entry.get("startedDateTime", "")
                    }
                }
                self.traffic_capture.save_websocket_message(placeholder_data)
                return

            for msg in ws_messages:
                # Handle different WebSocket message formats
                if isinstance(msg, dict):
                    direction = "sent" if msg.get("outgoing", False) or msg.get("type") == "send" else "received"
                    data = msg.get("data", "") or msg.get("content", "") or msg.get("message", "")
                else:
                    # If message is not a dict, use it as raw data
                    direction = "unknown"
                    data = str(msg)

                # Try to parse as JSON
                parsed_data = None
                if isinstance(data, str) and is_json(data):
                    try:
                        parsed_data = json.loads(data)
                    except:
                        parsed_data = None
                elif isinstance(data, dict):
                    parsed_data = data

                # Create message data
                message_data = {
                    "timestamp": entry.get("startedDateTime", ""),
                    "type": "websocket",
                    "url": url,
                    "direction": direction,
                    "content": data,
                    "data": parsed_data or data  # Use parsed data if available, otherwise raw data
                }

                # Save WebSocket message
                self.traffic_capture.save_websocket_message(message_data)

        except Exception as e:
            logger.error(f"Error processing WebSocket messages: {e}")
            # Create a fallback message to indicate there was an error
            fallback_data = {
                "timestamp": entry.get("startedDateTime", ""),
                "type": "websocket",
                "url": url,
                "direction": "unknown",
                "content": f"Error processing WebSocket message: {str(e)}",
                "data": {
                    "error": str(e),
                    "url": url,
                    "timestamp": entry.get("startedDateTime", "")
                }
            }
            self.traffic_capture.save_websocket_message(fallback_data)

# Create a mitmproxy addon instance
addon = MitmproxyCapture()
