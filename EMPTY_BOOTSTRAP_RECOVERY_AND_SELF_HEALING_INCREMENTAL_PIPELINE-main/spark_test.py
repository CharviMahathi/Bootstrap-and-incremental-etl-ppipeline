
import os
import sys

# Tell Spark to use the Python inside our active virtual environment
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("SelfHealingPipeline")
    .master("local[*]")
    .config("spark.pyspark.python", sys.executable)
    .config("spark.pyspark.driver.python", sys.executable)
    .getOrCreate()
)

print("Spark Version:", spark.version)
print("Python Executable:", sys.executable)

data = [
    (1, "R001", "Data A"),
    (2, "R002", "Data B"),
    (3, "R003", "Data C")
]

columns = ["id", "record_id", "data_value"]

df = spark.createDataFrame(data, columns)

print("Spark DataFrame:")
df.show()

spark.stop()

print("SPARK TEST SUCCESSFUL!")
