"""
Streamlit dashboard for the Endpoint Extractor.
"""
import os
import json
import asyncio
import sys
import streamlit as st
from pathlib import Path
from typing import Dict, List, Any, Optional, Union

# Add the parent directory to the path
sys.path.append(str(Path(__file__).parent.parent))

from endpoint_extractor.config import DATA_DIR
from endpoint_extractor.modules.har_analyzer import HarAnalyzer
from endpoint_extractor.modules.ws_analyzer import WebSocketAnalyzer
from endpoint_extractor.modules.ai_tester import AITester
from endpoint_extractor.utils.helpers import truncate_string

# Set page configuration
st.set_page_config(
    page_title="Endpoint Extractor",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .main .block-container {
        padding-top: 2rem;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #f0f2f6;
        border-radius: 4px 4px 0 0;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #e6f0ff;
    }
    .endpoint-card {
        border: 1px solid #ddd;
        border-radius: 5px;
        padding: 15px;
        margin-bottom: 10px;
        background-color: #f9f9f9;
    }
    .endpoint-url {
        font-weight: bold;
        color: #1e88e5;
    }
    .endpoint-method {
        font-weight: bold;
        padding: 3px 8px;
        border-radius: 3px;
        margin-right: 10px;
    }
    .method-get {
        background-color: #61affe;
        color: white;
    }
    .method-post {
        background-color: #49cc90;
        color: white;
    }
    .method-put {
        background-color: #fca130;
        color: white;
    }
    .method-delete {
        background-color: #f93e3e;
        color: white;
    }
    .method-patch {
        background-color: #50e3c2;
        color: white;
    }
    .confidence {
        float: right;
        padding: 3px 8px;
        border-radius: 3px;
        background-color: #e8f5e9;
        color: #2e7d32;
    }
    .explanation {
        margin-top: 10px;
        padding: 10px;
        background-color: #f5f5f5;
        border-left: 3px solid #1e88e5;
    }
    .ws-message {
        border: 1px solid #ddd;
        border-radius: 5px;
        padding: 15px;
        margin-bottom: 10px;
        background-color: #f9f9f9;
    }
    .ws-direction-sent {
        color: #2e7d32;
    }
    .ws-direction-received {
        color: #1e88e5;
    }
    .json-viewer {
        background-color: #f5f5f5;
        padding: 10px;
        border-radius: 5px;
        font-family: monospace;
        white-space: pre-wrap;
        overflow-x: auto;
    }
</style>
""", unsafe_allow_html=True)

def run_async(func):
    """Run an async function in Streamlit."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    result = loop.run_until_complete(func)
    loop.close()
    return result

def display_endpoint(endpoint: Dict[str, Any]):
    """Display an endpoint card."""
    method = endpoint.get("method", "").upper()
    method_class = f"method-{method.lower()}" if method.lower() in ["get", "post", "put", "delete", "patch"] else ""

    st.markdown(f"""
    <div class="endpoint-card">
        <span class="endpoint-method {method_class}">{method}</span>
        <span class="endpoint-url">{endpoint.get("url", "")}</span>
        <span class="confidence">{endpoint.get("confidence", "")}</span>
        <div class="explanation">{endpoint.get("explanation", "")}</div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("View Details"):
        # Display request body if available
        if "request_body" in endpoint and endpoint["request_body"]:
            st.subheader("Request Body")
            if isinstance(endpoint["request_body"], dict):
                st.json(endpoint["request_body"])
            else:
                st.code(truncate_string(str(endpoint["request_body"]), 1000), language="json")

        # Display response body if available
        if "response_body" in endpoint and endpoint["response_body"]:
            st.subheader("Response Body")
            if isinstance(endpoint["response_body"], dict):
                st.json(endpoint["response_body"])
            else:
                st.code(truncate_string(str(endpoint["response_body"]), 1000), language="json")

def display_websocket_message(message: Dict[str, Any]):
    """Display a WebSocket message card."""
    direction = message.get("direction", "").lower()
    direction_class = f"ws-direction-{direction}" if direction in ["sent", "received"] else ""

    st.markdown(f"""
    <div class="ws-message">
        <span class="{direction_class}">Direction: {direction.capitalize()}</span>
        <span class="confidence" style="float: right;">{message.get("confidence", "")}</span>
        <div class="explanation">{message.get("explanation", "")}</div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("View Message Data"):
        if "data" in message:
            if isinstance(message["data"], dict):
                st.json(message["data"])
            else:
                st.code(truncate_string(str(message["data"]), 1000), language="json")

def main():
    """Main function for the Streamlit dashboard."""
    st.title("🔍 AI-Powered Endpoint Extractor")

    st.markdown("""
    This tool helps you discover and analyze API endpoints and WebSocket messages in web applications.
    Upload a HAR file, enter what you're looking for, and let AI find the relevant endpoints for you.
    """)

    # Sidebar
    st.sidebar.title("Configuration")

    # Model selection
    model_options = ["llama3", "phi3", "qwen2", "llava", "bakllava"]
    selected_model = st.sidebar.selectbox("Select AI Model", model_options)

    # File upload
    uploaded_file = st.sidebar.file_uploader("Upload HAR File", type=["har", "json"])

    # User query
    user_query = st.text_input("What are you looking for?",
                              placeholder="E.g., 'Find attendance endpoints' or 'Show me endpoints that return student marks'")

    # Process button
    analyze_button = st.button("Analyze", type="primary")

    # Initialize session state
    if "analysis_results" not in st.session_state:
        st.session_state.analysis_results = None

    # Process HAR file
    if uploaded_file is not None and analyze_button and user_query:
        with st.spinner("Analyzing HAR file..."):
            # Read the file
            har_content = uploaded_file.read().decode("utf-8")

            # Initialize analyzer
            har_analyzer = HarAnalyzer(model=selected_model)

            # Run analysis
            analysis_results = run_async(har_analyzer.analyze_har_file(har_content, user_query))

            # Store results in session state
            st.session_state.analysis_results = analysis_results

    # Display results
    if st.session_state.analysis_results:
        results = st.session_state.analysis_results

        # Create tabs
        tab1, tab2, tab3 = st.tabs(["Endpoints", "WebSocket Messages", "Endpoint Testing"])

        with tab1:
            st.subheader(f"Relevant Endpoints ({len(results.get('relevant_endpoints', []))})")

            if results.get("relevant_endpoints"):
                for endpoint in results["relevant_endpoints"]:
                    display_endpoint(endpoint)

                    # Add a test button for each endpoint
                    if st.button(f"Test this endpoint", key=f"test_{endpoint.get('url', '')}"):
                        with st.spinner("Testing endpoint..."):
                            # Initialize AI tester
                            ai_tester = AITester(model=selected_model)

                            # Run test
                            test_result = run_async(ai_tester.test_endpoint(endpoint))

                            # Store test result in session state
                            if "test_results" not in st.session_state:
                                st.session_state.test_results = {}

                            st.session_state.test_results[endpoint.get("url", "")] = test_result

                            # Show success message
                            st.success("Endpoint tested successfully! See results in the 'Endpoint Testing' tab.")
            else:
                st.info("No relevant endpoints found. Try a different query or upload a different HAR file.")

        with tab2:
            st.subheader(f"Relevant WebSocket Messages ({len(results.get('relevant_ws_messages', []))})")

            if results.get("relevant_ws_messages"):
                for message in results["relevant_ws_messages"]:
                    display_websocket_message(message)
            else:
                st.info("No relevant WebSocket messages found. Try a different query or upload a different HAR file.")

        with tab3:
            st.subheader("Endpoint Testing Results")

            if "test_results" in st.session_state and st.session_state.test_results:
                # Display test results
                for url, test_result in st.session_state.test_results.items():
                    st.markdown(f"### {test_result.get('endpoint', {}).get('method', '')} {url}")

                    # Display analysis
                    analysis = test_result.get("analysis", {})
                    if analysis:
                        st.markdown(f"**Success Rate:** {analysis.get('success_rate', 'N/A')}")
                        st.markdown(f"**Summary:** {analysis.get('summary', 'No summary available')}")

                        # Display patterns
                        if "patterns" in analysis and analysis["patterns"]:
                            st.markdown("**Patterns:**")
                            for pattern in analysis["patterns"]:
                                st.markdown(f"- {pattern}")

                        # Display issues
                        if "issues" in analysis and analysis["issues"]:
                            st.markdown("**Issues:**")
                            for issue in analysis["issues"]:
                                st.markdown(f"- {issue}")

                        # Display recommendations
                        if "recommendations" in analysis and analysis["recommendations"]:
                            st.markdown("**Recommendations:**")
                            for recommendation in analysis["recommendations"]:
                                st.markdown(f"- {recommendation}")

                    # Display test cases and results
                    if "test_results" in test_result and test_result["test_results"]:
                        with st.expander("View Test Results"):
                            for i, result in enumerate(test_result["test_results"]):
                                st.markdown(f"**Test Case {i+1}:** {result.get('test_case', {}).get('name', 'Unnamed test')}")
                                st.markdown(f"**Status:** {'✅ Success' if result.get('success', False) else '❌ Failed'}")
                                st.markdown(f"**Status Code:** {result.get('status_code', 'N/A')}")
                                st.markdown(f"**Response Time:** {result.get('response_time', 0):.3f} seconds")

                                # Display response body
                                if "response_body" in result:
                                    st.markdown("**Response Body:**")
                                    if isinstance(result["response_body"], dict):
                                        st.json(result["response_body"])
                                    else:
                                        st.code(truncate_string(str(result["response_body"]), 1000), language="json")

                                st.markdown("---")

                    st.markdown("---")
            else:
                st.info("No endpoint tests have been run yet. Select an endpoint from the 'Endpoints' tab and click 'Test this endpoint' to run tests.")

    # Footer
    st.markdown("---")
    st.markdown("Endpoint Extractor - AI-powered tool for discovering and analyzing API endpoints")

if __name__ == "__main__":
    main()
