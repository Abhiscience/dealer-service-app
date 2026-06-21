#!/usr/bin/env python3
"""
Double-click script to run the Dealer Aftersales Intelligence Copilot on Mac
Save this as 'Run Dealer AI.command' and double-click it
"""

import subprocess
import sys
import os
import webbrowser

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    # Create venv if needed
    if not os.path.exists('.venv'):
        print("Setting up virtual environment...")
        subprocess.run([sys.executable, '-m', 'venv', '.venv'], check=True)
    
    # Install packages
    pip_path = '.venv/bin/pip' if os.name != 'nt' else '.venv\\Scripts\\pip.exe'
    print("Installing packages...")
    subprocess.run([pip_path, 'install', '--quiet', 'pandas', 'pyyaml', 'streamlit', 'openpyxl'], check=True)
    
    # Start Streamlit
    streamlit_cmd = '.venv/bin/streamlit' if os.name != 'nt' else '.venv\\Scripts\\streamlit.exe'
    print("Starting Dealer Aftersales Intelligence Copilot...")
    print("Opening browser to http://localhost:8501")
    
    # Open browser after short delay
    import threading
    def open_browser():
        import time
        time.sleep(3)
        webbrowser.open('http://localhost:8501')
    
    threading.Thread(target=open_browser, daemon=True).start()
    
    # Run streamlit
    os.system(f'{streamlit_cmd} run app.py --server.port 8501')

if __name__ == '__main__':
    main()