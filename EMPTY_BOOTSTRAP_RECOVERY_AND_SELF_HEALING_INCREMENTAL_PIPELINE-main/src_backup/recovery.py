import mysql.connector


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Yashitha@2005",
        database="self_healing_pipeline"
    )


def get_latest_checkpoint(cursor):
    cursor.execute("""
        SELECT checkpoint_id, last_record_id
        FROM checkpoints
        WHERE status = 'VALID'
        ORDER BY checkpoint_id DESC
        LIMIT 1
    """)

    return cursor.fetchone()


def recover_pipeline(failure_type="Simulated Pipeline Failure"):

    db = get_connection()
    cursor = db.cursor()

    print("===================================")
    print("      SELF-HEALING RECOVERY")
    print("===================================")

    # 1. Detect failure
    print("\nFailure detected!")
    print("Failure type:", failure_type)

    # 2. Find the latest valid checkpoint
    checkpoint = get_latest_checkpoint(cursor)

    if checkpoint is None:
        print("No valid checkpoint found.")
        cursor.close()
        db.close()
        return

    checkpoint_id = checkpoint[0]
    last_record_id = checkpoint[1]

    print("\nValid checkpoint found:")
    print("Checkpoint ID:", checkpoint_id)
    print("Last processed ID:", last_record_id)

    # 3. Find records after the checkpoint
    cursor.execute("""
        SELECT id, record_id, data_value
        FROM source_data
        WHERE id > %s
        ORDER BY id
    """, (last_record_id,))

    records_to_reprocess = cursor.fetchall()

    print("\nRecords requiring recovery:",
          len(records_to_reprocess))

    # 4. Reprocess the interrupted records
    if records_to_reprocess:

        print("\nReprocessing records:")

        for record in records_to_reprocess:
            print("Recovering:", record)

        # Latest recovered record
        latest_recovered_id = records_to_reprocess[-1][0]

        # 5. Create a new valid checkpoint
        cursor.execute("""
            INSERT INTO checkpoints
            (last_record_id, status)
            VALUES (%s, 'VALID')
        """, (latest_recovered_id,))

        print(
            "\nNew checkpoint created:",
            latest_recovered_id
        )

    else:
        latest_recovered_id = last_record_id

        print("\nNo records require recovery.")

    # 6. Record recovery event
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
        len(records_to_reprocess)
    ))

    db.commit()

    print("\n===================================")
    print("   RECOVERY COMPLETED SUCCESSFULLY")
    print("===================================")

    print("Recovered from checkpoint:",
          checkpoint_id)

    print("Records reprocessed:",
          len(records_to_reprocess))

    print("Pipeline can resume from:",
          latest_recovered_id)
    return {
    "status": "RECOVERED",
    "records_reprocessed": len(records_to_reprocess),
    "recovered_from_checkpoint": checkpoint_id,
    "latest_record_id": latest_recovered_id
}

    cursor.close()
    db.close()


if __name__ == "__main__":
    recover_pipeline()