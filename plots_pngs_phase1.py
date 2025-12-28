import argparse, os
from pyspark.sql import SparkSession, functions as F
import matplotlib.pyplot as plt

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unified_path", default="data/unified_reservations.parquet")
    ap.add_argument("--out_dir", default="data/plots_pngs")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    spark = (SparkSession.builder
             .appName("Phase1-Plots")
             .master("local[*]")
             .getOrCreate())
    spark.conf.set("spark.sql.session.timeZone", "UTC")

    df = spark.read.parquet(args.unified_path)

    # -----------------------------
    # 1) ADR histogram (uses avg_price_per_room)
    # -----------------------------
    if "avg_price_per_room" in df.columns:
        qs = df.approxQuantile("avg_price_per_room",
                               [0.0, 0.25, 0.5, 0.75, 0.95, 1.0], 0.01)
        edges = sorted(set([float(x) for x in qs if x is not None]))
        if len(edges) < 2:
            edges = [0.0, 1.0]

        adr_col = F.col("avg_price_per_room")
        chain = None
        labels = []
        for i in range(len(edges) - 1):
            a, b = edges[i], edges[i+1]
            cond = (adr_col >= F.lit(a)) & (adr_col < F.lit(b))
            label = f"[{a:.2f},{b:.2f})"
            labels.append(label)
            chain = F.when(cond, F.lit(label)) if chain is None else chain.when(cond, F.lit(label))
        last_label = f"[{edges[-1]:.2f},∞)"
        labels.append(last_label)
        chain = chain.otherwise(F.lit(last_label))

        hist_df = df.select(chain.alias("adr_bin")).groupBy("adr_bin").count()
        # bring down as a dict for ordered plotting
        counts_map = {row["adr_bin"]: row["count"] for row in hist_df.collect()}
        ordered_counts = [counts_map.get(lbl, 0) for lbl in labels]

        plt.figure()
        plt.bar(labels, ordered_counts)
        plt.xticks(rotation=45, ha="right")
        plt.title("Average Daily Rate Histogram (quantile bins)")
        plt.xlabel("avg_price_per_room bin")
        plt.ylabel("Count")
        plt.tight_layout()
        adr_png = os.path.join(args.out_dir, "adr_hist.png")
        plt.savefig(adr_png, dpi=160)
        plt.close()
        print(f"Wrote: {adr_png}")
    else:
        print("Column 'avg_price_per_room' not found; skipping ADR histogram.")

    # -----------------------------------------
    # 2) Cancellation rate by arrival year-month
    # -----------------------------------------
    if "year_month" in df.columns and "booking_status_int" in df.columns:
        ym = (df.withColumn("ym", F.date_format(F.col("year_month"), "yyyy-MM"))
                .groupBy("ym")
                .agg(F.count("*").alias("n"),
                     F.avg(F.col("booking_status_int").cast("double")).alias("cancel_rate"))
                .orderBy("ym"))

        rows = ym.collect()
        x = [r["ym"] for r in rows]
        y = [r["cancel_rate"] for r in rows]

        plt.figure()
        plt.plot(x, y)
        plt.xticks(rotation=45, ha="right")
        plt.title("Cancellation rate by arrival year-month")
        plt.xlabel("Year-Month")
        plt.ylabel("Cancel rate (0–1)")
        plt.tight_layout()
        cr_png = os.path.join(args.out_dir, "cancel_rate_by_month.png")
        plt.savefig(cr_png, dpi=160)
        plt.close()
        print(f"Wrote: {cr_png}")
    else:
        print("Required columns not found; skipping monthly cancel rate plot.")

    spark.stop()

if __name__ == "__main__":
    main()
