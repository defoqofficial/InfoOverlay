# Pytest configuration file
# This file allows configuring custom hooks or fixtures for Blender addon testing.
import pytest
import os
import sys

# Ensure the workspace directory is in the import path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
