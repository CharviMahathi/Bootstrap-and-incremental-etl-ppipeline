
import os
import mysql.connector


def get_connection():

    password = os.environ.get("MYSQL_PASSWORD")

    if not password:
        raise ValueError(
            "MYSQL_PASSWORD environment variable is not set."
        )

    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=password,
        database="self_healing_pipeline"
    )


def get_recovery_logs(limit=100):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT
                recovery_id,
                failure_type,
                failure_time,
                recovery_status,
                recovered_from_checkpoint,
                records_reprocessed
            FROM recovery_log
            ORDER BY recovery_id DESC
            LIMIT %s
            """,
            (limit,)
        )

        return cursor.fetchall()

    finally:

        cursor.close()
        db.close()


def get_recovery_count():

    db = get_connection()
    cursor = db.cursor()

    try:

        cursor.execute(
            "SELECT COUNT(*) FROM recovery_log"
        )

        return cursor.fetchone()[0]

    finally:

        cursor.close()
        db.close()
