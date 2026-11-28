
import os
import mysql.connector


def get_connection():
    password = os.getenv("MYSQL_PASSWORD")

    if not password:
        raise ValueError("MYSQL_PASSWORD environment variable is not set.")

    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=password,
        database="self_healing_pipeline"
    )


def start_execution(operation_name):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO execution_history
            (operation_name, start_time, execution_status)
            VALUES (%s, NOW(), %s)
            """,
            (operation_name, "RUNNING")
        )

        execution_id = cursor.lastrowid
        connection.commit()

        return execution_id

    finally:
        cursor.close()
        connection.close()


def finish_execution(
    execution_id,
    status,
    records_processed=0,
    duration_seconds=0,
    error_details=None
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE execution_history
            SET
                end_time = NOW(),
                execution_status = %s,
                records_processed = %s,
                duration_seconds = %s,
                error_details = %s
            WHERE execution_id = %s
            """,
            (
                status,
                records_processed,
                duration_seconds,
                error_details,
                execution_id
            )
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()


def get_execution_history(limit=100):
    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT *
            FROM execution_history
            ORDER BY execution_id DESC
            LIMIT %s
            """,
            (limit,)
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def get_execution_count():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM execution_history"
        )

        return cursor.fetchone()[0]

    finally:
        cursor.close()
        connection.close()
