#!/usr/bin/env python3
"""
Setup verification script
Checks if all requirements are met before running the application
"""

import sys
import os
from pathlib import Path


def check_python_version():
    """Check Python version"""
    print("Checking Python version...", end=" ")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 10:
        print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"✗ Python {version.major}.{version.minor}.{version.micro}")
        print("  Python 3.10+ is required")
        return False


def check_env_file():
    """Check if .env file exists"""
    print("Checking .env file...", end=" ")
    if Path(".env").exists():
        print("✓ Found")
        return True
    else:
        print("✗ Not found")
        print("  Please copy .env.example to .env and fill in your credentials")
        return False


def check_env_variables():
    """Check if required environment variables are set"""
    print("\nChecking environment variables:")
    
    from dotenv import load_dotenv
    load_dotenv()
    
    required = {
        "OPENAI_API_KEY": "OpenAI API key",
        "CALENDLY_API_KEY": "Calendly API key",
        "CALENDLY_USER_URL": "Calendly user URL",
        "CALENDLY_EVENT_TYPE_UUID": "Calendly event type UUID"
    }
    
    all_set = True
    for var, description in required.items():
        value = os.getenv(var)
        if value and not value.startswith("your_"):
            print(f"  ✓ {var}")
        else:
            print(f"  ✗ {var} - {description} not set")
            all_set = False
    
    return all_set


def check_dependencies():
    """Check if required packages are installed"""
    print("\nChecking dependencies:")
    
    packages = [
        "fastapi",
        "uvicorn",
        "pydantic",
        "python-dotenv",
        "openai",
        "faiss",
        "numpy",
        "requests",
        "python-dateutil"
    ]
    
    all_installed = True
    for package in packages:
        try:
            if package == "faiss":
                __import__("faiss")
            elif package == "python-dotenv":
                __import__("dotenv")
            elif package == "python-dateutil":
                __import__("dateutil")
            else:
                __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} - not installed")
            all_installed = False
    
    if not all_installed:
        print("\n  Install missing packages with: pip install -r requirements.txt")
    
    return all_installed


def check_data_files():
    """Check if data files exist"""
    print("\nChecking data files:")
    
    files = [
        "data/clinic_info.json"
    ]
    
    all_exist = True
    for file in files:
        if Path(file).exists():
            print(f"  ✓ {file}")
        else:
            print(f"  ✗ {file} - missing")
            all_exist = False
    
    return all_exist


def main():
    print("=" * 80)
    print("Medical Appointment Scheduling Agent - Setup Verification")
    print("=" * 80 + "\n")
    
    checks = [
        ("Python Version", check_python_version()),
        ("Dependencies", check_dependencies()),
        ("Environment File", check_env_file()),
        ("Data Files", check_data_files()),
    ]
    
    # Only check env vars if .env exists
    if checks[2][1]:
        checks.append(("Environment Variables", check_env_variables()))
    
    print("\n" + "=" * 80)
    print("Summary:")
    print("=" * 80)
    
    for check_name, passed in checks:
        status = "✓" if passed else "✗"
        print(f"{status} {check_name}")
    
    all_passed = all(passed for _, passed in checks)
    
    print("\n" + "=" * 80)
    if all_passed:
        print("✓ All checks passed! You're ready to run the application.")
        print("\nStart the server with:")
        print("  python backend/main.py")
        print("\nOr test with:")
        print("  python interactive_client.py")
    else:
        print("✗ Some checks failed. Please fix the issues above.")
        print("\nQuick setup guide:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Copy .env.example to .env: cp .env.example .env")
        print("3. Edit .env and add your API keys")
        print("4. Run this script again to verify")
    print("=" * 80)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
