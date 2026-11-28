
import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.types import (
    StructType,
    StructField,
    IntegerType,
    StringType
)

from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Allow separate Delta storage for isolated testing

DELTA_PATH = os.environ.get(
    "DELTA_PATH",
    str(PROJECT_ROOT / "data" / "delta_table")
)

HADOOP_HOME = os.environ.get(
    "HADOOP_HOME",
    r"C:\Users\yashi\Downloads\hadoop-3.4.2-windows-x64"
)

os.environ["HADOOP_HOME"] = HADOOP_HOME

hadoop_bin = str(Path(HADOOP_HOME) / "bin")

if hadoop_bin not in os.environ.get("PATH", ""):
    os.environ["PATH"] = (
        os.environ.get("PATH", "") +
        os.pathsep + hadoop_bin
    )

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable


# --------------------------------------------------
# CREATE SPARK SESSION
# --------------------------------------------------

def create_spark_session():

    builder = (
        SparkSession.builder
        .appName("SelfHealingIncrementalPipeline")
        .master("local[*]")
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
        .config("spark.pyspark.python", sys.executable)
        .config("spark.pyspark.driver.python", sys.executable)
    )

    return configure_spark_with_delta_pip(
        builder
    ).getOrCreate()


# --------------------------------------------------
# PROCESS AND STORE RECORDS IN DELTA LAKE
# --------------------------------------------------

def write_to_delta(records):

    if not records:
        print("No records received for Delta Lake.")
        return 0

    spark = create_spark_session()

    try:

        schema = StructType([
            StructField("id", IntegerType(), False),
            StructField("record_id", StringType(), False),
            StructField("data_value", StringType(), True)
        ])

        df = spark.createDataFrame(
            records,
            schema=schema
        )

        print("\nSPARK PROCESSING STARTED")

        print("Delta storage location:", DELTA_PATH)

        df.show()

        # INSERT ONLY RECORDS WHOSE IDs DO NOT EXIST

        if DeltaTable.isDeltaTable(spark, DELTA_PATH):

            delta_table = DeltaTable.forPath(
                spark,
                DELTA_PATH
            )

            delta_table.alias("target").merge(
                df.alias("source"),
                "target.id = source.id"
            ).whenNotMatchedInsertAll().execute()

            print("Existing Delta table updated.")

        else:

            Path(DELTA_PATH).parent.mkdir(
                parents=True,
                exist_ok=True
            )

            df.write.format("delta").save(DELTA_PATH)

            print("New Delta table created.")

        # VERIFY ALL INCOMING RECORD IDS

        print("\nVERIFYING DELTA RECORDS...")

        incoming_ids = [record[0] for record in records]

        delta_df = (
            spark.read
            .format("delta")
            .load(DELTA_PATH)
        )

        stored_ids = {
            row["id"]
            for row in (
                delta_df
                .filter(delta_df.id.isin(incoming_ids))
                .select("id")
                .collect()
            )
        }

        missing_ids = set(incoming_ids) - stored_ids

        if missing_ids:

            raise Exception(
                f"Delta verification failed. Missing IDs: {missing_ids}"
            )

        print("Incoming records:", len(records))
        print("Verified record IDs:", len(stored_ids))
        print("DELTA STORAGE AND VERIFICATION SUCCESSFUL")

        return len(records)

    finally:

        spark.stop()
