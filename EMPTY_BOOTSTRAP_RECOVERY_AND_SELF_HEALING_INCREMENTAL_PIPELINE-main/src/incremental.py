
import os
import mysql.connector

from pipeline import write_to_delta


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
# INCREMENTAL DATA PROCESSING
# --------------------------------------------------

def process_incremental_data(simulate_failure=False):

    db = get_connection()
    cursor = db.cursor()

    try:

        print("\n" + "=" * 55)
        print("INCREMENTAL PROCESSING")
        print("=" * 55)

        # 1. CHECK SOURCE DATA

        cursor.execute("""
            SELECT COUNT(*), COALESCE(MAX(id), 0)
            FROM source_data
        """)

        source_count, latest_source_id = cursor.fetchone()

        print("Total source records:", source_count)
        print("Latest source ID:", latest_source_id)

        # 2. GET LATEST CHECKPOINT

        cursor.execute("""
            SELECT checkpoint_id, last_record_id, status
            FROM checkpoints
            ORDER BY checkpoint_id DESC
            LIMIT 1
        """)

        checkpoint = cursor.fetchone()

        if checkpoint is None:

            last_id = 0

            print("No checkpoint found.")
            print("Starting initial bootstrap.")

        else:

            checkpoint_id = checkpoint[0]
            last_id = checkpoint[1]
            checkpoint_status = checkpoint[2]

            print("Latest checkpoint ID:", checkpoint_id)
            print("Checkpoint status:", checkpoint_status)

            # Validate checkpoint status

            if checkpoint_status != "VALID":
                raise Exception("Latest checkpoint is not VALID.")

            # Validate checkpoint value

            if last_id is None or last_id < 0:
                raise Exception("Checkpoint record ID is invalid.")

            # Check whether checkpoint is ahead of source

            if last_id > latest_source_id:
                raise Exception(
                    "Checkpoint is ahead of the source data."
                )

            print("Latest valid checkpoint:", last_id)

        # 3. FETCH NEW RECORDS

        cursor.execute("""
            SELECT id, record_id, data_value
            FROM source_data
            WHERE id > %s
            ORDER BY id
        """, (last_id,))

        new_records = cursor.fetchall()

        print("New records found:", len(new_records))

        # 4. HANDLE EMPTY SOURCE / NO NEW DATA

        if not new_records:

            if source_count == 0 and checkpoint is None:

                print("EMPTY BOOTSTRAP DETECTED.")
                status = "EMPTY_BOOTSTRAP"

            else:

                print("No new records available.")
                status = "NO_NEW_DATA"

            return {
                "status": status,
                "records_processed": 0,
                "last_record_id": last_id
            }

        # 5. SIMULATE FAILURE IF REQUESTED

        if simulate_failure:

            print("\nSIMULATING PIPELINE FAILURE...")

            raise Exception("SIMULATED PIPELINE FAILURE")

        # 6. PROCESS RECORDS USING APACHE SPARK

        print("\nSending records to Apache Spark...")

        records_processed = write_to_delta(new_records)

        if records_processed != len(new_records):
            raise Exception(
                "Delta Lake record processing was incomplete."
            )

        print("\nSpark processing completed.")
        print("Records stored in Delta Lake:", records_processed)

        # 7. VALIDATE LATEST PROCESSED RECORD

        latest_id = new_records[-1][0]

        if latest_id > latest_source_id:
            raise Exception(
                "Processed record ID exceeds source watermark."
            )

        print("Latest processed record ID:", latest_id)

        # 8. UPDATE CHECKPOINT AFTER DELTA SUCCESS

        cursor.execute("""
            INSERT INTO checkpoints
            (last_record_id, status)
            VALUES (%s, 'VALID')
        """, (latest_id,))

        db.commit()

        print("\nCheckpoint successfully updated:", latest_id)

        # 9. RETURN RESULT

        return {
            "status": "SUCCESS",
            "records_processed": records_processed,
            "last_record_id": latest_id
        }

    except Exception as error:

        db.rollback()

        print("\nINCREMENTAL PROCESSING FAILED:", error)

        raise

    finally:

        cursor.close()
        db.close()


# --------------------------------------------------
# DIRECT EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    result = process_incremental_data()

    print("\nFINAL RESULT:")
    print(result)
