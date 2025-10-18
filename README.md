# 🔍 AI-Powered Endpoint Extractor

An intelligent tool for discovering and analyzing API endpoints and WebSocket messages in web applications using AI-powered analysis.

**Status**: ⚠️ Development Project | **License**: MIT

---

## ✨ Features

- **🤖 AI-Powered Analysis**: Uses local Ollama models to intelligently understand endpoint functionality
- **📊 Multiple Traffic Sources**: Supports HAR file analysis and live proxy traffic capture
- **🔌 WebSocket Support**: Analyzes real-time WebSocket messages for relevant data patterns
- **🎨 User-Friendly Dashboard**: Streamlit-based web UI with intuitive tabs and controls
- **💬 Natural Language Queries**: Use everyday language to describe what you're looking for
- **🧪 Automated Testing**: AI-generated test cases and endpoint validation
- **⚡ Real-Time Capture**: Live traffic interception via mitmproxy integration

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.8+**
- **Ollama** with at least one model installed
  - Recommended: `llama3` (default), `phi3`, `qwen2`
  - Download: https://ollama.ai

### Installation

1. Clone the repository:
```bash
git clone https://github.com/Aryaman129/endpoint_extractor.git
cd endpoint_extractor
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Verify Ollama is running:
```bash
ollama serve
# In another terminal:
ollama pull llama3
```

---

## 📖 Usage Guide

### Option 1: Web Dashboard (Recommended)

**Start the dashboard:**
```bash
python -m endpoint_extractor.main --dashboard-only
```

**Then:**
1. Open http://localhost:8501 in your browser
2. Upload a HAR file (see "Getting a HAR File" below)
3. Enter a natural language query (e.g., "Find login endpoints")
4. Select your AI model
5. Click "Analyze"
6. Review results in the three tabs:
   - **Endpoints**: Discovered API endpoints with confidence scores
   - **WebSocket Messages**: Real-time messaging patterns
   - **Endpoint Testing**: Run and view test results

### Option 2: Command-Line Analysis

**Analyze a HAR file:**
```bash
python -m endpoint_extractor.analyze_har file.har "Find user management endpoints" --model llama3 --output results.json
```

**Arguments:**
- `file.har`: Path to your HAR file
- Query string: What you're looking for
- `--model`: Optional AI model override
- `--output`: Optional JSON output file

### Option 3: Live Traffic Capture with Proxy

**Start proxy server:**
```bash
python -m endpoint_extractor.main --proxy-only
```

**Configure your browser:**
1. Set HTTP/HTTPS proxy to: `127.0.0.1:8080`
2. Browse your target website
3. Traffic is captured to `data/traffic_log.json`

**Then analyze with dashboard:**
```bash
python -m endpoint_extractor.main --dashboard-only
```

### Option 4: Combined Mode (Proxy + Dashboard)

**Start everything:**
```bash
python -m endpoint_extractor.main
```

- Proxy runs on: http://127.0.0.1:8080
- Dashboard runs on: http://localhost:8501

---

## 📁 Project Structure

```
endpoint_extractor/
├── main.py                    # Entry point & process orchestration
├── __main__.py               # CLI package runner
├── analyze_har.py            # Command-line HAR analyzer
├── config.py                 # Configuration & AI prompts
├── dashboard.py              # Streamlit web UI
├── proxy_script.py           # Mitmproxy addon script
├── requirements.txt          # Python dependencies
├── README.md                 # This file
│
├── modules/
│   ├── traffic_capture.py    # Traffic interception & HAR processing
│   ├── har_analyzer.py       # HAR file analysis orchestrator
│   ├── ai_analyzer.py        # AI-powered endpoint analysis
│   ├── ws_analyzer.py        # WebSocket message analysis
│   ├── endpoint_tester.py    # HTTP endpoint testing
│   ├── ai_tester.py          # AI-generated test cases
│   └── __init__.py
│
├── utils/
│   ├── helpers.py            # Utility functions
│   └── __init__.py
│
├── data/
│   └── traffic_log.json      # Captured traffic (JSONL format)
│
└── templates/                # (Reserved for future use)
```

---

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the project root:

```bash
# AI Configuration
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3

# Server Configuration
PROXY_PORT=8080
PROXY_HOST=127.0.0.1
DASHBOARD_PORT=8501
WS_ENABLED=true

# Analysis Configuration
MAX_RESPONSE_SIZE=1000000  # 1MB
TIMEOUT=30                  # seconds
LOG_LEVEL=INFO
LOG_FILE=data/endpoint_extractor.log
```

### Configuration File

Edit `config.py` to customize:
- Keyword classifications (authentication, data retrieval, etc.)
- AI analysis prompts
- Logging format
- Response size limits

---

## 💡 How It Works

```
┌─────────────────────────────────────────────────────────────┐
│                    TRAFFIC SOURCES                           │
├─────────────────────────────────────────────────────────────┤
│  HAR File Upload          │          Live Proxy Capture      │
└─────────┬───────────────────────────────┬───────────────────┘
          │                               │
          └───────────────┬───────────────┘
                          ↓
          ┌───────────────────────────────┐
          │   Traffic Capture Module      │
          │   - Extract endpoints         │
          │   - Parse WebSocket messages  │
          │   - Categorize data           │
          └───────────────┬───────────────┘
                          ↓
          ┌───────────────────────────────┐
          │   AI Analyzer (Ollama)        │
          │   - Understand endpoint use   │
          │   - Match user query          │
          │   - Generate explanations     │
          │   - Assign confidence scores  │
          └───────────────┬───────────────┘
                          ↓
          ┌───────────────────────────────┐
          │    Result Presentation        │
          │    - Dashboard UI             │
          │    - JSON export              │
          │    - Test generation          │
          └───────────────────────────────┘
```

### Workflow Steps

1. **Traffic Capture**: Intercepts HTTP/HTTPS requests and WebSocket messages
2. **Data Extraction**: Parses requests, responses, headers, and bodies
3. **Organization**: Groups endpoints and deduplicates data
4. **AI Analysis**: Sends to Ollama model for intelligent interpretation
5. **Presentation**: Displays relevant results with confidence scores
6. **Testing**: Optionally generate and run test cases

---

## 📊 Getting a HAR File

### Browser Developer Tools

**Chrome/Edge:**
1. Open DevTools: `F12` or `Ctrl+Shift+I`
2. Go to **Network** tab
3. Browse your target website
4. Right-click in Network tab → **Save all as HAR with content**

**Firefox:**
1. Open DevTools: `F12`
2. Go to **Network** tab
3. Browse your target website
4. Right-click → **Save All As HAR**

**Safari:**
1. Enable Developer Menu: Preferences → Advanced → Show Develop menu
2. Develop → Show Web Inspector
3. Network tab
4. Right-click → **Save All As HAR Archive**

---

## 🎯 Example Queries

Try these natural language queries:

- "Find all login and authentication endpoints"
- "Show me endpoints that handle user data"
- "Find payment or transaction related APIs"
- "What endpoints are used for file uploads?"
- "Show me data retrieval endpoints"
- "Find administrative endpoints"
- "What real-time communication is happening?"

---

## 📈 Understanding Results

### Endpoint Tab

Each endpoint shows:
- **URL**: Full endpoint path
- **Method**: HTTP method (GET, POST, etc.)
- **Confidence**: How confident the AI is (0-100%)
- **Explanation**: Why this endpoint matches your query
- **Test Button**: Run automated tests

### WebSocket Tab

WebSocket entries display:
- **Connection URL**: WebSocket endpoint
- **Direction**: Client → Server or Server → Client
- **Data**: Message content or structured data
- **Timestamp**: When the message occurred

### Testing Tab

Test results include:
- **Status Code**: HTTP response code
- **Response Time**: Milliseconds to receive response
- **Success Rate**: Percentage of successful tests
- **Patterns**: Identified behavior patterns

---

## 🛠️ Advanced Usage

### Using Different AI Models

```bash
# List available Ollama models
ollama list

# Download a model
ollama pull phi3

# Use in CLI
python -m endpoint_extractor.analyze_har file.har "query" --model phi3

# Use in dashboard
# Select model from dropdown before analysis
```

### Testing Endpoints

In the dashboard:
1. Find an endpoint you want to test
2. Click "Test this endpoint"
3. AI generates realistic test cases
4. Results appear in the Testing tab

### Exporting Results

```bash
# Export from CLI
python -m endpoint_extractor.analyze_har file.har "query" --output results.json

# Dashboard exports as JSON when you save
```

---

## 🔍 Troubleshooting

| Issue | Solution |
|-------|----------|
| **Ollama connection error** | Ensure Ollama is running: `ollama serve` |
| **Model not found** | Download it: `ollama pull llama3` |
| **Proxy won't start** | Check if port 8080 is available or use `--proxy-port XXXX` |
| **Dashboard won't load** | Verify Streamlit: `pip install -U streamlit` |
| **Large HAR files slow** | Response size limit is 1MB, adjust in config if needed |
| **No endpoints found** | Try a different query or check HAR file contains API traffic |

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `streamlit` | Web dashboard UI |
| `aiohttp` | Async HTTP client |
| `mitmproxy` | Traffic interception proxy |
| `python-dotenv` | Environment configuration |
| `httpx` | HTTP client library |
| `websockets` | WebSocket protocol support |
| `pydantic` | Data validation |
| `playwright` | Browser automation |
| `beautifulsoup4` | HTML parsing |

Full list: See `requirements.txt`

---

## 🏗️ Architecture

### Core Modules

**Traffic Capture** (`traffic_capture.py`)
- `TrafficCapture`: Base class for traffic logging
- `MitmproxyCapture`: Live proxy integration
- `HarFileCapture`: HAR file parsing

**Analysis Engine** (`ai_analyzer.py`)
- `AIAnalyzer`: Connects to Ollama and performs analysis
- Handles endpoint categorization and relevance scoring

**Testing & Validation** (`endpoint_tester.py`, `ai_tester.py`)
- `EndpointTester`: Execute HTTP requests
- `AITester`: Generate test cases with AI

**UI Layer** (`dashboard.py`)
- Streamlit web application
- Session state management
- Real-time result updates

---

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- [ ] Support for additional AI providers (Claude, GPT, etc.)
- [ ] GraphQL endpoint detection
- [ ] gRPC support
- [ ] Performance optimizations
- [ ] Additional proxy features
- [ ] Enhanced documentation

**To contribute:**
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

## 📝 License

MIT License - See LICENSE file for details

---

## 🙋 Support & Questions

- Open an issue for bugs
- Use discussions for questions
- Check existing issues before reporting

---

## 🎓 Learning Resources

- [Ollama Documentation](https://ollama.ai)
- [mitmproxy Documentation](https://docs.mitmproxy.org)
- [Streamlit Documentation](https://docs.streamlit.io)
- [HAR Format Specification](http://www.softwareishard.com/blog/har-12-spec/)

---

**Made with ❤️ for API discovery and analysis**