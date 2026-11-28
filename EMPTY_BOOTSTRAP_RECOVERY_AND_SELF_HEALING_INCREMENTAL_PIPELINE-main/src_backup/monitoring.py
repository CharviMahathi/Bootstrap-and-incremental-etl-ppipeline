import mysql.connector
from datetime import datetime


def get_connection():

    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Yashitha@2005",
        database="self_healing_pipeline"
    )


def check_pipeline_health():

    db = get_connection()
    cursor = db.cursor()

    try:

        print("\n-----------------------------------")
        print("PIPELINE HEALTH CHECK")
        print("-----------------------------------")

        # Check source records
        cursor.execute("""
            SELECT COUNT(*)
            FROM source_data
        """)

        source_count = cursor.fetchone()[0]

        print("Source records:", source_count)

        # Check latest checkpoint
        cursor.execute("""
            SELECT checkpoint_id,
                   last_record_id,
                   status
            FROM checkpoints
            ORDER BY checkpoint_id DESC
            LIMIT 1
        """)

        checkpoint = cursor.fetchone()

        if checkpoint:

            checkpoint_id = checkpoint[0]
            last_record_id = checkpoint[1]
            status = checkpoint[2]

            print("Latest checkpoint:", checkpoint_id)
            print("Last processed ID:", last_record_id)
            print("Checkpoint status:", status)

            if status == "VALID":

                pipeline_state = "HEALTHY"

            else:

                pipeline_state = "CHECKPOINT_INVALID"

        else:

            print("No checkpoint found.")
            print("Bootstrap state detected.")

            pipeline_state = "BOOTSTRAP"

        print("Pipeline state:", pipeline_state)
        print("Health check time:", datetime.now())

        return {
            "source_records": source_count,
            "pipeline_state": pipeline_state
        }

    finally:

        cursor.close()
        db.close()


if __name__ == "__main__":

    check_pipeline_health()