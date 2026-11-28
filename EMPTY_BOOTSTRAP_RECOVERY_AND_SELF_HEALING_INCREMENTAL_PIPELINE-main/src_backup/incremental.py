import mysql.connector


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Yashitha@2005",
        database="self_healing_pipeline"
    )


def process_incremental_data(simulate_failure=False):

    db = get_connection()
    cursor = db.cursor()

    try:

        print("\n-----------------------------------")
        print("INCREMENTAL PROCESSING")
        print("-----------------------------------")

        # ---------------------------------------------
        # 1. GET LATEST VALID CHECKPOINT
        # ---------------------------------------------

        cursor.execute("""
            SELECT last_record_id
            FROM checkpoints
            WHERE status = 'VALID'
            ORDER BY checkpoint_id DESC
            LIMIT 1
        """)

        checkpoint = cursor.fetchone()

        if checkpoint:

            last_id = checkpoint[0]

            print("Last checkpoint:", last_id)

        else:

            # Empty bootstrap condition
            last_id = 0

            print("No checkpoint found.")
            print("Starting EMPTY BOOTSTRAP.")

        # ---------------------------------------------
        # 2. FIND NEW RECORDS
        # ---------------------------------------------

        cursor.execute("""
            SELECT id, record_id, data_value
            FROM source_data
            WHERE id > %s
            ORDER BY id
        """, (last_id,))

        new_records = cursor.fetchall()

        print("New records found:", len(new_records))

        # ---------------------------------------------
        # 3. NOTHING NEW
        # ---------------------------------------------

        if not new_records:

            print("No new records to process.")

            return {
                "status": "NO_NEW_DATA",
                "records_processed": 0,
                "last_record_id": last_id
            }

        # ---------------------------------------------
        # 4. PROCESS RECORDS
        # ---------------------------------------------

        print("\nProcessing records:")

        for record in new_records:

            print("Processing:", record)

        # ---------------------------------------------
        # 5. SIMULATE FAILURE
        # ---------------------------------------------

        if simulate_failure:

            print("\nSIMULATING PIPELINE FAILURE...")

            raise Exception(
                "SIMULATED PIPELINE FAILURE"
            )

        # ---------------------------------------------
        # 6. FIND LAST PROCESSED RECORD
        # ---------------------------------------------

        latest_id = new_records[-1][0]

        # ---------------------------------------------
        # 7. SAVE CHECKPOINT
        # ---------------------------------------------

        cursor.execute("""
            INSERT INTO checkpoints
            (last_record_id, status)
            VALUES (%s, 'VALID')
        """, (latest_id,))

        db.commit()

        print("\nCheckpoint updated to:", latest_id)

        return {
            "status": "SUCCESS",
            "records_processed": len(new_records),
            "last_record_id": latest_id
        }

    except Exception:

        db.rollback()

        raise

    finally:

        cursor.close()
        db.close()


if __name__ == "__main__":

    process_incremental_data()