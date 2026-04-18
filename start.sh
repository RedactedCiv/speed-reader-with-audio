#!/bin/bash
# SwiftRead Local - quick start
set -e
cd "$(dirname "$0")"

echo "Checking dependencies..."
pip3 install -q -r requirements.txt

echo "Opening http://localhost:5050 ..."
python3 -c "import webbrowser, threading, time; threading.Timer(1.2, lambda: webbrowser.open('http://localhost:5050')).start()"
python3 SpeedReader.py
