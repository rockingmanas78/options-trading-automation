import os
from utils.path_utils import get_project_root, get_data_path

def test_path_utils():
    """Test the path utility functions."""
    # Test get_project_root
    project_root = get_project_root()
    print(f"Project root: {project_root}")
    assert os.path.isdir(project_root), "Project root is not a valid directory"
    
    # Test get_data_path
    csv_path = get_data_path("banknifty_daily_close.csv")
    print(f"CSV path: {csv_path}")
    assert os.path.dirname(csv_path) == project_root, "CSV path is not in project root"
    
    # Test with a non-existent file (should still return a valid path)
    test_path = get_data_path("test_file.csv")
    print(f"Test path: {test_path}")
    assert os.path.dirname(test_path) == project_root, "Test path is not in project root"
    
    print("All tests passed!")

if __name__ == "__main__":
    test_path_utils()