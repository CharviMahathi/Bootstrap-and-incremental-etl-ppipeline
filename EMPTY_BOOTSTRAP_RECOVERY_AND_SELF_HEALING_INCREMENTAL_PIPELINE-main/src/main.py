
from monitoring import check_pipeline_health
from incremental import process_incremental_data
from recovery import recover_pipeline


# --------------------------------------------------
# MAIN PIPELINE CONTROLLER
# --------------------------------------------------

def run_pipeline(simulate_failure=False):

    print("\n")
    print("=" * 60)
    print(" EMPTY BOOTSTRAP RECOVERY & SELF-HEALING PIPELINE")
    print("=" * 60)

    try:

        # STEP 1: PIPELINE HEALTH MONITORING

        print("\n[STEP 1] CHECKING PIPELINE HEALTH")

        health = check_pipeline_health()
        pipeline_state = health["pipeline_state"]

        print("Current pipeline state:", pipeline_state)

        # STEP 2: HANDLE EMPTY SOURCE

        if pipeline_state == "EMPTY_BOOTSTRAP":

            print("\nSOURCE IS EMPTY.")
            print("Pipeline waiting for source records.")

            return {
                "status": "EMPTY_BOOTSTRAP",
                "records_processed": 0
            }

        # STEP 3: VALIDATE CHECKPOINT

        if pipeline_state in (
            "CHECKPOINT_INVALID",
            "CHECKPOINT_AHEAD_OF_SOURCE"
        ):

            raise Exception(
                f"Invalid pipeline state: {pipeline_state}"
            )

        # STEP 4: INCREMENTAL PROCESSING

        print("\n[STEP 2] STARTING INCREMENTAL PROCESSING")

        result = process_incremental_data(
            simulate_failure=simulate_failure
        )

        if result is None:

            raise Exception(
                "Incremental processing returned no result."
            )

        print("\nIncremental processing result:", result)

        # STEP 5: FINAL STATUS

        print("\n" + "=" * 60)
        print("PIPELINE EXECUTION COMPLETED")
        print("=" * 60)

        return result

    except Exception as error:

        # STEP 6: FAILURE DETECTION

        print("\n" + "=" * 60)
        print("PIPELINE FAILURE DETECTED")
        print("=" * 60)

        print("Failure reason:", error)

        # STEP 7: AUTOMATIC RECOVERY

        print("\n[STEP 3] STARTING AUTOMATIC RECOVERY")

        try:

            recovery_result = recover_pipeline(
                failure_type=str(error)
            )

            if recovery_result is None:

                raise Exception(
                    "Recovery returned no result."
                )

            print("\nRecovery result:", recovery_result)

            # STEP 8: RECOVERY STATUS

            recovery_status = recovery_result.get("status")

            if recovery_status == "RECOVERED":

                print("\nSELF-HEALING RECOVERY SUCCESSFUL")

            elif recovery_status == "NO_RECORDS":

                print("\nRECOVERY CHECK COMPLETED")
                print("No pending records required reprocessing.")

            elif recovery_status == "EMPTY_BOOTSTRAP":

                print("\nSOURCE IS EMPTY.")
                print("No recovery processing was required.")

            else:

                raise Exception(
                    f"Unexpected recovery status: {recovery_status}"
                )

            return recovery_result

        except Exception as recovery_error:

            print("\nAUTOMATIC RECOVERY FAILED")
            print("Recovery error:", recovery_error)

            return {
                "status": "RECOVERY_FAILED",
                "error": str(recovery_error)
            }


# --------------------------------------------------
# PROGRAM ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    result = run_pipeline(simulate_failure=False)

    print("\nFINAL PIPELINE RESULT:")
    print(result)
