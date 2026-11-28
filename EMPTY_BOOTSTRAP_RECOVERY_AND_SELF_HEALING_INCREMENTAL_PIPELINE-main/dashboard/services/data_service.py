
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


def get_source_records(limit=100):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT id, record_id, data_value
            FROM source_data
            ORDER BY id DESC
            LIMIT %s
            """,
            (limit,)
        )

        return cursor.fetchall()

    finally:

        cursor.close()
        db.close()


def search_source_records(search_term):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    try:

        search_pattern = f"%{search_term}%"

        cursor.execute(
            """
            SELECT id, record_id, data_value
            FROM source_data
            WHERE CAST(id AS CHAR) LIKE %s
               OR record_id LIKE %s
               OR data_value LIKE %s
            ORDER BY id DESC
            LIMIT 500
            """,
            (
                search_pattern,
                search_pattern,
                search_pattern
            )
        )

        return cursor.fetchall()

    finally:

        cursor.close()
        db.close()


def get_source_record_count():

    db = get_connection()
    cursor = db.cursor()

    try:

        cursor.execute(
            "SELECT COUNT(*) FROM source_data"
        )

        return cursor.fetchone()[0]

    finally:

        cursor.close()
        db.close()
