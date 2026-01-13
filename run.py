import uvicorn
import subprocess
import sys
import os

# Install requirements if not already installed
try:
    import fastapi
except ImportError:
    print('Installing requirements...')
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True) 