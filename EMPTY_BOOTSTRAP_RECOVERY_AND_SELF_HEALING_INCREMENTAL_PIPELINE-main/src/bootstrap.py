
import os
import mysql.connector

from pipeline import (
    write_to_delta,
    create_spark_session,
    DELTA_PATH
)


# --------------------------------------------------
# MYSQL CONNECTION
# --------------------------------------------------

def get_connection():

    password = os.environ.get("MYSQL_PASSWORD")

    if not password:
        raise ValueError(
            "MYSQL_PASSWORD environment variable is not set."
        )

    database = os.environ.get(
        "MYSQL_DATABASE",
        "self_healing_pipeline"
    )

    return mysql.connector.connect(
        host=os.environ.get("MYSQL_HOST", "localhost"),
        user=os.environ.get("MYSQL_USER", "root"),
        password=password,
        database=database
    )


# --------------------------------------------------
# INITIAL BOOTSTRAP PROCESS
# --------------------------------------------------

def run_bootstrap():

    db = get_connection()
    cursor = db.cursor()

    try:

        print("\n" + "=" * 55)
        print("EMPTY BOOTSTRAP RECOVERY & SELF-HEALING PIPELINE")
        print("INITIAL BOOTSTRAP PROCESS")
        print("=" * 55)

        # STEP 1: READ MYSQL SOURCE DATA

        print("\n[STEP 1] READING MYSQL SOURCE DATA")

        cursor.execute("""
            SELECT id, record_id, data_value
            FROM source_data
            ORDER BY id
        """)

        records = cursor.fetchall()

        print("Source records found:", len(records))

        # STEP 2: HANDLE EMPTY SOURCE

        if not records:

            print("\nSOURCE IS EMPTY.")
            print("Pipeline waiting for source records.")

            return {
                "status": "EMPTY_BOOTSTRAP",
                "records_processed": 0,
                "delta_records_verified": 0
            }

        # STEP 3: CHECK EXISTING CHECKPOINT

        print("\n[STEP 2] CHECKING EXISTING CHECKPOINT")

        cursor.execute("""
            SELECT checkpoint_id, last_record_id, status
            FROM checkpoints
            ORDER BY checkpoint_id DESC
            LIMIT 1
        """)

        existing_checkpoint = cursor.fetchone()

        if existing_checkpoint is not None:

            raise Exception(
                "Bootstrap stopped: a checkpoint already exists. "
                "Use incremental processing instead."
            )

        print("No checkpoint found.")
        print("Initial bootstrap can proceed.")

        # STEP 4: WRITE RECORDS TO DELTA LAKE

        print("\n[STEP 3] STARTING INITIAL BOOTSTRAP")

        print("Writing records to Delta Lake...")
        print("Delta storage path:", DELTA_PATH)

        processed = write_to_delta(records)

        if processed != len(records):

            raise Exception(
                "Bootstrap Delta verification failed."
            )

        print("Records written to Delta Lake:", processed)

        # STEP 5: VERIFY DELTA LAKE

        print("\n[STEP 4] VERIFYING DELTA LAKE DATA")

        spark = create_spark_session()

        try:

            delta_df = (
                spark.read
                .format("delta")
                .load(DELTA_PATH)
            )

            delta_count = delta_df.count()

            mysql_ids = {
                record[0] for record in records
            }

            delta_ids = {
                row["id"]
                for row in (
                    delta_df
                    .select("id")
                    .collect()
                )
            }

            print("MySQL record count:", len(records))
            print("Delta record count:", delta_count)

            missing_ids = mysql_ids - delta_ids
            extra_ids = delta_ids - mysql_ids

            if missing_ids:

                raise Exception(
                    f"Delta is missing source IDs: {missing_ids}"
                )

            if extra_ids:

                raise Exception(
                    f"Delta contains unexpected IDs: {extra_ids}"
                )

            if delta_count != len(records):

                raise Exception(
                    "MySQL and Delta record counts do not match."
                )

            print("\nDELTA STORAGE AND VERIFICATION SUCCESSFUL")

        finally:

            spark.stop()

        # STEP 6: CREATE INITIAL CHECKPOINT

        print("\n[STEP 5] CREATING INITIAL CHECKPOINT")

        latest_record_id = records[-1][0]

        cursor.execute("""
            INSERT INTO checkpoints
            (last_record_id, status)
            VALUES (%s, 'VALID')
        """, (latest_record_id,))

        db.commit()

        print("Initial checkpoint created:", latest_record_id)

        # STEP 7: FINAL BOOTSTRAP RESULT

        print("\n" + "=" * 55)
        print("BOOTSTRAP COMPLETED SUCCESSFULLY")
        print("=" * 55)

        print("Records processed:", processed)
        print("Delta records verified:", delta_count)
        print("Latest checkpoint:", latest_record_id)

        return {
            "status": "BOOTSTRAP_SUCCESS",
            "records_processed": processed,
            "delta_records_verified": delta_count,
            "latest_record_id": latest_record_id
        }

    except Exception as error:

        db.rollback()

        print("\nBOOTSTRAP FAILED:", error)

        raise

    finally:

        cursor.close()
        db.close()


# --------------------------------------------------
# DIRECT EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    result = run_bootstrap()

    print("\nBOOTSTRAP RESULT:")
    print(result)
