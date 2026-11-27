"""Reproduce assignment analyses from CSV-formatted data/*.txt files.
Run from the repository root: python output/assignment_analysis.py
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "output"
customers = pd.read_csv(DATA / "customers.txt", parse_dates=["signup_date"])
rentals = pd.read_csv(DATA / "rentals.txt", parse_dates=["start_date", "end_date"])
payments = pd.read_csv(DATA / "payments.txt", parse_dates=["payment_date"])

# Part A1 / B1: outer-combine month keys so payment-only months are retained.
r_month = rentals.dropna(subset=["start_date"]).assign(month=lambda x: x.start_date.dt.strftime("%Y-%m")).groupby("month").size().rename("new_rentals")
p_month = payments[payments.status.str.strip().str.lower().eq("success")].dropna(subset=["payment_date"]).assign(month=lambda x: x.payment_date.dt.strftime("%Y-%m")).groupby("month").amount.sum().rename("successful_revenue")
monthly = pd.concat([r_month, p_month], axis=1).fillna(0).astype(int).sort_index().rename_axis("month").reset_index()
monthly.to_csv(OUT / "monthly_results.csv", index=False)
print("MONTHLY RESULTS\n", monthly.to_string(index=False))

# Part A2: all signups in denominator; no-rental customers do not qualify.
joined = customers[["customer_id", "signup_date"]].merge(rentals, on="customer_id", how="left")
joined["cohort_month"] = joined.signup_date.dt.strftime("%Y-%m")
joined["within_window_closed"] = joined.status.str.strip().str.lower().eq("closed") & joined.end_date.notna() & (joined.end_date <= joined.signup_date + pd.DateOffset(months=3))
cohort = joined.groupby(["customer_id", "cohort_month"], as_index=False).agg(has_rental=("rental_id", lambda s: s.notna().any()), all_qualify=("within_window_closed", "all"))
cohort["qualifies"] = cohort.has_rental & cohort.all_qualify
cohort_results = cohort.groupby("cohort_month").qualifies.agg(customers="size", qualifying_customers="sum").reset_index()
cohort_results["pct_closed_all_within_3_months"] = (100 * cohort_results.qualifying_customers / cohort_results.customers).round(2)
cohort_results.to_csv(OUT / "cohort_results.csv", index=False)
print("\nCOHORT RESULTS\n", cohort_results.to_string(index=False))

# Part A3: payment rates count transactions; duration uses closed rentals only.
pr = payments.merge(rentals[["rental_id", "customer_id"]], on="rental_id", how="left").merge(customers[["customer_id", "channel"]], on="customer_id", how="left")
pr["success"] = pr.status.str.strip().str.lower().eq("success")
channel_pay = pr.groupby("channel").success.agg(total_payments="size", successful_payments="sum", success_rate="mean").reset_index()
channel_pay["success_rate_pct"] = (100 * channel_pay.pop("success_rate")).round(2)
closed = rentals[rentals.status.str.strip().str.lower().eq("closed") & rentals.start_date.notna() & rentals.end_date.notna()].merge(customers[["customer_id", "channel"]], on="customer_id")
closed["duration_days"] = (closed.end_date - closed.start_date).dt.days
duration = closed.groupby("channel").duration_days.mean().round(2).rename("avg_completed_rental_days").reset_index()
channel_results = channel_pay.merge(duration, on="channel").sort_values("success_rate_pct", ascending=False)
channel_results.to_csv(OUT / "channel_results.csv", index=False)
print("\nCHANNEL RESULTS\n", channel_results.to_string(index=False))

# Part B: requested payment data-quality checks; counts are affected rows.
duplicates = payments[payments.payment_id.duplicated(keep=False)].sort_values("payment_id")
payment_rental = payments.merge(rentals[["rental_id", "monthly_rent"]], on="rental_id", how="left", indicator=True)
invalid_rental = payment_rental[payment_rental._merge.eq("left_only")].drop(columns="_merge")
amount_mismatch = payment_rental[payment_rental._merge.eq("both") & payment_rental.amount.ne(payment_rental.monthly_rent)].drop(columns="_merge")
quality = pd.DataFrame({"issue": ["duplicate payment_id rows", "amount differs from monthly_rent", "rental_id absent from rentals"], "affected_rows": [len(duplicates), len(amount_mismatch), len(invalid_rental)]})
quality.to_csv(OUT / "payment_quality.csv", index=False)
print("\nQUALITY COUNTS\n", quality.to_string(index=False))
for label, frame in [("DUPLICATES", duplicates), ("AMOUNT MISMATCHES", amount_mismatch), ("UNKNOWN RENTALS", invalid_rental)]:
    print(f"\n{label} EXAMPLES (up to 5)\n", frame.head(5).to_string(index=False) if len(frame) else "No examples (0 rows).")
