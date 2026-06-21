#!/bin/bash
# Dealer Aftersales Intelligence Copilot - One-click setup script for Mac

echo "🚗 Setting up Dealer Aftersales Intelligence Copilot..."

# Install Python dependencies if needed
if ! command -v pip &> /dev/null; then
    echo "Please install Python 3 from python.org first"
    exit 1
fi

# Create and activate virtual environment
echo "📦 Setting up virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

# Install required packages
echo "⬇️ Installing packages..."
pip install --quiet pandas pyyaml streamlit openpyxl

# Run the app
echo "🚀 Starting the app..."
echo "🌐 Opening browser to http://localhost:8501"
streamlit run app.py --server.port 8501

echo "👋 Press Ctrl+C to stop the app"