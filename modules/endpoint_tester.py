"""
Module for testing discovered endpoints.
This module allows for automated testing of endpoints to understand their behavior.
"""
import json
import logging
import asyncio
import aiohttp
import time
from typing import Dict, List, Any, Optional, Union
from pathlib import Path

from ..config import DATA_DIR
from ..utils.helpers import is_json, format_json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class EndpointTester:
    """
    Tests discovered endpoints to understand their behavior.
    """
    
    def __init__(self, output_dir: Path = DATA_DIR):
        """Initialize the endpoint tester."""
        self.output_dir = output_dir
        self.session = None
        self.test_results = []
        logger.info(f"Initialized endpoint tester. Output directory: {output_dir}")
    
    async def setup(self):
        """Set up the HTTP session."""
        if self.session is None:
            self.session = aiohttp.ClientSession()
    
    async def teardown(self):
        """Close the HTTP session."""
        if self.session is not None:
            await self.session.close()
            self.session = None
    
    async def test_endpoint(self, endpoint: Dict[str, Any], headers: Dict[str, str] = None, 
                           data: Any = None, params: Dict[str, str] = None) -> Dict[str, Any]:
        """
        Test an endpoint by sending a request and analyzing the response.
        
        Args:
            endpoint: Endpoint data including URL and method
            headers: Optional headers to include in the request
            data: Optional data to include in the request body
            params: Optional query parameters
            
        Returns:
            Dictionary with test results
        """
        await self.setup()
        
        url = endpoint.get("url", "")
        method = endpoint.get("method", "GET").upper()
        
        if not url:
            return {"error": "No URL provided"}
        
        # Prepare request parameters
        request_kwargs = {
            "headers": headers or {},
            "params": params or {},
            "timeout": 30
        }
        
        # Add data if provided
        if data is not None:
            if isinstance(data, dict):
                request_kwargs["json"] = data
            else:
                request_kwargs["data"] = data
        
        # Add request body from endpoint if available and no data provided
        if data is None and "request_body" in endpoint:
            if isinstance(endpoint["request_body"], dict):
                request_kwargs["json"] = endpoint["request_body"]
            else:
                request_kwargs["data"] = endpoint["request_body"]
        
        # Record start time
        start_time = time.time()
        
        try:
            # Send the request
            logger.info(f"Testing endpoint: {method} {url}")
            
            if method == "GET":
                response = await self.session.get(url, **request_kwargs)
            elif method == "POST":
                response = await self.session.post(url, **request_kwargs)
            elif method == "PUT":
                response = await self.session.put(url, **request_kwargs)
            elif method == "DELETE":
                response = await self.session.delete(url, **request_kwargs)
            elif method == "PATCH":
                response = await self.session.patch(url, **request_kwargs)
            else:
                return {"error": f"Unsupported method: {method}"}
            
            # Record end time
            end_time = time.time()
            response_time = end_time - start_time
            
            # Get response data
            status_code = response.status
            response_headers = dict(response.headers)
            
            # Try to parse response body
            try:
                content_type = response_headers.get("Content-Type", "")
                if "json" in content_type.lower():
                    response_body = await response.json()
                else:
                    response_body = await response.text()
            except Exception as e:
                response_body = f"Error parsing response body: {e}"
            
            # Create test result
            test_result = {
                "url": url,
                "method": method,
                "status_code": status_code,
                "response_time": response_time,
                "response_headers": response_headers,
                "response_body": response_body,
                "timestamp": time.time(),
                "success": 200 <= status_code < 300
            }
            
            # Add test result to the list
            self.test_results.append(test_result)
            
            return test_result
            
        except Exception as e:
            logger.error(f"Error testing endpoint: {e}")
            
            # Create error result
            error_result = {
                "url": url,
                "method": method,
                "error": str(e),
                "timestamp": time.time(),
                "success": False
            }
            
            # Add error result to the list
            self.test_results.append(error_result)
            
            return error_result
    
    async def test_endpoints(self, endpoints: List[Dict[str, Any]], 
                            headers: Dict[str, str] = None) -> List[Dict[str, Any]]:
        """
        Test multiple endpoints.
        
        Args:
            endpoints: List of endpoints to test
            headers: Optional headers to include in all requests
            
        Returns:
            List of test results
        """
        await self.setup()
        
        results = []
        
        for endpoint in endpoints:
            result = await self.test_endpoint(endpoint, headers)
            results.append(result)
        
        await self.teardown()
        
        # Save results to file
        self.save_results(results)
        
        return results
    
    def save_results(self, results: List[Dict[str, Any]], filename: str = "endpoint_test_results.json"):
        """Save test results to a file."""
        try:
            output_file = self.output_dir / filename
            
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2)
            
            logger.info(f"Saved test results to {output_file}")
            
        except Exception as e:
            logger.error(f"Error saving test results: {e}")
    
    def analyze_results(self, results: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Analyze test results to provide insights.
        
        Args:
            results: List of test results to analyze. If None, uses self.test_results.
            
        Returns:
            Dictionary with analysis results
        """
        if results is None:
            results = self.test_results
        
        if not results:
            return {"error": "No test results to analyze"}
        
        # Initialize analysis
        analysis = {
            "total_endpoints": len(results),
            "successful_requests": 0,
            "failed_requests": 0,
            "average_response_time": 0,
            "status_code_distribution": {},
            "error_types": {},
            "content_types": {}
        }
        
        # Calculate metrics
        total_response_time = 0
        
        for result in results:
            # Count successful and failed requests
            if result.get("success", False):
                analysis["successful_requests"] += 1
            else:
                analysis["failed_requests"] += 1
            
            # Add response time to total
            if "response_time" in result:
                total_response_time += result["response_time"]
            
            # Count status codes
            status_code = result.get("status_code")
            if status_code is not None:
                status_code_str = str(status_code)
                if status_code_str in analysis["status_code_distribution"]:
                    analysis["status_code_distribution"][status_code_str] += 1
                else:
                    analysis["status_code_distribution"][status_code_str] = 1
            
            # Count error types
            error = result.get("error")
            if error:
                error_type = type(error).__name__ if not isinstance(error, str) else "Error"
                if error_type in analysis["error_types"]:
                    analysis["error_types"][error_type] += 1
                else:
                    analysis["error_types"][error_type] = 1
            
            # Count content types
            content_type = result.get("response_headers", {}).get("Content-Type", "unknown")
            if content_type in analysis["content_types"]:
                analysis["content_types"][content_type] += 1
            else:
                analysis["content_types"][content_type] = 1
        
        # Calculate average response time
        if analysis["total_endpoints"] > 0:
            analysis["average_response_time"] = total_response_time / analysis["total_endpoints"]
        
        return analysis
