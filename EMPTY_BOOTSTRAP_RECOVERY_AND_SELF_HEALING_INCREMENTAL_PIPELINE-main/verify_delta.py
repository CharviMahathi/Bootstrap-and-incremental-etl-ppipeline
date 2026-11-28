
from pathlib import Path

from pyspark.sql import SparkSession
from delta.tables import DeltaTable

from src.pipeline import create_spark_session, DELTA_PATH


def verify_delta():

    print("\n" + "=" * 55)
    print("DELTA LAKE RECOVERY VERIFICATION")
    print("=" * 55)

    spark = create_spark_session()

    try:
        if not DeltaTable.isDeltaTable(spark, DELTA_PATH):
            raise Exception("Delta table does not exist.")

        df = spark.read.format("delta").load(DELTA_PATH)

        print("\nTotal Delta records:", df.count())

        print("\nRecovered records:")

        recovered = (
            df.filter(df.id.isin([35, 38]))
            .orderBy("id")
        )

        recovered.show(truncate=False)

        recovered_ids = sorted(
            row["id"] for row in recovered.select("id").collect()
        )

        if recovered_ids != [35, 38]:
            raise Exception(
                f"Expected IDs [35, 38], found {recovered_ids}"
            )

        print("\nDELTA RECOVERY VERIFICATION SUCCESSFUL")

    finally:
        spark.stop()


if __name__ == "__main__":
    verify_delta()
