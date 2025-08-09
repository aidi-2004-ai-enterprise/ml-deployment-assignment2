

import subprocess
import sys
import os

def run_tests_with_coverage():
    """Run pytest with coverage reporting."""
    
    print("🧪 Running unit tests with coverage...")
    
    # Run pytest with coverage
    cmd = [
        sys.executable, "-m", "pytest",
        "--cov=app",                    # Coverage for app package
        "--cov-report=html",            # HTML coverage report
        "--cov-report=term-missing",    # Terminal report showing missing lines
        "--cov-fail-under=80",          # Fail if coverage is below 80%
        "-v",                           # Verbose output
        "tests/"                        # Test directory
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
        
        print("\n✅ All tests passed!")
        print("📊 Coverage report generated in htmlcov/index.html")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Tests failed!")
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        return False
    
    return True

if __name__ == "__main__":
    success = run_tests_with_coverage()
    if not success:
        sys.exit(1)