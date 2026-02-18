
import os
import sys
import compileall

def verify_structure():
    required_files = [
        "src/models/user.py",
        "src/models/company.py",
        "src/models/vacancy.py",
        "src/models/validation.py",
        "src/filters/base_filter.py",
        "src/filters/trinity_filter.py",
        "src/filters/context_filter.py",
        "src/filters/trust_filter.py",
        "src/filters/quality_filter.py",
        "src/storage/database.py",
        "src/storage/user_repository.py",
        "src/storage/vacancy_repository.py",
        "src/storage/company_repository.py",
        "src/core/engine.py",
        "src/core/decision_logger.py",
        "src/ingestion/mock_ingestor.py",
        "src/bots/telegram_bot.py",
        "src/main.py",
        "config.yaml",
        "requirements.txt",
        "README.md",
        "Dockerfile",
        "docker-compose.yml"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print("❌ Missing files:")
        for f in missing_files:
            print(f"  - {f}")
        return False
    else:
        print("✅ All required files found.")
        return True

def verify_syntax():
    print("\nVerifying Python syntax...")
    try:
        # Compile all python files in src directory
        compileall.compile_dir('src', force=True, quiet=1)
        print("✅ Python syntax check passed.")
        return True
    except Exception as e:
        print(f"❌ Syntax check failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting Verification...")
    structure_ok = verify_structure()
    syntax_ok = verify_syntax()
    
    if structure_ok and syntax_ok:
        print("\n✨ Extraction Verified Successfully!")
        sys.exit(0)
    else:
        print("\n⚠️ Verification Failed.")
        sys.exit(1)
