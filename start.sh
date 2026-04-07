#!/bin/bash
cd "$(dirname "$0")"
pkill -f "python3 main.py" 2>/dev/null
PYTHONUNBUFFERED=1 python3 main.py 2>&1 | tee /tmp/youtube_outreach.log
