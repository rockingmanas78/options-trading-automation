import os
import sys

def get_project_root():
    """
    Dynamically determine the project root directory regardless of the current working directory.
    This ensures consistent file path resolution across different execution environments.
    
    Returns:
        str: Absolute path to the project root directory
    """
    # Get the directory of the current script
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Navigate up one level to get to the project root (since utils is a subdirectory)
    project_root = os.path.dirname(current_dir)
    
    return project_root

def get_data_path(filename):
    """
    Construct a path to a data file relative to the project root.
    
    Args:
        filename (str): Name of the file (e.g., 'banknifty_close2.csv')
        
    Returns:
        str: Absolute path to the file in the project directory
    """
    return os.path.join(get_project_root(), filename)