# Cowrie Honeypot Security Analysis System

An intelligent system for analyzing Cowrie SSH honeypot logs using LangChain, Google Gemini AI, and Pinecone vector database. The system automatically generates context-aware security scripts based on detected threats.

> Note: A newer CrewAI-based implementation exists but could not be uploaded to this repository. The codebase here reflects the stable LangChain + Gemini + Pinecone pipeline.

## Features

- **AI-Powered Log Analysis**: Uses Google Gemini 2.0 Flash to analyze honeypot logs and identify attack patterns
- **Retrieval-Augmented Generation (RAG)**: Queries previous security scripts and summaries to avoid duplicate measures
- **Vector Database Integration**: Stores security scripts in Pinecone for semantic search and retrieval
- **Automated Security Script Generation**: Creates executable bash scripts tailored to detected threats
- **MQTT Integration**: Publish and subscribe to honeypot logs in real-time via HiveMQ Cloud
- **Daily Processing**: Automated workflow for analyzing logs and generating reports

## Architecture

```
┌─────────────────┐
│  Cowrie Logs    │
│  (cowrie.json)  │
└────────┬────────┘
         │
    ┌────▼────────────────────┐
    │   main.py              │
    │ ┌──────────────────────┐│
    │ │ CowrieLogProcessor   ││
    │ │ - Read logs          ││
    │ │ - Analyze with LLM   ││
    │ │ - Generate scripts   ││
    │ │ - RAG retrieval      ││
    │ └──────────────────────┘│
    └────┬────────────────────┘
         │
    ┌────┴─────────────────────────┬──────────────────────┐
    │                              │                      │
┌───▼──────────┐      ┌────────────▼────┐     ┌──────────▼──────┐
│  summaries/  │      │   scripts/      │     │ Pinecone Vector │
│  summary_*.  │      │ security_script │     │  Database       │
│     txt      │      │     _*.sh       │     │                 │
└──────────────┘      └─────────────────┘     └─────────────────┘

┌──────────────────────────────────────────────┐
│  MQTT Integration for decentralized learning │
├──────────────────────────────────────────────┤
│  publish.py   ← Sends logs to HiveMQ        │
│  subscribe.py ← Receives logs from HiveMQ   │
└──────────────────────────────────────────────┘
```

## Project Structure

```
.
├── main.py                 # Core processor (main entry point)
├── publish.py             # MQTT publisher for logs
├── subscribe.py           # MQTT subscriber for logs
├── cowrie.json            # Sample honeypot logs
├── README.md              # This file
├── scripts/               # Generated security scripts
│   └── security_script_YYYY-MM-DD.sh
├── summaries/             # Generated analysis summaries
│   └── summary_YYYY-MM-DD.txt
└── .env                   # Environment variables (create this)
```

## Installation

### Prerequisites

- Python 3.8+
- pip

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd <repository-name>
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create `.env` file**
   ```bash
   # Required
   PINECONE_API_KEY=your_pinecone_api_key
   GOOGLE_API_KEY=your_google_gemini_api_key
   
   # Optional (with defaults)
   COWRIE_LOG_DIR=./logs
   SUMMARIES_DIR=./summaries
   SCRIPTS_DIR=./scripts
   PINECONE_ENVIRONMENT=gcp-starter
   PINECONE_INDEX_NAME=cowrie-security-scripts

   # MQTT (recommended to move creds out of source)
   MQTT_BROKER=0.s1.eu.hivemq.cloud
   MQTT_USERNAME=your_hivemq_username
   MQTT_PASSWORD=your_hivemq_password
   ```

4. **Set up directories**
   ```bash
   mkdir -p scripts summaries
   ```

## How to Run

### Quick Start (Recommended)

1. **Ensure all setup steps are complete** (see Installation section above)

2. **Verify your `.env` file has the required API keys:**
   ```bash
   GOOGLE_API_KEY=<your-key>
   PINECONE_API_KEY=<your-key>
   MQTT_BROKER=<hivemqtt-address>
   ```

3. **Run the main processor:**
   ```bash
   python main.py
   ```
   This will process today's honeypot logs.

4. **Check the output:**
   - Summary: `summaries/summary_YYYY-MM-DD.txt`
   - Script: `scripts/security_script_YYYY-MM-DD.sh`
   - Logs: `cowrie_processor.log`

### Full Workflow Examples

#### Scenario 1: Process Historical Logs
```bash
# Process logs from May 12, 2025
python main.py 2025-05-12

# Check the generated files
cat summaries/summary_2025-05-12.txt
cat scripts/security_script_2025-05-12.sh
```

#### Scenario 2: Use MQTT for Real-Time Log Collection

**Terminal 1** - Start receiving logs:
```bash
python subscribe.py
# Runs for 1 hour, collects logs to cowrie.json
```

**Terminal 2** - In another terminal, send logs:
```bash
python publish.py
# Publishes cowrie.json to MQTT broker
```

**Terminal 3** - After collection, analyze:
```bash
python main.py
```
make sure main.py is in same dir as logs, even if you dont use MQTT, you can use your local cowrie honeypot logs

#### Scenario 3: Continuous Daily Analysis

**Using cron (Linux/macOS):**
```bash
# Edit crontab
crontab -e

# Add this line to run daily at 2 AM
0 2 * * * cd /path/to/project && python main.py
```

**Using Task Scheduler (Windows):**
```powershell
# Create a scheduled task
$trigger = New-ScheduledTaskTrigger -Daily -At 2am
$action = New-ScheduledTaskAction -Execute "python" -Argument "C:\path\to\main.py"
Register-ScheduledTask -TaskName "Cowrie-Analysis" -Trigger $trigger -Action $action
```

### Verifying Everything Works

1. **Check Python installation:**
   ```bash
   python --version
   pip --version
   ```

2. **Test dependencies:**
   ```bash
   python -c "import langchain; import pinecone; import paho.mqtt; print('All imports OK')"
   ```

3. **Test API connections:**
   ```bash
   # Test Google API
   python -c "from langchain_google_genai import GoogleGenerativeAI; print('Google API OK')"
   
   # Test Pinecone
   python -c "from pinecone import Pinecone; print('Pinecone OK')"
   ```

4. **Run with sample data:**
   ```bash
   # Provided sample: cowrie.json (2025-05-12)
   python main.py 2025-05-12
   ```

### Troubleshooting During Run

**Issue: "No logs found"**
```bash
# Check if log file exists
ls -la cowrie.json                    # Unix/macOS
dir cowrie.json                       # Windows

# Or set log directory
export COWRIE_LOG_DIR=/path/to/logs  # Unix/macOS
set COWRIE_LOG_DIR=C:\path\to\logs   # Windows
```

**Issue: API Key errors**
```bash
# Verify .env file exists and has correct format
cat .env  # Unix/macOS
type .env # Windows
```

**Issue: Pinecone "index not found"**
```bash
# The system auto-creates the index on first run
# If stuck, manually check Pinecone dashboard or verify API key
```

**Issue: MQTT connection timeout**
```bash
# Verify internet connection and HiveMQ credentials
# Update broker address and credentials in publish.py/subscribe.py
```

## Usage

### Main Log Processor

Process honeypot logs for a specific date:

```bash
# Process today's logs
python main.py

# Process logs from a specific date
python main.py 2025-05-12
```

**What it does:**
1. Reads logs from the target date
2. Retrieves previous 7 days of summaries and scripts from Pinecone
3. Analyzes logs using Google Gemini AI
4. Generates adaptive bash security script
5. Saves summary to `summaries/summary_YYYY-MM-DD.txt`
6. Saves script to `scripts/security_script_YYYY-MM-DD.sh`
7. Stores script in Pinecone for future reference

### MQTT Publisher

Publish logs to HiveMQ Cloud:

```bash
python publish.py
```

**Example Configuration in publish.py:** (You must change it with your HiveMQ credentials)
- Broker: `0.s1.eu.hivemq.cloud`
- Port: 8883 (TLS/SSL)
- Topic: `logs/daily/user123`
- Username: `ishan`

### MQTT Subscriber

Subscribe to honeypot logs from HiveMQ Cloud (runs for 1 hour):

```bash
python subscribe.py
```

**Example Configuration in subscribe.py:** (You must change it with your HiveMQ credentials)
- Same broker and topic as publisher
- Username: `sahishnu`
- Appends received messages to `cowrie.json`

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GOOGLE_API_KEY` | ✓ | - | Google Gemini API key |
| `PINECONE_API_KEY` | ✓ | - | Pinecone API key |
| `COWRIE_LOG_DIR` | ✗ | `""` | Directory containing Cowrie logs |
| `SUMMARIES_DIR` | ✗ | `./summaries` | Output directory for summaries |
| `SCRIPTS_DIR` | ✗ | `./scripts` | Output directory for scripts |
| `PINECONE_ENVIRONMENT` | ✗ | `gcp-starter` | Pinecone environment |
| `PINECONE_INDEX_NAME` | ✗ | `cowrie-security-scripts` | Pinecone index name |
| `MQTT_BROKER` | ✓ | `0.s1.eu.hivemq.cloud` | HiveMQ broker host |

## Dependencies

Key packages:
- `langchain` - LLM orchestration
- `langchain-google-genai` - Google Gemini integration
- `langchain-pinecone` - Vector store integration
- `pinecone-client` - Pinecone SDK
- `sentence-transformers` - Embeddings (HuggingFace)
- `paho-mqtt` - MQTT client
- `python-dotenv` - Environment variable management

See `requirements.txt` for full list.

## How It Works

### Daily Workflow

1. **Log Reading**: Reads JSON-formatted Cowrie logs for the target date
2. **Context Retrieval**: Queries Pinecone for:
   - Previous summaries (last 7 days)
   - Similar scripts from past attacks
3. **Analysis Phase**: 
   - Converts logs to readable format
   - Sends to Google Gemini with analysis prompt
   - LLM identifies attack vectors, malicious IPs, commands, vulnerabilities
4. **Script Generation**:
   - Uses LLM to create bash script
   - Script addresses specific threats
   - Avoids duplicating previous security measures (thanks to RAG)
5. **Storage**:
   - Saves human-readable summary to file
   - Saves executable script to file (chmod 755)
   - Embeds and stores script in Pinecone for future reference

### RAG (Retrieval-Augmented Generation)

The system uses RAG to:
- Retrieve relevant previous scripts
- Retrieve summaries from past attacks
- Pass this context to the LLM when generating new scripts
- Ensure new scripts don't duplicate old security measures
- Build upon previous knowledge

## Output Examples

### Summary Output
```
**Overall Summary:**
The logs show a single SSH connection attempt from 127.0.0.1...
The attacker successfully logged in as root with password "0"...

**Vulnerabilities Identified:**
1. Weak Credentials - root/0
2. Insufficient Privilege Escalation Controls
...
```

### Generated Script
```bash
#!/bin/bash
# Security hardening script

# 1. Install password complexity requirements
apt-get install -y libpam-pwquality

# 2. Configure password policy
sed -i 's/pam_unix.so/pam_unix.so obscure try_first/' /etc/pam.d/common-password

# 3. Install fail2ban for rate limiting
apt-get install -y fail2ban
systemctl restart fail2ban

...
```

## Logging

The system logs to:
- **File**: `cowrie_processor.log`
- **Console**: Standard output

Log levels:
- `INFO` - Normal operations
- `WARNING` - Missing files, minor issues
- `ERROR` - Failed operations (e.g., API calls)
- `CRITICAL` - Fatal errors

## Security Notes

⚠️ **Important:**
- Keep `GOOGLE_API_KEY` and `PINECONE_API_KEY` in `.env` file (never commit)
- MQTT credentials in `publish.py` and `subscribe.py` should be stored in `.env` or environment variables
- Generated scripts should be reviewed before execution on production systems

## Troubleshooting

### No logs found
- Verify `COWRIE_LOG_DIR` points to correct directory
- Check if log file exists for the target date
- Current date uses `cowrie.json`, past dates use `cowrie.json.YYYY-MM-DD`

### Pinecone connection errors
- Verify `PINECONE_API_KEY` is correct
- Check internet connectivity
- Ensure index name matches configuration

### API rate limits
- Google Gemini has rate limits; add delays between requests if needed
- Pinecone has query limits; consider batch processing

## Contributing

1. Test changes with sample logs
2. Verify generated scripts before committing
3. Update `.env.example` if new environment variables are added
4. Add new features to `main.py` for consistency

## Author

Sahishnu - VIT Student, SY Sem 2, EDAI Course