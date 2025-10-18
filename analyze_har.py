"""
Script to analyze HAR files from the command line.
"""
import os
import sys
import json
import asyncio
import argparse
from pathlib import Path

from .modules.har_analyzer import HarAnalyzer

async def analyze_har_file(har_file_path, query, model=None, output_file=None):
    """Analyze a HAR file and print the results."""
    try:
        # Check if the file exists
        if not os.path.exists(har_file_path):
            print(f"Error: File not found: {har_file_path}")
            return
        
        # Read the HAR file
        with open(har_file_path, "r", encoding="utf-8") as f:
            har_content = f.read()
        
        # Initialize the analyzer
        analyzer = HarAnalyzer(model=model)
        
        # Analyze the HAR file
        print(f"Analyzing HAR file: {har_file_path}")
        print(f"Query: {query}")
        print(f"Model: {model or 'default'}")
        print("Please wait, this may take a few minutes...")
        
        results = await analyzer.analyze_har_file(har_content, query)
        
        # Print the results
        print(f"\nAnalysis completed. Found {len(results.get('relevant_endpoints', []))} relevant endpoints.")
        
        # Save results to file if specified
        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2)
            print(f"Results saved to {output_file}")
        
        # Print relevant endpoints
        if results.get("relevant_endpoints"):
            print("\nRelevant Endpoints:")
            for i, endpoint in enumerate(results["relevant_endpoints"], 1):
                print(f"\n{i}. {endpoint.get('method', '')} {endpoint.get('url', '')}")
                print(f"   Confidence: {endpoint.get('confidence', '')}")
                print(f"   Explanation: {endpoint.get('explanation', '')}")
        else:
            print("\nNo relevant endpoints found.")
        
        # Print relevant WebSocket messages
        if results.get("relevant_ws_messages"):
            print("\nRelevant WebSocket Messages:")
            for i, message in enumerate(results["relevant_ws_messages"], 1):
                print(f"\n{i}. Direction: {message.get('direction', '')}")
                print(f"   Confidence: {message.get('confidence', '')}")
                print(f"   Explanation: {message.get('explanation', '')}")
        else:
            print("\nNo relevant WebSocket messages found.")
        
        return results
        
    except Exception as e:
        print(f"Error analyzing HAR file: {e}")
        return None

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Analyze HAR files for relevant endpoints")
    parser.add_argument("har_file", help="Path to the HAR file to analyze")
    parser.add_argument("query", help="What you're looking for (e.g., 'Find attendance endpoints')")
    parser.add_argument("--model", help="AI model to use (e.g., llama3, phi3)")
    parser.add_argument("--output", help="Output file to save results (JSON format)")
    
    args = parser.parse_args()
    
    # Run the analysis
    asyncio.run(analyze_har_file(args.har_file, args.query, args.model, args.output))

if __name__ == "__main__":
    main()
