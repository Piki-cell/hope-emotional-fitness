"""
Vercel Serverless Function Entrypoint for Emotional Fitness Tracker.
Exposes the FastAPI application instance for Vercel's Python runtime.
"""

import os
import sys
from pathlib import Path

# Add current and parent directories to sys.path for robust module resolution
current_dir = Path(__file__).resolve().parent
project_root = current_dir.parent

if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

if str(project_root.parent) not in sys.path:
    sys.path.insert(0, str(project_root.parent))

try:
    from emotional_fitness_tracker.app.main import app
except ImportError:
    from app.main import app
