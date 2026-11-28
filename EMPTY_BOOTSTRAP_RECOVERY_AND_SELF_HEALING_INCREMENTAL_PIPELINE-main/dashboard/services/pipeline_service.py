
import sys
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

# --------------------------------------------------
# PROJECT PATH CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_PATH = PROJECT_ROOT / "src"

if str(SOURCE_PATH) not in sys.path:
    sys.path.insert(0, str(SOURCE_PATH))


# --------------------------------------------------
# IMPORT EXISTING PIPELINE FUNCTIONS
# --------------------------------------------------

from monitoring import check_pipeline_health


# --------------------------------------------------
# HEALTH MONITORING SERVICE
# --------------------------------------------------

def run_health_check():

    output = StringIO()

    try:

        # Capture the existing monitoring output
        with redirect_stdout(output):

            result = check_pipeline_health()

        return {
            "success": True,
            "result": result,
            "logs": output.getvalue(),
            "error": None
        }

    except Exception as error:

        return {
            "success": False,
            "result": None,
            "logs": output.getvalue(),
            "error": str(error)
        }
