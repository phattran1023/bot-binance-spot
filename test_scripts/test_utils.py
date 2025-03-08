import sys
import os

def setup_test_environment():
    """
    Add the parent directory to sys.path to allow imports from the main project
    """
    # Add project root to path
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if project_root not in sys.path:
        sys.path.append(project_root)
        print(f"Added {project_root} to Python path")
    
    return project_root
