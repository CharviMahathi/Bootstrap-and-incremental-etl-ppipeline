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
# GET LATEST CHECKPOINT
# --------------------------------------------------

def get_latest_checkpoint(cursor):

    cursor.execute("""
        SELECT checkpoint_id, last_record_id, status
        FROM checkpoints
        ORDER BY checkpoint_id DESC
        LIMIT 1
    """)

    return cursor.fetchone()


# --------------------------------------------------
# SELF-HEALING RECOVERY
# --------------------------------------------------

def recover_pipeline(failure_type="Pipeline Failure"):

    db = get_connection()
    cursor = db.cursor()

    try:

        print("\n" + "=" * 55)
        print("SELF-HEALING RECOVERY")
        print("=" * 55)

        failure_type = str(failure_type)[:100]

        print("Failure detected:", failure_type)

        # 1. CHECK SOURCE DATA

        cursor.execute("""
            SELECT COUNT(*), COALESCE(MAX(id), 0)
            FROM source_data
        """)

        source_count, latest_source_id = cursor.fetchone()

        print("Source records:", source_count)
        print("Latest source ID:", latest_source_id)

        # 2. GET LATEST CHECKPOINT

        checkpoint = get_latest_checkpoint(cursor)

        if checkpoint is None:

            print("No checkpoint found.")
            print("Starting recovery from the beginning.")

            checkpoint_id = None
            last_record_id = 0

        else:

            checkpoint_id = checkpoint[0]
            last_record_id = checkpoint[1]
            checkpoint_status = checkpoint[2]

            print("Latest checkpoint ID:", checkpoint_id)
            print("Checkpoint status:", checkpoint_status)

            if checkpoint_status != "VALID":
                raise Exception(
                    "Latest checkpoint is invalid. Recovery stopped."
                )

            if last_record_id is None or last_record_id < 0:
                raise Exception(
                    "Checkpoint record ID is invalid."
                )

            if last_record_id > latest_source_id:
                raise Exception(
                    "Checkpoint is ahead of source data."
                )

        print("Recovery checkpoint:", last_record_id)

        # 3. FETCH RECORDS REQUIRING RECOVERY

        cursor.execute("""
            SELECT id, record_id, data_value
            FROM source_data
            WHERE id > %s
            ORDER BY id
        """, (last_record_id,))

        records = cursor.fetchall()

        print("Records requiring recovery:", len(records))

        # 4. HANDLE NO RECORDS

        if not records:

            if source_count == 0 and checkpoint is None:
                recovery_status = "EMPTY_BOOTSTRAP"
            else:
                recovery_status = "NO_RECORDS"

            print("No records require reprocessing.")

            cursor.execute("""
                INSERT INTO recovery_log
                (failure_type,
                 recovery_status,
                 recovered_from_checkpoint,
                 records_reprocessed)
                VALUES (%s, %s, %s, %s)
            """, (
                failure_type,
                recovery_status,
                checkpoint_id,
                0
            ))

            db.commit()

            return {
                "status": recovery_status,
                "records_reprocessed": 0,
                "latest_record_id": last_record_id
            }

        # 5. PROCESS RECORDS USING SPARK

        print("\nStarting recovery through Spark...")

        records_processed = write_to_delta(records)

        if records_processed != len(records):
            raise Exception(
                "Recovery processing was incomplete."
            )

        latest_recovered_id = records[-1][0]

        # 6. VALIDATE RECOVERY

        if latest_recovered_id > latest_source_id:
            raise Exception(
                "Recovered watermark exceeds source watermark."
            )

        if latest_recovered_id <= last_record_id:
            raise Exception(
                "Recovered watermark did not advance."
            )

        print("Latest recovered ID:", latest_recovered_id)

        # 7. SAVE NEW CHECKPOINT

        cursor.execute("""
            INSERT INTO checkpoints
            (last_record_id, status)
            VALUES (%s, 'VALID')
        """, (latest_recovered_id,))

        # 8. RECORD RECOVERY EVENT

        cursor.execute("""
            INSERT INTO recovery_log
            (failure_type,
             recovery_status,
             recovered_from_checkpoint,
             records_reprocessed)
            VALUES (%s, %s, %s, %s)
        """, (
            failure_type,
            "RECOVERED",
            checkpoint_id,
            records_processed
        ))

        # 9. COMMIT DATABASE CHANGES

        db.commit()

        print("\n" + "=" * 55)
        print("RECOVERY COMPLETED SUCCESSFULLY")
        print("=" * 55)

        print("Records recovered:", records_processed)
        print("New checkpoint:", latest_recovered_id)

        return {
            "status": "RECOVERED",
            "records_reprocessed": records_processed,
            "recovered_from_checkpoint": checkpoint_id,
            "latest_record_id": latest_recovered_id
        }

    except Exception as error:

        db.rollback()

        print("\nRECOVERY FAILED:", error)

        raise

    finally:

        cursor.close()
        db.close()


# --------------------------------------------------
# DIRECT EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    result = recover_pipeline()

    print("\nRECOVERY RESULT:")
    print(result)