"""
Process Loading and Converting to different other schemas
"""
import json
from pathlib import Path

def load_process(json_path: Path):
    with open(json_path) as fp:
        return json.load(fp)
    