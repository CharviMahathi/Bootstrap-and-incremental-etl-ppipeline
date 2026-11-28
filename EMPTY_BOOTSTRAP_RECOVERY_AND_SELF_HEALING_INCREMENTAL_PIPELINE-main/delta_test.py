
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip

builder = (
    SparkSession.builder
    .appName("DeltaLakeTest")
    .master("local[*]")
    .config(
        "spark.sql.extensions",
        "io.delta.sql.DeltaSparkSessionExtension"
    )
    .config(
        "spark.sql.catalog.spark_catalog",
        "org.apache.spark.sql.delta.catalog.DeltaCatalog"
    )
)

spark = configure_spark_with_delta_pip(builder).getOrCreate()

print("Spark Version:", spark.version)

data = [
    (1, "R001", "Data A"),
    (2, "R002", "Data B"),
    (3, "R003", "Data C")
]

columns = ["id", "record_id", "data_value"]

df = spark.createDataFrame(data, columns)

# Save data in Delta format
delta_path = "data/delta_test"

df.write.format("delta").mode("overwrite").save(delta_path)

print("\nDATA SAVED TO DELTA LAKE!")

# Read data back
result = spark.read.format("delta").load(delta_path)

print("\nREADING DATA FROM DELTA LAKE:")
result.show()

print("Total records:", result.count())

spark.stop()

print("DELTA LAKE TEST SUCCESSFUL!")
