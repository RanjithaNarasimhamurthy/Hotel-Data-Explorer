from pyspark.sql import SparkSession
from pyspark.sql.functions import col, when, trim, lower, lit, expr
from pyspark.sql.types import IntegerType, DoubleType, StringType

# This code reads two raw CSVs and normalize key columns and write cleaned parquet outputs for each dataset which unions them into a single unified parquet with a consistent schema
spark = (SparkSession.builder
         .appName("CS236-Phase1-EDA-Clean-Merge")
         .getOrCreate())
#Input CSV paths
hb_path = "./data/hotel-booking.csv"
cr_path = "./data/customer-reservations.csv"
# load raw CSVs with header and schema inference 
hb = (spark.read.option("header", True).option("inferSchema", True).csv(hb_path))
cr = (spark.read.option("header", True).option("inferSchema", True).csv(cr_path))

print("\n=== Raw shapes ===")
print("hotel-booking rows:", hb.count(), "cols:", len(hb.columns))
print("customer-reservations rows:", cr.count(), "cols:", len(cr.columns))

print("\n=== hotel-booking schema ==="); hb.printSchema()
print("\n=== customer-reservations schema ==="); cr.printSchema()

def show_dist(df, colname):
    if colname in df.columns:
        print(f"\nTop values for {colname}:")
        df.groupBy(colname).count().orderBy(col("count").desc()).show(10, truncate=False)

for c in ["booking_status", "market_segment_type"]:
    show_dist(hb, c); show_dist(cr, c)

def show_numeric(df, colname):
    if colname in df.columns:
        print(f"\nDescribe {colname}:")
        df.select(colname).summary().show()

for c in ["avg_price_per_room", "lead_time", "stays_in_week_nights", "stays_in_weekend_nights"]:
    show_numeric(hb, c); show_numeric(cr, c)

month_expr = """
  CASE
    WHEN cast(arrival_month as int) IS NOT NULL THEN cast(arrival_month as int)
    ELSE CASE lower(arrival_month)
      WHEN 'january' THEN 1 WHEN 'jan' THEN 1
      WHEN 'february' THEN 2 WHEN 'feb' THEN 2
      WHEN 'march' THEN 3 WHEN 'mar' THEN 3
      WHEN 'april' THEN 4 WHEN 'apr' THEN 4
      WHEN 'may' THEN 5
      WHEN 'june' THEN 6 WHEN 'jun' THEN 6
      WHEN 'july' THEN 7 WHEN 'jul' THEN 7
      WHEN 'august' THEN 8 WHEN 'aug' THEN 8
      WHEN 'september' THEN 9 WHEN 'sep' THEN 9 WHEN 'sept' THEN 9
      WHEN 'october' THEN 10 WHEN 'oct' THEN 10
      WHEN 'november' THEN 11 WHEN 'nov' THEN 11
      WHEN 'december' THEN 12 WHEN 'dec' THEN 12
      ELSE NULL
    END
  END
"""
# Normalizing the booking status  
def normalize_booking_status(df):
    if "booking_status" in df.columns and df.schema["booking_status"].simpleString().startswith("int"):
        return df.withColumn("booking_status_int", col("booking_status").cast(IntegerType()))
    return (df
        .withColumn("booking_status_str", lower(trim(col("booking_status").cast(StringType()))))
        .withColumn("booking_status_int",
            when(col("booking_status_str").isin("canceled","cancelled","1","true"), 1)
            .when(col("booking_status_str").isin("not_canceled","not-canceled","0","false"), 0)
            .otherwise(when(col("booking_status_str").like("%cancel%"), 1).otherwise(0)))
        .drop("booking_status_str"))
# Normalize the market segment 
def normalize_market_segment(df):
    return (df.withColumn("market_segment_type",
            when(lower(col("market_segment_type")).isin("ta","travel agents"), lit("TA"))
            .when(lower(col("market_segment_type")).isin("to","tour operators"), lit("TO"))
            .otherwise(col("market_segment_type"))))

# Clean 2015–2016
hb_clean = (hb
    .transform(normalize_booking_status)
    .transform(normalize_market_segment)
    .withColumn("arrival_month_num", expr(month_expr))
    .withColumn("arrival_day_of_month",
        when(col("arrival_date_day_of_month").isNotNull(),
             col("arrival_date_day_of_month").cast(IntegerType()))
        .otherwise(lit(None).cast(IntegerType())))
    .withColumn("booking_id", lit(None).cast(StringType()))
    .withColumn("source", lit("hotel-booking-2015-2016")))

for c in ["avg_price_per_room","lead_time","stays_in_week_nights","stays_in_weekend_nights","arrival_year"]:
    if c in hb_clean.columns:
        hb_clean = hb_clean.withColumn(c, col(c).cast(DoubleType() if c=="avg_price_per_room" else IntegerType()))
# Selecting the aligned columns and explicit types.
hb_clean = hb_clean.select(
    col("booking_id"),
    (col("hotel") if "hotel" in hb_clean.columns else lit(None).cast(StringType())).alias("hotel"),
    (col("country") if "country" in hb_clean.columns else lit(None).cast(StringType())).alias("country"),
    col("arrival_year").cast(IntegerType()).alias("arrival_year"),
    col("arrival_month_num").cast(IntegerType()).alias("arrival_month_num"),
    col("arrival_day_of_month").cast(IntegerType()).alias("arrival_day_of_month"),
    col("stays_in_weekend_nights").cast(IntegerType()).alias("stays_in_weekend_nights"),
    col("stays_in_week_nights").cast(IntegerType()).alias("stays_in_week_nights"),
    col("lead_time").cast(IntegerType()).alias("lead_time"),
    col("market_segment_type"),
    col("avg_price_per_room").cast(DoubleType()).alias("avg_price_per_room"),
    col("booking_status_int").cast(IntegerType()).alias("booking_status_int"),
    col("source")
)

# Clean 2017–2018
cr_clean = (cr
    .transform(normalize_booking_status)
    .transform(normalize_market_segment)
    .withColumn("arrival_month_num", expr(month_expr))
    .withColumn("arrival_day_of_month", col("arrival_date").cast(IntegerType()))
    .withColumnRenamed("Booking_ID", "booking_id")
    .withColumn("hotel", lit(None).cast(StringType()))
    .withColumn("country", lit(None).cast(StringType()))
    .withColumn("source", lit("customer-reservations-2017-2018")))

for c in ["avg_price_per_room","lead_time","stays_in_week_nights","stays_in_weekend_nights","arrival_year"]:
    if c in cr_clean.columns:
        cr_clean = cr_clean.withColumn(c, col(c).cast(DoubleType() if c=="avg_price_per_room" else IntegerType()))

# Align columns names 
cr_clean = cr_clean.select(
    "booking_id","hotel","country",
    col("arrival_year").cast(IntegerType()).alias("arrival_year"),
    col("arrival_month_num").cast(IntegerType()).alias("arrival_month_num"),
    col("arrival_day_of_month").cast(IntegerType()).alias("arrival_day_of_month"),
    col("stays_in_weekend_nights").cast(IntegerType()).alias("stays_in_weekend_nights"),
    col("stays_in_week_nights").cast(IntegerType()).alias("stays_in_week_nights"),
    col("lead_time").cast(IntegerType()).alias("lead_time"),
    "market_segment_type",
    col("avg_price_per_room").cast(DoubleType()).alias("avg_price_per_room"),
    col("booking_status_int").cast(IntegerType()).alias("booking_status_int"),
    "source"
)

print("\n=== Cleaned sample rows (hb) ==="); hb_clean.show(5, truncate=False)
print("\n=== Cleaned sample rows (cr) ==="); cr_clean.show(5, truncate=False)

# Write cleaned parts to parquet
hb_out = "./data/clean_hotel_booking.parquet"
cr_out = "./data/clean_customer_reservations.parquet"
hb_clean.write.mode("overwrite").parquet(hb_out)
cr_clean.write.mode("overwrite").parquet(cr_out)
print(f"Wrote: {hb_out}")
print(f"Wrote: {cr_out}")

unified = hb_clean.unionByName(cr_clean)
# If make_date is not available, comment out next line
unified = unified.withColumn("year_month", expr("make_date(arrival_year, coalesce(arrival_month_num,1), 1)"))

unified_out = "./data/unified_reservations.parquet"
unified.write.mode("overwrite").parquet(unified_out)
print(f"Wrote: {unified_out}")
print("Unified rows:", unified.count())

spark.stop()
