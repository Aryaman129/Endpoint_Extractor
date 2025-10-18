"""
Mitmproxy script for capturing HTTP/HTTPS traffic and WebSocket messages.
"""
import logging
from mitmproxy import http, ctx

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import the addon from traffic_capture module
from modules.traffic_capture import MitmproxyCapture

# Create an instance of the addon
addon = MitmproxyCapture()

def load(loader):
    """Register the addon with mitmproxy."""
    logger.info("Loading Endpoint Extractor addon")
    loader.add_option(
        name="endpoint_extractor",
        typespec=bool,
        default=True,
        help="Enable Endpoint Extractor addon",
    )

def configure(updated):
    """Handle configuration updates."""
    if "endpoint_extractor" in updated:
        if ctx.options.endpoint_extractor:
            logger.info("Endpoint Extractor addon enabled")
        else:
            logger.info("Endpoint Extractor addon disabled")

def request(flow: http.HTTPFlow) -> None:
    """Handle HTTP requests."""
    if ctx.options.endpoint_extractor:
        addon.request(flow)

def response(flow: http.HTTPFlow) -> None:
    """Handle HTTP responses."""
    if ctx.options.endpoint_extractor:
        addon.response(flow)

def websocket_message(flow: http.HTTPFlow) -> None:
    """Handle WebSocket messages."""
    if ctx.options.endpoint_extractor:
        addon.websocket_message(flow)
