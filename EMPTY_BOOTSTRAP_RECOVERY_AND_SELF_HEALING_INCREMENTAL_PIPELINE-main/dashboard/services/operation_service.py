
import sys
import threading
import time
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

# --------------------------------------------------
# PROJECT PATH
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_PATH = PROJECT_ROOT / "src"

if str(SOURCE_PATH) not in sys.path:
    sys.path.insert(0, str(SOURCE_PATH))


# --------------------------------------------------
# IMPORT EXISTING PIPELINE FUNCTIONS
# --------------------------------------------------

from main import run_pipeline
from incremental import process_incremental_data
from recovery import recover_pipeline
from bootstrap import run_bootstrap

from dashboard.services.execution_service import (
    start_execution,
    finish_execution
)


# --------------------------------------------------
# OPERATION LOCK
# --------------------------------------------------

_operation_lock = threading.Lock()


# --------------------------------------------------
# RESULT HELPERS
# --------------------------------------------------

def _get_records_processed(result):
    """Extract the number of records processed from a result."""

    if not isinstance(result, dict):
        return 0

    return int(
        result.get(
            "records_processed",
            result.get("records_reprocessed", 0)
        ) or 0
    )


def _is_successful_result(result):
    """Identify unsuccessful pipeline outcomes."""

    if not isinstance(result, dict):
        return True

    status = str(result.get("status", "")).upper()

    failed_statuses = {
        "FAILED",
        "ERROR",
        "RECOVERY_FAILED"
    }

    return status not in failed_statuses


# --------------------------------------------------
# EXECUTE AND TRACK PIPELINE OPERATIONS
# --------------------------------------------------

def _execute_operation(operation_name, operation_function, **kwargs):
    """
    Execute one pipeline operation, capture logs,
    prevent simultaneous operations and save execution history.
    """

    if not _operation_lock.acquire(blocking=False):

        return {
            "success": False,
            "busy": True,
            "operation": operation_name,
            "result": None,
            "logs": "",
            "error": "Another pipeline operation is already running."
        }

    output = StringIO()
    execution_id = None
    start_time = time.perf_counter()

    success = False
    result = None
    error_message = None

    try:

        # Create permanent execution history entry.
        execution_id = start_execution(operation_name)

        # Execute the original pipeline function.
        with redirect_stdout(output):

            result = operation_function(**kwargs)

        success = _is_successful_result(result)

        if not success:

            error_message = (
                result.get("error", "Pipeline operation failed.")
                if isinstance(result, dict)
                else "Pipeline operation failed."
            )

    except Exception as error:

        success = False
        error_message = str(error)

    finally:

        duration = round(time.perf_counter() - start_time, 3)

        # Save the final execution status.
        if execution_id is not None:

            try:

                finish_execution(
                    execution_id=execution_id,
                    status="SUCCESS" if success else "FAILED",
                    records_processed=_get_records_processed(result),
                    duration_seconds=duration,
                    error_details=error_message
                )

            except Exception as history_error:

                output.write(
                    "\nWARNING: Could not update execution history: "
                    f"{history_error}\n"
                )

                if error_message is None:
                    error_message = (
                        "Pipeline operation completed, but execution "
                        f"history could not be updated: {history_error}"
                    )

        _operation_lock.release()

    return {
        "success": success,
        "busy": False,
        "operation": operation_name,
        "result": result,
        "logs": output.getvalue(),
        "error": error_message,
        "execution_id": execution_id,
        "duration_seconds": duration
    }


# --------------------------------------------------
# PIPELINE OPERATIONS
# --------------------------------------------------

def run_full_pipeline():

    return _execute_operation(
        "Full Pipeline",
        run_pipeline
    )


def run_failure_simulation():

    return _execute_operation(
        "Failure Simulation",
        run_pipeline,
        simulate_failure=True
    )


def run_incremental():

    return _execute_operation(
        "Incremental Processing",
        process_incremental_data
    )


def run_recovery():

    return _execute_operation(
        "Manual Recovery",
        recover_pipeline
    )


def run_initial_bootstrap():

    return _execute_operation(
        "Initial Bootstrap",
        run_bootstrap
    )
