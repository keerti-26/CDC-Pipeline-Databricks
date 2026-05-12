# Databricks notebook source
# MAGIC %sql
# MAGIC Create schema if not exists workspace.portfolio_cdc;
# MAGIC Create volume if not exists workspace.portfolio_cdc.cdc_files;

# COMMAND ----------

dbutils.fs.mkdirs("/Volumes/workspace/portfolio_cdc/cdc_files")

# COMMAND ----------

from pyspark.sql import functions as F

# Number of CDC events
num_records = 100000

cities = [
    "Boston", "New York", "Chicago", "Seattle",
    "Austin", "San Francisco", "Dallas", "Miami"
]

operations = ["I", "U", "D"]

# Generate base dataframe
df = spark.range(1, num_records + 1)

# Create CDC-style events
cdc_df = (
    df.withColumn("customer_id", F.col("id"))
      .withColumn(
          "op",
          F.when(F.rand() < 0.7, "I")
           .when(F.rand() < 0.9, "U")
           .otherwise("D")
      )
      .withColumn("name", F.concat(F.lit("Customer_"), F.col("id")))
      .withColumn(
          "email",
          F.concat(F.lit("customer_"), F.col("id"), F.lit("@gmail.com"))
      )
      .withColumn(
          "city",
          F.array(
              *[F.lit(x) for x in cities]
          )[F.floor(F.rand() * len(cities)).cast("int")]
      )
      .withColumn(
          "updated_at",
          F.current_timestamp()
      )
      .drop("id")
)

display(cdc_df.limit(10))

# COMMAND ----------

output_path = "/Volumes/workspace/portfolio_cdc/cdc_files/input/cdc_json"

cdc_df.write.mode("overwrite").json(output_path)

# COMMAND ----------

bronze_df = spark.read.json(output_path).withColumn("ingestion_ts", F.current_timestamp()).withColumn("updated_at", F.to_timestamp("updated_at"))

display(bronze_df)

# COMMAND ----------

bronze_df.write.format("delta").mode("overwrite").saveAsTable("cdc_demo_bronze_customers")



# COMMAND ----------

# MAGIC %sql
# MAGIC Select * from cdc_demo_bronze_customers
# MAGIC limit 10;

# COMMAND ----------

# MAGIC %sql
# MAGIC Create database if not exists portfolio_cdc;
# MAGIC Create or Replace Table portfolio_cdc.silver_customers(
# MAGIC     customer_id BigInt,
# MAGIC     name String,
# MAGIC     email String,
# MAGIC     city String,
# MAGIC     updated_at Timestamp,
# MAGIC     is_deleted Boolean
# MAGIC )
# MAGIC Using Delta;

# COMMAND ----------

# MAGIC %sql
# MAGIC Merge into portfolio_cdc.silver_customers as target
# MAGIC Using(
# MAGIC     Select *
# MAGIC     from cdc_demo_bronze_customers
# MAGIC ) as source
# MAGIC on target.customer_id = source.customer_id
# MAGIC When Matched and source.op='D' then
# MAGIC  Update set
# MAGIC   target.is_deleted=True,
# MAGIC   target.updated_at = source.updated_at
# MAGIC When Matched and source.op='U' then
# MAGIC   Update set
# MAGIC    target.name = source.name,
# MAGIC    target.email = source.email,
# MAGIC    target.city = source.city,
# MAGIC    target.updated_at = source.updated_at,
# MAGIC    target.is_deleted=False
# MAGIC When not Matched and source.op in ('I', 'U') Then
# MAGIC Insert (
# MAGIC     customer_id,
# MAGIC     name,
# MAGIC     email,
# MAGIC     city,
# MAGIC     updated_at,
# MAGIC     is_deleted
# MAGIC )
# MAGIC values(
# MAGIC     source.customer_id,
# MAGIC     source.name,
# MAGIC     source.email,
# MAGIC     source.city,
# MAGIC     source.updated_at,
# MAGIC     False
# MAGIC );

# COMMAND ----------

# MAGIC %sql
# MAGIC select * from portfolio_cdc.silver_customers limit 10;

# COMMAND ----------

# MAGIC %sql
# MAGIC Create or replace table portfolio_cdc.gold_customers_by_city as
# MAGIC Select city, count(*) as number_of_customers
# MAGIC from portfolio_cdc.silver_customers
# MAGIC where is_deleted=false
# MAGIC group by city;

# COMMAND ----------

# MAGIC %sql
# MAGIC Select * from portfolio_cdc.gold_customers_by_city
