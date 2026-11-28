
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def run_unit_tests():

    test_file = PROJECT_ROOT / "src" / "test_pipeline.py"

    command = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        str(PROJECT_ROOT / "src"),
        "-p",
        "test_pipeline.py",
        "-v"
    ]

    try:

        process = subprocess.run(
            command,
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=120
        )

        output = process.stdout + process.stderr

        # Count test results
        passed = output.count("... ok")
        failed = output.count("... FAIL")
        errors = output.count("... ERROR")

        total = passed + failed + errors

        return {
            "success": process.returncode == 0,
            "total": total,
            "passed": passed,
            "failed": failed + errors,
            "execution_time": None,
            "logs": output,
            "error": None
        }

    except subprocess.TimeoutExpired:

        return {
            "success": False,
            "total": 0,
            "passed": 0,
            "failed": 0,
            "execution_time": None,
            "logs": "",
            "error": "Test execution timed out."
        }

    except Exception as error:

        return {
            "success": False,
            "total": 0,
            "passed": 0,
            "failed": 0,
            "execution_time": None,
            "logs": "",
            "error": str(error)
        }
