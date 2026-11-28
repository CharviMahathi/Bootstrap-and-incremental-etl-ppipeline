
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


def get_performance_summary():
    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                COUNT(*) AS total_executions,
                SUM(execution_status = 'SUCCESS') AS successful,
                SUM(execution_status = 'FAILED') AS failed,
                SUM(execution_status = 'RUNNING') AS running,
                COALESCE(SUM(records_processed), 0) AS total_records,
                COALESCE(AVG(
                    CASE
                        WHEN execution_status IN ('SUCCESS', 'FAILED')
                        THEN duration_seconds
                    END
                ), 0) AS average_duration
            FROM execution_history
        """)

        return cursor.fetchone()

    finally:
        cursor.close()
        connection.close()


def get_daily_performance():
    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                DATE(start_time) AS execution_date,
                COUNT(*) AS total_executions,
                SUM(execution_status = 'SUCCESS') AS successful,
                SUM(execution_status = 'FAILED') AS failed,
                COALESCE(SUM(records_processed), 0) AS records_processed,
                COALESCE(AVG(duration_seconds), 0) AS average_duration
            FROM execution_history
            GROUP BY DATE(start_time)
            ORDER BY execution_date
        """)

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()
