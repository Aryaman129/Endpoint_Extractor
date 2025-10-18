"""
Configuration settings for the Endpoint Extractor
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
TEMPLATE_DIR = BASE_DIR / "templates"

# Create directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
TEMPLATE_DIR.mkdir(exist_ok=True)

# AI model configuration
AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama").lower()
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

# Proxy configuration
PROXY_PORT = int(os.getenv("PROXY_PORT", "8080"))
PROXY_HOST = os.getenv("PROXY_HOST", "127.0.0.1")

# WebSocket configuration
WS_ENABLED = os.getenv("WS_ENABLED", "true").lower() == "true"

# Dashboard configuration
DASHBOARD_PORT = int(os.getenv("DASHBOARD_PORT", "8501"))

# Logging configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", str(DATA_DIR / "endpoint_extractor.log"))

# Analysis configuration
MAX_RESPONSE_SIZE = int(os.getenv("MAX_RESPONSE_SIZE", "1000000"))  # 1MB
TIMEOUT = int(os.getenv("TIMEOUT", "30"))  # 30 seconds

# Keywords for endpoint classification
AUTHENTICATION_KEYWORDS = [
    "login", "auth", "token", "jwt", "oauth", "signin", "signup",
    "register", "password", "credential", "session"
]

DATA_RETRIEVAL_KEYWORDS = [
    "get", "list", "fetch", "retrieve", "search", "query", "find",
    "read", "view", "download"
]

DATA_MODIFICATION_KEYWORDS = [
    "post", "put", "patch", "update", "delete", "remove", "create",
    "add", "modify", "upload"
]

ATTENDANCE_KEYWORDS = [
    "attendance", "present", "absent", "leave", "timesheet", "check-in",
    "check-out", "clock", "time", "date", "record", "log", "presence"
]

MARKS_KEYWORDS = [
    "mark", "grade", "score", "result", "exam", "test", "assessment",
    "evaluation", "performance", "gpa", "cgpa", "semester", "point"
]

# AI prompt templates
ENDPOINT_ANALYSIS_PROMPT = """
You are a universal API endpoint analyzer. Your task is to identify the most relevant endpoints
based on the user's request, regardless of the domain or system type. Analyze each endpoint's URL, method, request/response data,
and determine which ones best match what the user is looking for.

For each relevant endpoint, provide a detailed explanation of why it matches the user's request.

User request: "{user_query}"

Available endpoints:
{endpoints_json}

Return only the endpoints that are most relevant to the user's request.
For each endpoint, include:
1. URL
2. Method
3. A detailed explanation of why this endpoint is relevant, focusing on the data it processes
4. A confidence score (0-100%)
5. Any request/response data that supports your conclusion

Format your response as a JSON array of objects with the following structure:
[
  {{
    "url": "https://example.com/api/endpoint",
    "method": "GET",
    "explanation": "This endpoint processes data related to the user's query because...",
    "confidence": 85,
    "request_body": "Include relevant request data here if available",
    "response_body": "Include relevant response data here if available"
  }}
]

Be very specific about why you believe an endpoint is relevant. Look for:
- Keywords in the URL path that match the user's request
- Response data that contains information related to the user's request
- Request parameters that suggest the endpoint's purpose
- Patterns in the data structure that indicate the type of information being processed
- Semantic relationships between the endpoint's data and the user's query

Analyze the data structure deeply, even if the endpoint doesn't explicitly mention keywords from the user's query in its URL.
Consider the actual data being transferred and its purpose.

If you're uncertain about an endpoint, include it with a lower confidence score and explain your reasoning.
"""

WEBSOCKET_ANALYSIS_PROMPT = """
You are a universal WebSocket message analyzer. Your task is to identify messages that are relevant
to the user's request, regardless of the domain or system type. Analyze each message's content and determine which ones contain
data that matches what the user is looking for.

User request: "{user_query}"

Available WebSocket messages:
{messages_json}

Return only the messages that are most relevant to the user's request.
For each message, include:
1. Direction (sent/received)
2. A detailed explanation of why this message is relevant, focusing on the data it contains
3. A confidence score (0-100%)
4. If possible, extract and include the actual data that makes this message relevant

Format your response as a JSON array of objects with the following structure:
[
  {{
    "direction": "received",
    "explanation": "This message contains data relevant to the user's query because...",
    "confidence": 85,
    "relevance": "Detailed explanation of why this data is relevant to the user's query",
    "data": "Include the relevant portion of the data here if available"
  }}
]

Be very specific about why you believe a message is relevant. Look for:
- Data fields that match the user's request
- Message types or operations that suggest the message's purpose
- Patterns in the data structure that indicate the type of information being processed
- Semantic relationships between the message data and the user's query

Analyze the data structure deeply, even if the message doesn't explicitly contain keywords from the user's query.
Consider the actual data being transferred and its purpose.
"""

ENDPOINT_TESTING_PROMPT = """
You are a universal API testing expert. Your task is to generate test cases for the following endpoint,
regardless of the domain or system type. Analyze the endpoint's URL, method, and any available request/response data to create
comprehensive test cases that will help understand how the endpoint works.

Endpoint:
{endpoint_json}

Generate a set of test cases for this endpoint. For each test case, include:
1. A descriptive name
2. The HTTP method to use
3. The URL to call
4. Any headers to include
5. Any data to include in the request body
6. Any query parameters to include
7. The expected status code
8. Any expected response data patterns

Format your response as a JSON array of objects with the following structure:
[
  {{
    "name": "Test valid request with required parameters",
    "method": "GET",
    "url": "https://example.com/api/endpoint",
    "headers": {{
      "Content-Type": "application/json",
      "Authorization": "Bearer {{token}}"
    }},
    "data": {{
      "param1": "value1",
      "param2": "value2"
    }},
    "params": {{
      "query1": "value1",
      "query2": "value2"
    }},
    "expected_status": 200,
    "expected_response_pattern": "Contains data with specific fields"
  }}
]

Create diverse test cases that cover:
- Happy path scenarios (valid inputs that should succeed)
- Edge cases (boundary values, empty values, etc.)
- Error cases (invalid inputs, missing required parameters, etc.)
- Authentication/authorization scenarios (if applicable)
- Different data formats and content types (if applicable)
- Performance considerations (if applicable)

Be creative but realistic in your test cases. Use the available information about the endpoint
to make educated guesses about what might work or fail. Consider the endpoint's purpose and context
to generate the most useful test cases.

After generating the test cases, provide a brief analysis of what the endpoint does and how it fits
into the overall system architecture based on your understanding.
"""
