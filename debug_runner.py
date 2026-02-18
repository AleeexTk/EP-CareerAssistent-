import subprocess
import sys
import os

python_exe = os.path.join("venv", "Scripts", "python.exe")
if not os.path.exists(python_exe):
    python_exe = sys.executable

print(f"Using python: {python_exe}")

try:
    result = subprocess.run(
        [python_exe, "src/main.py"], 
        capture_output=True, 
        text=True, 
        cwd=os.getcwd()
    )
    print("STDOUT:", result.stdout)
    print("STDERR:", result.stderr)
    with open('error_log.txt', 'w', encoding='utf-8') as f:
        f.write(result.stderr)
        f.write("\nSTDOUT:\n")
        f.write(result.stdout)
except Exception as e:
    print(f"Error running subprocess: {e}")
