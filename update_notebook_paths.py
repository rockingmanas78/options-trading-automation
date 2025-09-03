import json
import os
import glob

def update_notebook_paths(notebook_path):
    """Update hardcoded paths in Jupyter notebooks to use the path utility."""
    print(f"Processing {notebook_path}...")
    
    # Read the notebook
    with open(notebook_path, 'r', encoding='utf-8') as f:
        notebook = json.load(f)
    
    # Track if we made changes
    changes_made = False
    
    # Process each cell
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            new_source = []
            imports_added = False
            
            for line in cell['source']:
                # Check for hardcoded paths
                if 'r"C:\\Users\\asus\\Desktop\\STOCK AUTOMATION\\' in line:
                    # Extract filename from the path
                    parts = line.split('\\')  
                    filename = parts[-1].rstrip('"\n')
                    
                    # Replace with get_data_path
                    if 'pd.read_csv' in line:
                        new_line = line.split('=')[0] + '= pd.read_csv(get_data_path("' + filename + '"))\n'
                    else:
                        new_line = line.split('=')[0] + '= get_data_path("' + filename + '")\n'
                    
                    new_source.append(new_line)
                    changes_made = True
                    
                    # Add import if not already added
                    if not imports_added:
                        new_source.insert(0, 'from utils.path_utils import get_data_path\n')
                        imports_added = True
                # Check for relative CSV paths without get_data_path
                elif '.csv"' in line and 'get_data_path' not in line and ('to_csv(' in line or 'read_csv(' in line):
                    # Handle relative paths
                    if 'to_csv(' in line:
                        # Extract the CSV filename
                        parts = line.split('to_csv(')
                        if '"' in parts[1]:
                            filename = parts[1].split('"')[1]
                            if '/' not in filename and '\\' not in filename:  # Only simple filenames
                                new_line = parts[0] + 'to_csv(get_data_path("' + filename + '")' + parts[1].split('"', 2)[2]
                                new_source.append(new_line)
                                changes_made = True
                                
                                # Add import if not already added
                                if not imports_added:
                                    new_source.insert(0, 'from utils.path_utils import get_data_path\n')
                                    imports_added = True
                                continue
                    
                    # For read_csv with relative paths
                    if 'read_csv(' in line and '"' in line:
                        parts = line.split('read_csv(')
                        if '"' in parts[1]:
                            filename = parts[1].split('"')[1]
                            if '/' not in filename and '\\' not in filename:  # Only simple filenames
                                new_line = parts[0] + 'read_csv(get_data_path("' + filename + '")' + parts[1].split('"', 2)[2]
                                new_source.append(new_line)
                                changes_made = True
                                
                                # Add import if not already added
                                if not imports_added:
                                    new_source.insert(0, 'from utils.path_utils import get_data_path\n')
                                    imports_added = True
                                continue
                else:
                    new_source.append(line)
            
            # Update the cell source
            if changes_made:
                cell['source'] = new_source
    
    # Save the updated notebook if changes were made
    if changes_made:
        with open(notebook_path, 'w', encoding='utf-8') as f:
            json.dump(notebook, f, indent=1)
        print(f"Updated {notebook_path}")
    else:
        print(f"No changes needed for {notebook_path}")

def main():
    # Find all Jupyter notebooks in the project directory
    notebooks = glob.glob('*.ipynb')
    
    for notebook in notebooks:
        update_notebook_paths(notebook)
    
    print("Finished updating notebook paths")

if __name__ == '__main__':
    main()