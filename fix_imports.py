import os
import re

ROOT = 'src'

def fix_file(path, package):
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    
    # 1. Replace 'from ..' with 'from ' (assuming .. goes to src root)
    content = content.replace('from ..', 'from ')
    
    # 2. Replace 'from .' with 'from package.'
    if package:
        # from .module import -> from package.module import
        content = re.sub(r'from \.(\w+)', f'from {package}.\\1', content)
        # from . import -> from package import
        content = re.sub(r'from \.\s+import', f'from {package} import', content)
        
    if content != original:
        print(f"Fixed {path}")
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)

def main():
    print("Fixing imports...")
    for root, dirs, files in os.walk(ROOT):
        rel_path = os.path.relpath(root, ROOT)
        if rel_path == '.':
            package = ''
        else:
            package = rel_path.replace(os.path.sep, '.')
            
        for f in files:
            if f.endswith('.py'):
                fix_file(os.path.join(root, f), package)
    print("Done.")

if __name__ == "__main__":
    main()
