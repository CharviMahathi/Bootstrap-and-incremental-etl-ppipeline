from monitoring import check_pipeline_health
from incremental import process_incremental_data
from recovery import recover_pipeline


def run_pipeline(simulate_failure=False):

    print("\n")
    print("=" * 55)
    print("   EMPTY BOOTSTRAP RECOVERY & SELF-HEALING PIPELINE")
    print("=" * 55)

    # --------------------------------------------------
    # STEP 1: HEALTH CHECK
    # --------------------------------------------------

    print("\n[1] CHECKING PIPELINE HEALTH")

    health = check_pipeline_health()

    print("Health check completed.")

    # --------------------------------------------------
    # STEP 2: INCREMENTAL PROCESSING
    # --------------------------------------------------

    print("\n[2] STARTING INCREMENTAL PROCESSING")

    try:

        result = process_incremental_data(
            simulate_failure=simulate_failure
        )

        print("\nIncremental processing completed.")

        # --------------------------------------------------
        # STEP 3: SUCCESS
        # --------------------------------------------------

        print("\n[3] PIPELINE EXECUTION SUCCESSFUL")

        print("=" * 55)
        print("PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 55)

        return result

    except Exception as error:

        # --------------------------------------------------
        # STEP 4: FAILURE DETECTION
        # --------------------------------------------------

        print("\n" + "=" * 55)
        print("PIPELINE FAILURE DETECTED")
        print("=" * 55)

        print("Error:", error)

        # --------------------------------------------------
        # STEP 5: AUTOMATIC RECOVERY
        # --------------------------------------------------

        print("\n[4] STARTING AUTOMATIC RECOVERY")

        recovery_result = recover_pipeline(
            failure_type=str(error)
        )

        # --------------------------------------------------
        # STEP 6: RESUME
        # --------------------------------------------------

        if recovery_result:

            print("\n" + "=" * 55)
            print("SELF-HEALING RECOVERY COMPLETED")
            print("=" * 55)

            print("Pipeline recovered successfully.")

        else:

            print("\nRecovery could not be completed.")

        return recovery_result


if __name__ == "__main__":

    run_pipeline(simulate_failure=False)