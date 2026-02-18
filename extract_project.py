import os
import re
import sys

def extract_files(source_file):
    print(f"Processing {source_file}...", flush=True)
    try:
        # Try diff encodings
        try:
            with open(source_file, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            print("UTF-8 failed, trying cp1251...", flush=True)
            with open(source_file, 'r', encoding='cp1251') as f:
                content = f.read()
                
    except FileNotFoundError:
        print(f"Error: File {source_file} not found.", flush=True)
        return
    except Exception as e:
        print(f"Error reading file {source_file}: {e}", flush=True)
        return

    lines = content.split('\n')
    print(f"Read {len(lines)} lines.", flush=True)
    
    current_file = None
    collecting = False
    buffer = []
    
    # Debug: matches
    matches = 0
    
    # Regex for file paths
    # Matches: src/foo.py, params.yaml, Dockerfile, etc.
    # We want to be careful not to match random text.
    # The dump seems to have lines that are just file paths.
    file_path_pattern = re.compile(r'^[\w\-\./\\]+\.(py|json|yaml|yml|md|txt|sh)$|^src/|^Dockerfile|^requirements.txt', re.IGNORECASE)
    
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
            
        if collecting:
            if stripped.startswith('```') and not any(stripped.startswith(x) for x in ['```python', '```yaml', '```json', '```sql', '```bash', '```sh', '```dockerfile']):
                if current_file:
                     save_file(current_file, buffer)
                     matches += 1
                
                collecting = False
                current_file = None
                buffer = []
            else:
                buffer.append(line)
        
        else:
            # Check for file path
            # Heuristic: Looks like a path AND next few lines have ```
            if file_path_pattern.search(stripped) and not stripped.startswith('```'):
                # Check ahead for code block
                is_file_header = False
                for lookahead in lines[i+1:i+6]: # Look ahead 5 lines
                    if lookahead.strip().startswith('```'):
                        is_file_header = True
                        break
                
                if is_file_header:
                    current_file = stripped
                    # Clean up file path if it has extra chars (like "File: ...")
                    # But based on view_file it seems clean.
                    print(f"Found file target: {current_file}", flush=True)
            
            # Start of code block
            if stripped.startswith('```') and current_file:
                collecting = True
    
    print(f"Extraction finished for {source_file}. Extracted {matches} files.", flush=True)

def save_file(path, content_lines):
    full_path = os.path.abspath(path)
    directory = os.path.dirname(full_path)
    
    if not os.path.exists(directory):
        os.makedirs(directory)
        
    print(f" - Writing extracted file: {path}", flush=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(content_lines))

if __name__ == "__main__":
    source_files = [
        "Consultant Assistant P1.txt",
        "Consultant Assist P2.txt"
    ]
    
    for src in source_files:
        extract_files(src)
