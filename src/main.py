#!/usr/bin/env python3
"""
AnimeTop Top-Level Application Entry Point.
"""

import os
import sys

# Add src to python path so animetop can be imported directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from animetop.cli import main

if __name__ == "__main__":
    main()
