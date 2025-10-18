"""
Main entry point for the Endpoint Extractor.
"""
import os
import sys
import argparse
import logging
import subprocess
from pathlib import Path

from .config import PROXY_PORT, DASHBOARD_PORT, LOG_LEVEL, LOG_FILE

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def start_proxy():
    """Start the mitmproxy server."""
    try:
        # Import here to avoid circular imports
        from .modules.traffic_capture import addon
        
        # Build the command
        cmd = [
            "mitmdump",
            "-p", str(PROXY_PORT),
            "-s", str(Path(__file__).parent / "proxy_script.py")
        ]
        
        logger.info(f"Starting proxy server on port {PROXY_PORT}")
        logger.info(f"Command: {' '.join(cmd)}")
        
        # Start the proxy
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True
        )
        
        return process
    except Exception as e:
        logger.error(f"Error starting proxy server: {e}")
        return None

def start_dashboard():
    """Start the Streamlit dashboard."""
    try:
        # Build the command
        cmd = [
            "streamlit",
            "run",
            str(Path(__file__).parent / "dashboard.py"),
            "--server.port", str(DASHBOARD_PORT)
        ]
        
        logger.info(f"Starting dashboard on port {DASHBOARD_PORT}")
        logger.info(f"Command: {' '.join(cmd)}")
        
        # Start the dashboard
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True
        )
        
        return process
    except Exception as e:
        logger.error(f"Error starting dashboard: {e}")
        return None

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Endpoint Extractor - AI-powered tool for discovering and analyzing API endpoints")
    parser.add_argument("--proxy-only", action="store_true", help="Start only the proxy server")
    parser.add_argument("--dashboard-only", action="store_true", help="Start only the dashboard")
    parser.add_argument("--proxy-port", type=int, default=PROXY_PORT, help=f"Proxy server port (default: {PROXY_PORT})")
    parser.add_argument("--dashboard-port", type=int, default=DASHBOARD_PORT, help=f"Dashboard port (default: {DASHBOARD_PORT})")
    
    args = parser.parse_args()
    
    # Update configuration
    global PROXY_PORT, DASHBOARD_PORT
    PROXY_PORT = args.proxy_port
    DASHBOARD_PORT = args.dashboard_port
    
    # Start the appropriate components
    proxy_process = None
    dashboard_process = None
    
    try:
        if args.proxy_only:
            proxy_process = start_proxy()
            if proxy_process:
                logger.info(f"Proxy server started on port {PROXY_PORT}")
                logger.info("Press Ctrl+C to stop")
                proxy_process.wait()
        elif args.dashboard_only:
            dashboard_process = start_dashboard()
            if dashboard_process:
                logger.info(f"Dashboard started on port {DASHBOARD_PORT}")
                logger.info("Press Ctrl+C to stop")
                dashboard_process.wait()
        else:
            # Start both components
            proxy_process = start_proxy()
            dashboard_process = start_dashboard()
            
            if proxy_process and dashboard_process:
                logger.info(f"Proxy server started on port {PROXY_PORT}")
                logger.info(f"Dashboard started on port {DASHBOARD_PORT}")
                logger.info("Press Ctrl+C to stop")
                
                # Wait for both processes
                proxy_process.wait()
    except KeyboardInterrupt:
        logger.info("Stopping Endpoint Extractor...")
    finally:
        # Clean up
        if proxy_process:
            proxy_process.terminate()
        if dashboard_process:
            dashboard_process.terminate()
        
        logger.info("Endpoint Extractor stopped")

if __name__ == "__main__":
    main()
