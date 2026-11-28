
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


def get_checkpoint_history(limit=100):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT
                checkpoint_id,
                last_record_id,
                checkpoint_time,
                status
            FROM checkpoints
            ORDER BY checkpoint_id DESC
            LIMIT %s
            """,
            (limit,)
        )

        return cursor.fetchall()

    finally:

        cursor.close()
        db.close()


def get_checkpoint_count():

    db = get_connection()
    cursor = db.cursor()

    try:

        cursor.execute(
            "SELECT COUNT(*) FROM checkpoints"
        )

        return cursor.fetchone()[0]

    finally:

        cursor.close()
        db.close()
