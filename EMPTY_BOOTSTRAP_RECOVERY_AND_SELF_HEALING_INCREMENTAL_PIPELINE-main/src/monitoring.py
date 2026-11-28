
import os
import mysql.connector
from datetime import datetime


# --------------------------------------------------
# MYSQL CONNECTION
# --------------------------------------------------


def get_connection():

    password = os.environ.get("MYSQL_PASSWORD")

    if not password:
        raise ValueError(
            "MYSQL_PASSWORD environment variable is not set."
        )

    return mysql.connector.connect(
        host=os.environ.get("MYSQL_HOST", "localhost"),
        user=os.environ.get("MYSQL_USER", "root"),
        password=password,
        database=os.environ.get(
            "MYSQL_DATABASE",
            "self_healing_pipeline"
        )
    )



# --------------------------------------------------
# PIPELINE HEALTH MONITORING
# --------------------------------------------------

def check_pipeline_health():

    db = get_connection()
    cursor = db.cursor()

    try:
        print("\n" + "=" * 55)
        print("PIPELINE HEALTH MONITORING")
        print("=" * 55)

        # 1. CHECK SOURCE DATA

        cursor.execute("""
            SELECT COUNT(*), COALESCE(MAX(id), 0)
            FROM source_data
        """)

        source_result = cursor.fetchone()

        source_count = source_result[0]
        latest_source_id = source_result[1]

        print("Total source records:", source_count)
        print("Latest source record ID:", latest_source_id)

        # 2. CHECK LATEST CHECKPOINT

        cursor.execute("""
            SELECT checkpoint_id,
                   last_record_id,
                   status
            FROM checkpoints
            ORDER BY checkpoint_id DESC
            LIMIT 1
        """)

        checkpoint = cursor.fetchone()

        if checkpoint is None:

            if source_count == 0:
                pipeline_state = "EMPTY_BOOTSTRAP"
            else:
                pipeline_state = "BOOTSTRAP_PENDING"

            checkpoint_id = None
            last_record_id = 0
            checkpoint_status = "NOT_CREATED"

        else:

            checkpoint_id = checkpoint[0]
            last_record_id = checkpoint[1]
            checkpoint_status = checkpoint[2]

            if (
                checkpoint_status != "VALID"
                or last_record_id is None
                or last_record_id < 0
            ):
                pipeline_state = "CHECKPOINT_INVALID"

            elif last_record_id > latest_source_id:
                pipeline_state = "CHECKPOINT_AHEAD_OF_SOURCE"

            elif last_record_id == latest_source_id:
                pipeline_state = "HEALTHY"

            else:
                pipeline_state = "NEW_DATA_AVAILABLE"

        # 3. DISPLAY HEALTH INFORMATION

        print("\nCheckpoint ID:", checkpoint_id)
        print("Last processed ID:", last_record_id)
        print("Checkpoint status:", checkpoint_status)

        print("\nPipeline state:", pipeline_state)
        print("Health check time:", datetime.now())

        # 4. RETURN HEALTH RESULT

        return {
            "source_records": source_count,
            "latest_source_id": latest_source_id,
            "checkpoint_id": checkpoint_id,
            "last_record_id": last_record_id,
            "checkpoint_status": checkpoint_status,
            "pipeline_state": pipeline_state
        }

    finally:
        cursor.close()
        db.close()


# --------------------------------------------------
# DIRECT EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    result = check_pipeline_health()

    print("\nHEALTH CHECK RESULT:")
    print(result)
