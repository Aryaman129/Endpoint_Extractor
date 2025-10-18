"""
AI-powered endpoint testing module.
This module uses AI to generate test cases and analyze test results.
"""
import json
import logging
import asyncio
import aiohttp
from typing import Dict, List, Any, Optional, Union
from pathlib import Path

from ..config import (
    AI_PROVIDER, OLLAMA_BASE_URL, OLLAMA_MODEL,
    ENDPOINT_TESTING_PROMPT
)
from ..utils.helpers import extract_json_from_response, format_json
from .endpoint_tester import EndpointTester

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AITester:
    """
    AI-powered endpoint testing.
    Uses AI to generate test cases and analyze test results.
    """
    
    def __init__(self, model: str = None, output_dir: Path = None):
        """Initialize the AI tester."""
        self.model = model or OLLAMA_MODEL
        self.endpoint_tester = EndpointTester(output_dir)
        logger.info(f"Initialized AI tester with model: {self.model}")
    
    async def generate_test_cases(self, endpoint: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generate test cases for an endpoint using AI.
        
        Args:
            endpoint: Endpoint data including URL, method, and other metadata
            
        Returns:
            List of test cases
        """
        try:
            # Prepare the prompt
            prompt = ENDPOINT_TESTING_PROMPT.format(
                endpoint_json=format_json(endpoint)
            )
            
            # Call the AI model
            test_cases = await self._analyze_with_ollama(prompt)
            
            logger.info(f"Generated {len(test_cases)} test cases for endpoint: {endpoint.get('url', '')}")
            
            return test_cases
            
        except Exception as e:
            logger.error(f"Error generating test cases: {e}")
            return []
    
    async def analyze_test_results(self, endpoint: Dict[str, Any], test_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze test results using AI.
        
        Args:
            endpoint: Endpoint data
            test_results: Results from testing the endpoint
            
        Returns:
            Dictionary with analysis results
        """
        try:
            # Prepare the prompt
            prompt = f"""
            You are an API testing expert. Analyze the following test results for an endpoint and provide insights.
            
            Endpoint:
            {format_json(endpoint)}
            
            Test Results:
            {format_json(test_results)}
            
            Provide a detailed analysis of the test results, including:
            1. Overall success/failure rate
            2. Common patterns in successful/failed requests
            3. Potential issues or vulnerabilities
            4. Recommendations for further testing
            
            Format your response as a JSON object with the following structure:
            {{
                "success_rate": "percentage",
                "patterns": ["pattern1", "pattern2", ...],
                "issues": ["issue1", "issue2", ...],
                "recommendations": ["recommendation1", "recommendation2", ...],
                "summary": "A brief summary of the analysis"
            }}
            """
            
            # Call the AI model
            analysis = await self._analyze_with_ollama(prompt)
            
            logger.info(f"Analyzed test results for endpoint: {endpoint.get('url', '')}")
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing test results: {e}")
            return {
                "error": str(e),
                "success_rate": "0%",
                "patterns": [],
                "issues": [f"Error during analysis: {e}"],
                "recommendations": ["Retry the analysis"],
                "summary": "Analysis failed due to an error"
            }
    
    async def test_endpoint(self, endpoint: Dict[str, Any], generate_test_cases: bool = True) -> Dict[str, Any]:
        """
        Test an endpoint using AI-generated test cases.
        
        Args:
            endpoint: Endpoint data
            generate_test_cases: Whether to generate test cases using AI
            
        Returns:
            Dictionary with test results and analysis
        """
        try:
            # Generate test cases if requested
            test_cases = []
            if generate_test_cases:
                test_cases = await self.generate_test_cases(endpoint)
            
            # If no test cases were generated or generation was skipped, use a default test case
            if not test_cases:
                test_cases = [{
                    "name": "Default test",
                    "method": endpoint.get("method", "GET"),
                    "url": endpoint.get("url", ""),
                    "headers": {},
                    "data": None,
                    "params": {},
                    "expected_status": 200
                }]
            
            # Run the tests
            test_results = []
            for test_case in test_cases:
                result = await self.endpoint_tester.test_endpoint(
                    endpoint,
                    headers=test_case.get("headers"),
                    data=test_case.get("data"),
                    params=test_case.get("params")
                )
                
                # Add test case details to the result
                result["test_case"] = test_case
                
                # Add validation
                expected_status = test_case.get("expected_status")
                if expected_status and "status_code" in result:
                    result["status_match"] = result["status_code"] == expected_status
                
                test_results.append(result)
            
            # Analyze the results
            analysis = await self.analyze_test_results(endpoint, test_results)
            
            # Combine results and analysis
            return {
                "endpoint": endpoint,
                "test_cases": test_cases,
                "test_results": test_results,
                "analysis": analysis
            }
            
        except Exception as e:
            logger.error(f"Error testing endpoint: {e}")
            return {
                "endpoint": endpoint,
                "error": str(e),
                "test_cases": [],
                "test_results": [],
                "analysis": {
                    "error": str(e),
                    "success_rate": "0%",
                    "patterns": [],
                    "issues": [f"Error during testing: {e}"],
                    "recommendations": ["Check if the endpoint is accessible"],
                    "summary": "Testing failed due to an error"
                }
            }
    
    async def test_endpoints(self, endpoints: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Test multiple endpoints using AI.
        
        Args:
            endpoints: List of endpoints to test
            
        Returns:
            List of test results
        """
        results = []
        
        for endpoint in endpoints:
            result = await self.test_endpoint(endpoint)
            results.append(result)
        
        # Save results to file
        self.endpoint_tester.save_results(results, "ai_test_results.json")
        
        return results
    
    async def _analyze_with_ollama(self, prompt: str) -> Any:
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
