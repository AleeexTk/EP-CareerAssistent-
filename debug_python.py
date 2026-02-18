import os
print("DEBUG: Starting", flush=True)
try:
    with open("debug_output.txt", "w") as f:
        f.write("Python is working.\n")
    print("DEBUG: File written", flush=True)
except Exception as e:
    print(f"DEBUG: Error {e}", flush=True)
print("DEBUG: Done", flush=True)
