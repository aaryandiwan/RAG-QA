"""Resolve the existing backend package for test collection."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "backend"))
