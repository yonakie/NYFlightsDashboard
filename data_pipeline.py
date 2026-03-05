import numpy as np
import pandas as pd
from scipy import stats
import importlib.util
from pathlib import Path


def load_base_tables():
    """Load nycflights13 tables used in HW2 analysis."""
    try:
        from nycflights13 import airlines, flights, planes, weather

        flights = flights.copy()
        airlines = airlines.copy()
        planes = planes.copy()
        weather = weather.copy()
    except ModuleNotFoundError:
        # nycflights13 may fail to import on newer Python due to pkg_resources deprecation.
        spec = importlib.util.find_spec("nycflights13")
        if spec is None or spec.origin is None:
            raise RuntimeError("nycflights13 package is required but not available.")

        pkg_dir = Path(spec.origin).parent
        data_dir = pkg_dir / "data"
        flights = pd.read_csv(data_dir / "flights.csv.zip")
        airlines = pd.read_csv(data_dir / "airlines.csv")
        planes = pd.read_csv(data_dir / "planes.csv")
        weather = pd.read_csv(data_dir / "weather.csv")

    flights["is_cancelled"] = flights["dep_time"].isna().astype(int)
    flights["time_of_day"] = pd.cut(
        flights["hour"],
        bins=[0, 6, 12, 18, 24],
        labels=["Early Morning", "Morning", "Afternoon", "Evening"],
        include_lowest=True,
    )
    return flights, airlines, planes, weather


def apply_global_filters(flights, origins, month_range, carriers, destination):
    df = flights.copy()

    if origins:
        df = df[df["origin"].isin(origins)]

    if month_range and len(month_range) == 2:
        df = df[df["month"].between(month_range[0], month_range[1])]

    if carriers:
        df = df[df["carrier"].isin(carriers)]

    if destination and destination != "ALL":
        df = df[df["dest"] == destination]

    return df


def kpis(df):
    return {
        "total_flights": int(len(df)),
        "cancel_rate": float(df["is_cancelled"].mean() * 100) if len(df) else 0.0,
        "carriers": int(df["carrier"].nunique()),
        "destinations": int(df["dest"].nunique()),
    }


def cancelled_by_month(df):
    out = (
        df.groupby("month", as_index=False)["is_cancelled"]
        .mean()
        .rename(columns={"is_cancelled": "cancel_prop"})
    )
    out["cancel_pct"] = out["cancel_prop"] * 100
    return out


def sfo_carrier_shares(df, airlines):
    sfo = (
        df.loc[df["dest"] == "SFO", ["carrier"]]
        .merge(airlines[["carrier", "name"]], on="carrier", how="left")
        .groupby(["carrier", "name"], as_index=False)
        .size()
        .rename(columns={"size": "n_flights"})
    )
    if len(sfo) == 0:
        sfo["percent"] = []
        return sfo
    sfo["percent"] = sfo["n_flights"] / sfo["n_flights"].sum() * 100
    return sfo.sort_values("n_flights", ascending=False)


def sfo_cancellation_by_month(df, airlines):
    sfo_stats = (
        df.loc[df["dest"] == "SFO", ["month", "carrier", "dep_time"]]
        .merge(airlines[["carrier", "name"]], on="carrier", how="left")
        .assign(is_cancelled=lambda d: d["dep_time"].isna().astype(int))
        .groupby(["month", "carrier", "name"], as_index=False)
        .agg(cancel_pct=("is_cancelled", "mean"), n_flights=("is_cancelled", "size"))
    )
    sfo_stats["cancel_pct"] = sfo_stats["cancel_pct"] * 100
    return sfo_stats.sort_values(["name", "month"])


def carrier_delay_ranking(df, airlines):
    joined = df.merge(airlines[["carrier", "name"]], on="carrier", how="left")
    ranking = (
        joined.groupby(["carrier", "name"], as_index=False)
        .agg(
            avg_arrival_delay=("arr_delay", "mean"),
            avg_departure_delay=("dep_delay", "mean"),
            num_flights=("flight", "count"),
        )
        .sort_values("avg_arrival_delay")
    )
    return ranking


def route_difficulty(df, min_flights=50):
    routes = (
        df.groupby(["origin", "dest"], as_index=False)
        .agg(
            avg_delay=("arr_delay", "mean"),
            avg_distance=("distance", "mean"),
            num_flights=("flight", "count"),
        )
    )
    return routes[routes["num_flights"] > min_flights]


def carrier_route_mix(df, airlines, min_flights=50):
    routes = route_difficulty(df, min_flights=min_flights)
    merged = (
        df.merge(
            routes[["origin", "dest", "avg_delay", "avg_distance"]],
            on=["origin", "dest"],
            how="left",
        )
        .merge(airlines, on="carrier", how="left")
        .dropna(subset=["avg_delay"])
    )

    return (
        merged.groupby("name", as_index=False)
        .agg(
            avg_route_delay=("avg_delay", "mean"),
            avg_route_distance=("avg_distance", "mean"),
            num_flights=("flight", "count"),
            avg_dep_delay=("dep_delay", "mean"),
        )
        .sort_values("avg_route_delay")
    )


def weather_join_summary(df, weather):
    fw = df.merge(weather, on=["year", "month", "day", "hour", "origin"], how="left")
    summary = {
        "rows_before": int(len(df)),
        "rows_after": int(len(fw)),
        "with_weather": int(fw["temp"].notna().sum()),
        "missing_weather": int(fw["temp"].isna().sum()),
    }
    return fw, summary


def weather_impacts(df, weather):
    fw, _ = weather_join_summary(df, weather)

    fw["has_precip"] = fw["precip"] > 0
    precip_impact = (
        fw.groupby("has_precip", as_index=False)
        .agg(dep_delay=("dep_delay", "mean"), arr_delay=("arr_delay", "mean"), flight=("flight", "count"))
    )

    fw["visibility_category"] = pd.cut(
        fw["visib"],
        bins=[0, 2, 5, 10, 15],
        labels=["Poor (0-2)", "Low (2-5)", "Fair (5-10)", "Excellent (10-15)"],
        include_lowest=True,
    )

    vis_impact = (
        fw.groupby("visibility_category", as_index=False)
        .agg(dep_delay=("dep_delay", "mean"), arr_delay=("arr_delay", "mean"), flight=("flight", "count"))
    )

    temp_bins = pd.cut(fw["temp"], bins=np.arange(-20, 121, 10))
    temp_impact = (
        fw.groupby(temp_bins, as_index=False)["dep_delay"].mean().dropna().rename(columns={"temp": "temp_bin"})
    )
    if "temp" in temp_impact.columns:
        temp_impact = temp_impact.rename(columns={"temp": "temp_bin"})

    wind_bins = pd.cut(fw["wind_speed"], bins=8)
    wind_impact = (
        fw.groupby(wind_bins, as_index=False)["dep_delay"].mean().dropna().rename(columns={"wind_speed": "wind_bin"})
    )
    if "wind_speed" in wind_impact.columns:
        wind_impact = wind_impact.rename(columns={"wind_speed": "wind_bin"})

    return fw, precip_impact, vis_impact, temp_impact, wind_impact


def simpson_data(df, airlines):
    overall = df.groupby("time_of_day", as_index=False)["dep_delay"].mean()

    carrier_time = (
        df.groupby(["carrier", "time_of_day"], as_index=False)["dep_delay"]
        .mean()
        .merge(airlines[["carrier", "name"]], on="carrier", how="left")
    )

    top_5 = df["carrier"].value_counts().head(5).index
    by_carrier = carrier_time[carrier_time["carrier"].isin(top_5)].copy()
    by_carrier["time_of_day"] = by_carrier["time_of_day"].astype(str)
    return overall, by_carrier


def delay_recovery(df):
    valid = df.dropna(subset=["dep_delay", "arr_delay", "air_time"]).copy()
    valid["delay_recovered"] = valid["dep_delay"] - valid["arr_delay"]
    valid["duration_category"] = pd.cut(
        valid["air_time"],
        bins=[0, 60, 120, 180, 360],
        labels=["Very Short (<1hr)", "Short (1-2hr)", "Medium (2-3hr)", "Long (3hr+)"],
    )
    summary = (
        valid.groupby("duration_category", as_index=False)
        .agg(
            dep_delay=("dep_delay", "mean"),
            arr_delay=("arr_delay", "mean"),
            delay_recovered=("delay_recovered", "mean"),
            air_time=("air_time", "mean"),
        )
        .round(2)
    )
    return valid, summary


def plane_age_metrics(df, planes):
    merged = df.merge(
        planes[["tailnum", "year"]].rename(columns={"year": "year_manufactured"}),
        on="tailnum",
        how="left",
    )
    merged["plane_age"] = merged["year"] - merged["year_manufactured"]
    clean = merged[(merged["plane_age"] >= 0) & (merged["plane_age"] <= 50)].copy()

    age_bins = pd.cut(clean["plane_age"], bins=[0, 5, 10, 15, 20, 50], include_lowest=True)
    delay_by_age = (
        clean.assign(age_bin=age_bins)
        .groupby("age_bin", as_index=False)
        .agg(avg_dep_delay=("dep_delay", "mean"), num_flights=("dep_delay", "count"))
    )

    corr = clean[["plane_age", "dep_delay"]].corr().iloc[0, 1] if len(clean) else np.nan
    return clean, delay_by_age, corr


def airport_comparison(df):
    stats_df = (
        df.groupby("origin")["dep_delay"]
        .agg(["mean", "std", "count"])
        .rename(columns={"mean": "dep_delay_mean", "std": "dep_delay_std", "count": "n"})
    )

    stats_df["se"] = stats_df["dep_delay_std"] / np.sqrt(stats_df["n"])
    stats_df["t_crit"] = stats_df["n"].apply(lambda n: stats.t.ppf(0.975, n - 1) if n > 1 else np.nan)
    stats_df["ci_lower"] = stats_df["dep_delay_mean"] - stats_df["t_crit"] * stats_df["se"]
    stats_df["ci_upper"] = stats_df["dep_delay_mean"] + stats_df["t_crit"] * stats_df["se"]

    perf = (
        df.assign(cancelled=df["dep_time"].isna().astype(int))
        .groupby("origin", as_index=False)
        .agg(
            avg_dep_delay=("dep_delay", "mean"),
            avg_arr_delay=("arr_delay", "mean"),
            cancel_rate=("cancelled", "mean"),
            num_flights=("flight", "count"),
        )
    )
    perf["cancel_rate"] = perf["cancel_rate"] * 100

    return stats_df.reset_index(), perf
