"""
Helper functions for the Endpoint Extractor
"""
import re
import json
import logging
from typing import Dict, List, Any, Optional, Union
from urllib.parse import urlparse, parse_qs

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def is_json(text: str) -> bool:
    """Check if a string is valid JSON."""
    try:
        json.loads(text)
        return True
    except (ValueError, TypeError):
        return False

def extract_json_from_text(text: str) -> Optional[Any]:
    """Extract JSON from text that might contain other content."""
    # Try to find JSON array or object in the text
    json_pattern = r'(\[.*\]|\{.*\})'
    match = re.search(json_pattern, text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    return None

def extract_json_from_response(result_text: str) -> List[Dict[str, Any]]:
    """Extract JSON array from AI response text."""
    # Try to find JSON array in the response
    json_match = re.search(r'\[.*\]', result_text, re.DOTALL)
    if json_match:
        try:
            result_json = json.loads(json_match.group(0))
            return result_json
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON from AI response")

    # If no valid JSON found, try to extract structured data
    try:
        # Look for endpoint sections
        endpoints = []
        sections = re.split(r'\n\s*\d+\.\s+', result_text)

        for section in sections[1:]:  # Skip the first split which is before any numbers
            lines = section.strip().split('\n')
            if not lines:
                continue

            endpoint = {}

            # Extract URL
            url_match = re.search(r'URL:?\s*(https?://[^\s"]+)', section, re.IGNORECASE)
            if url_match:
                endpoint["url"] = url_match.group(1)

            # Extract method
            method_match = re.search(r'Method:?\s*(GET|POST|PUT|DELETE|PATCH)', section, re.IGNORECASE)
            if method_match:
                endpoint["method"] = method_match.group(1)

            # Extract confidence
            confidence_match = re.search(r'Confidence:?\s*(\d+)%', section, re.IGNORECASE)
            if confidence_match:
                endpoint["confidence"] = f"{confidence_match.group(1)}%"

            # Extract explanation
            explanation_match = re.search(r'Explanation:?\s*(.+?)(?=\n\s*URL:|\n\s*Method:|\n\s*Confidence:|\Z)',
                                         section, re.IGNORECASE | re.DOTALL)
            if explanation_match:
                endpoint["explanation"] = explanation_match.group(1).strip()

            if "url" in endpoint and "method" in endpoint:
                endpoints.append(endpoint)

        return endpoints
    except Exception as e:
        logger.error(f"Error extracting structured data: {e}")
        return []

def parse_url(url: str) -> Dict[str, Any]:
    """Parse a URL into its components."""
    parsed = urlparse(url)
    return {
        "scheme": parsed.scheme,
        "netloc": parsed.netloc,
        "path": parsed.path,
        "params": parsed.params,
        "query": parse_qs(parsed.query),
        "fragment": parsed.fragment
    }

def get_content_type(headers: Dict[str, str]) -> str:
    """Extract content type from headers."""
    for header_name, header_value in headers.items():
        if header_name.lower() == "content-type":
            return header_value
    return ""

def is_api_endpoint(url: str) -> bool:
    """
    Determine if a URL is likely an API endpoint.
    This function is intentionally permissive to include more potential endpoints.
    """
    # Common API patterns
    api_patterns = [
        r"/api/",
        r"/v\d+/",
        r"\.json",
        r"\.xml",
        r"/graphql",
        r"/rest/",
        r"/service/",
        r"/endpoint/",
        r"/data/",
        r"/ajax/",
        r"/ws/",
        r"/rpc/",
        r"/srv/",
        r"/action/",
        r"/query",
        r"/get",
        r"/post",
        r"/fetch",
        r"/load",
        r"/wmssrv/",  # SRM-specific pattern
        r"/wmsevent",  # SRM-specific pattern
    ]

    # Check if URL matches any API pattern
    for pattern in api_patterns:
        if re.search(pattern, url, re.IGNORECASE):
            return True

    # Check for query parameters which often indicate API endpoints
    if "?" in url and any(param in url.lower() for param in ["id=", "action=", "type=", "query=", "filter=", "token=", "key="]):
        return True

    # Check for numeric IDs in path segments which often indicate API endpoints
    path_segments = url.split("/")
    for segment in path_segments:
        if segment.isdigit() or (segment and segment[0].isdigit() and any(c.isalpha() for c in segment)):
            return True

    # By default, include more endpoints rather than fewer
    # This is a change from the previous behavior to be more inclusive
    parsed = urlparse(url)
    if parsed.path and parsed.path != "/" and "." not in parsed.path.split("/")[-1]:
        return True

    return False

def categorize_endpoint(url: str, method: str, response_body: Optional[str] = None) -> List[str]:
    """
    Categorize an endpoint based on its URL, method, and response body.
    Returns a list of categories.
    """
    from ..config import (
        AUTHENTICATION_KEYWORDS, DATA_RETRIEVAL_KEYWORDS,
        DATA_MODIFICATION_KEYWORDS, ATTENDANCE_KEYWORDS, MARKS_KEYWORDS
    )

    categories = []
    url_lower = url.lower()

    # Check URL for keywords
    if any(keyword in url_lower for keyword in AUTHENTICATION_KEYWORDS):
        categories.append("authentication")

    if any(keyword in url_lower for keyword in ATTENDANCE_KEYWORDS):
        categories.append("attendance")

    if any(keyword in url_lower for keyword in MARKS_KEYWORDS):
        categories.append("marks")

    # Check method for data operations
    if method in ["GET"]:
        categories.append("data-retrieval")
    elif method in ["POST", "PUT", "PATCH"]:
        categories.append("data-modification")
    elif method in ["DELETE"]:
        categories.append("data-deletion")

    # Check response body if available
    if response_body:
        response_str = str(response_body).lower()

        if any(keyword in response_str for keyword in AUTHENTICATION_KEYWORDS):
            if "authentication" not in categories:
                categories.append("authentication")

        if any(keyword in response_str for keyword in ATTENDANCE_KEYWORDS):
            if "attendance" not in categories:
                categories.append("attendance")

        if any(keyword in response_str for keyword in MARKS_KEYWORDS):
            if "marks" not in categories:
                categories.append("marks")

    return categories

def format_json(obj: Any) -> str:
    """Format JSON with indentation for better readability."""
    return json.dumps(obj, indent=2)

def truncate_string(text: str, max_length: int = 100) -> str:
    """Truncate a string to a maximum length."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."
