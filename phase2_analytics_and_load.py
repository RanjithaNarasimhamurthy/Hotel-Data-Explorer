# phase2_analytics_and_load.py
import os
from pyspark.sql import SparkSession, functions as F

BASE = os.path.dirname(os.path.abspath(__file__))
UNIFIED = os.path.join(BASE, "data", "unified_reservations.parquet")
OUTDIR = os.path.join(BASE, "phase2_outputs", "analytics")

JDBC_URL = "jdbc:postgresql://localhost:5433/hotel_db"
DB_USER = "cs236"
DB_PASS = "cs236pw"
DB_PROPS = {
    "user": DB_USER,
    "password": DB_PASS,
    "driver": "org.postgresql.Driver",
}

spark = (
    SparkSession.builder
    .appName("CS236-Phase2-Analytics-and-Load")
    .config("spark.jars.packages", "org.postgresql:postgresql:42.7.3")
    .getOrCreate()
)
spark.conf.set("spark.sql.session.timeZone", "UTC")
spark.sparkContext.setLogLevel("WARN")

df = spark.read.parquet(UNIFIED)

total_nights = (F.col("stays_in_week_nights") + F.col("stays_in_weekend_nights")).cast("int")
df = df.withColumn("total_nights", total_nights)
df = df.withColumn("revenue_proxy", F.col("avg_price_per_room").cast("double") * F.col("total_nights"))
df = df.withColumn("ym", F.date_format(F.col("year_month"), "yyyy-MM"))

# A) Cancellation rate by month
cancel_by_month = (
    df.groupBy("ym")
      .agg(F.avg(F.col("booking_status_int").cast("double")).alias("cancel_rate"),
           F.count("*").alias("n_bookings"))
      .orderBy("ym")
)

# B) Monthly averages (price & nights)
monthly_avgs = (
    df.groupBy("ym")
      .agg(F.avg("avg_price_per_room").alias("avg_price"),
           F.avg("total_nights").alias("avg_nights"),
           F.count("*").alias("n_bookings"))
      .orderBy("ym")
)

# C) Monthly bookings by market segment
by_segment = (
    df.groupBy("ym", "market_segment_type")
      .agg(F.count("*").alias("n_bookings"))
      .orderBy("ym", F.desc("n_bookings"))
)

# D) Seasonality by revenue (ADR * nights)
revenue_by_month = (
    df.groupBy("ym")
      .agg(F.sum("revenue_proxy").alias("total_revenue_proxy"),
           F.count("*").alias("n_bookings"))
      .orderBy(F.desc("total_revenue_proxy"))
)
winner_month = revenue_by_month.limit(1)

# Write CSVs for deliverables/screenshots
os.makedirs(OUTDIR, exist_ok=True)
(cancel_by_month.coalesce(1).write.mode("overwrite").option("header", True)
 .csv(os.path.join(OUTDIR, "cancel_by_month")))
(monthly_avgs.coalesce(1).write.mode("overwrite").option("header", True)
 .csv(os.path.join(OUTDIR, "monthly_avgs")))
(by_segment.coalesce(1).write.mode("overwrite").option("header", True)
 .csv(os.path.join(OUTDIR, "bookings_by_segment")))
(revenue_by_month.coalesce(1).write.mode("overwrite").option("header", True)
 .csv(os.path.join(OUTDIR, "revenue_by_month")))
(winner_month.coalesce(1).write.mode("overwrite").option("header", True)
 .csv(os.path.join(OUTDIR, "seasonality_winner")))
print("Wrote CSVs under:", OUTDIR)

# Load base & analytics tables into Postgres
clean_hb = spark.read.parquet(os.path.join(BASE, "data", "clean_hotel_booking.parquet"))
clean_cr = spark.read.parquet(os.path.join(BASE, "data", "clean_customer_reservations.parquet"))

(clean_hb.write.mode("overwrite").jdbc(JDBC_URL, "clean_hotel_booking", properties=DB_PROPS))
(clean_cr.write.mode("overwrite").jdbc(JDBC_URL, "clean_customer_reservations", properties=DB_PROPS))
(df.write.mode("overwrite").jdbc(JDBC_URL, "unified_reservations", properties=DB_PROPS))

(cancel_by_month.write.mode("overwrite").jdbc(JDBC_URL, "an_cancel_rate_by_month", properties=DB_PROPS))
(monthly_avgs.write.mode("overwrite").jdbc(JDBC_URL, "an_monthly_avgs", properties=DB_PROPS))
(by_segment.write.mode("overwrite").jdbc(JDBC_URL, "an_bookings_by_segment", properties=DB_PROPS))
(revenue_by_month.write.mode("overwrite").jdbc(JDBC_URL, "an_revenue_by_month", properties=DB_PROPS))
(winner_month.write.mode("overwrite").jdbc(JDBC_URL, "an_seasonality_winner", properties=DB_PROPS))

print("Loaded tables into Postgres.")
spark.stop()

