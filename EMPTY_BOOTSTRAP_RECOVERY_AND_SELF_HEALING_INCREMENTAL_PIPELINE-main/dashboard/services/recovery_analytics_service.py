
from dashboard.services.recovery_service import get_recovery_logs


def get_recovery_analytics():
    records = get_recovery_logs(limit=10000)

    total_attempts = len(records)

    successful = sum(
        1 for record in records
        if record["recovery_status"] == "RECOVERED"
    )

    no_records = sum(
        1 for record in records
        if record["recovery_status"] == "NO_RECORDS"
    )

    failed = total_attempts - successful - no_records

    total_reprocessed = sum(
        int(record["records_reprocessed"] or 0)
        for record in records
    )

    eligible_attempts = successful + failed

    success_rate = (
        successful / eligible_attempts * 100
        if eligible_attempts else 0
    )

    return {
        "total_attempts": total_attempts,
        "successful": successful,
        "failed": failed,
        "no_records": no_records,
        "total_reprocessed": total_reprocessed,
        "success_rate": round(success_rate, 2),
        "records": records
    }
