from pyspark.sql import SparkSession
from pyspark.sql.functions import sum as spark_sum

spark = SparkSession.builder.appName("Quanton-Custom-Image-Example").getOrCreate()

df = spark.createDataFrame([("alice", 10), ("bob", 20), ("carol", 30)], ["name", "value"])
total = df.agg(spark_sum("value")).collect()[0][0]
assert total == 60, f"Expected 60, got {total}"
print(f"Custom image job PASSED: sum = {total}")

spark.stop()
