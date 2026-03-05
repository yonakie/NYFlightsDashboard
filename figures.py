import numpy as np
import plotly.express as px
import plotly.graph_objects as go


THEME = {
    "template": "plotly_white",
    "colorway": ["#0B3C5D", "#328CC1", "#D9B310", "#1D2731", "#C06C84", "#6C5B7B"],
}


def _apply_theme(fig, title):
    fig.update_layout(
        template=THEME["template"],
        colorway=THEME["colorway"],
        title=title,
        margin=dict(l=40, r=20, t=70, b=40),
    )
    return fig


def fig_cancelled_by_month(df):
    fig = px.bar(df, x="month", y="cancel_pct", text="cancel_pct")
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_yaxes(title="Cancellation Rate (%)")
    return _apply_theme(fig, "Cancelled Flights by Month")


def fig_sfo_shares(df):
    fig = px.bar(df, x="n_flights", y="name", orientation="h", text="percent")
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_yaxes(title="Carrier")
    fig.update_xaxes(title="Flights")
    return _apply_theme(fig, "NYC -> SFO Flights by Carrier")


def fig_sfo_cancel(df):
    fig = px.line(
        df,
        x="month",
        y="cancel_pct",
        color="name",
        markers=True,
        facet_col="name",
        facet_col_wrap=3,
    )
    fig.update_yaxes(title="Cancellation Rate (%)")
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    return _apply_theme(fig, "Monthly Cancellation Rate to SFO by Carrier")


def fig_carrier_ranking(df):
    ranked = df.sort_values("avg_arrival_delay", ascending=False)
    fig = px.bar(ranked, x="avg_arrival_delay", y="name", orientation="h", color="avg_arrival_delay")
    fig.update_xaxes(title="Average Arrival Delay (min)")
    return _apply_theme(fig, "Naive Carrier Ranking (Arrival Delay)")


def fig_route_difficulty(df):
    fig = px.histogram(df, x="avg_delay", nbins=40)
    fig.update_xaxes(title="Route Average Arrival Delay (min)")
    return _apply_theme(fig, "Distribution of Route Difficulty")


def fig_route_mix(df):
    fig = px.scatter(
        df,
        x="avg_route_distance",
        y="avg_route_delay",
        size="num_flights",
        color="avg_dep_delay",
        hover_name="name",
    )
    fig.update_xaxes(title="Average Route Distance")
    fig.update_yaxes(title="Average Route Delay")
    return _apply_theme(fig, "Carrier Route Mix and Route Difficulty")


def fig_precip(df):
    plot_df = df.copy()
    plot_df["has_precip"] = plot_df["has_precip"].map({False: "No Precip", True: "Precip"})
    fig = px.bar(plot_df, x="has_precip", y="dep_delay", color="has_precip")
    fig.update_yaxes(title="Average Departure Delay (min)")
    return _apply_theme(fig, "Delay With vs Without Precipitation")


def fig_visibility(df):
    fig = px.bar(df, x="visibility_category", y="dep_delay")
    fig.update_yaxes(title="Average Departure Delay (min)")
    fig.update_xaxes(title="Visibility Category")
    return _apply_theme(fig, "Delay by Visibility Category")


def fig_temp(df):
    temp_df = df.copy()
    label_col = temp_df.columns[0]
    temp_df["bin_label"] = temp_df[label_col].astype(str)
    fig = px.line(temp_df, x="bin_label", y="dep_delay", markers=True)
    fig.update_xaxes(title="Temperature Bin")
    fig.update_yaxes(title="Average Departure Delay (min)")
    return _apply_theme(fig, "Delay by Temperature Bin")


def fig_wind(df):
    wind_df = df.copy()
    label_col = wind_df.columns[0]
    wind_df["bin_label"] = wind_df[label_col].astype(str)
    fig = px.line(wind_df, x="bin_label", y="dep_delay", markers=True)
    fig.update_xaxes(title="Wind Speed Bin")
    fig.update_yaxes(title="Average Departure Delay (min)")
    return _apply_theme(fig, "Delay by Wind Speed Bin")


def fig_simpson_overall(df):
    fig = px.bar(df, x="time_of_day", y="dep_delay")
    fig.update_yaxes(title="Average Departure Delay (min)")
    return _apply_theme(fig, "Overall Delay by Time of Day")


def fig_simpson_carrier(df):
    fig = px.bar(df, x="time_of_day", y="dep_delay", color="name", barmode="group")
    fig.update_yaxes(title="Average Departure Delay (min)")
    return _apply_theme(fig, "By Carrier: Delay by Time of Day")


def fig_dep_arr(valid_df):
    sample = valid_df[["dep_delay", "arr_delay"]].dropna()
    if len(sample) > 50000:
        sample = sample.sample(50000, random_state=42)

    fig = px.scatter(sample, x="dep_delay", y="arr_delay", opacity=0.25)
    min_val = float(np.nanmin([sample["dep_delay"].min(), sample["arr_delay"].min()]))
    max_val = float(np.nanmax([sample["dep_delay"].max(), sample["arr_delay"].max()]))
    fig.add_shape(type="line", x0=min_val, y0=min_val, x1=max_val, y1=max_val, line=dict(dash="dash"))
    fig.update_xaxes(title="Departure Delay")
    fig.update_yaxes(title="Arrival Delay")
    return _apply_theme(fig, "Departure vs Arrival Delay")


def fig_delay_recovery(summary_df):
    fig = px.bar(summary_df, x="duration_category", y="delay_recovered")
    fig.update_yaxes(title="Average Delay Recovered (min)")
    fig.update_xaxes(title="Flight Duration")
    return _apply_theme(fig, "Delay Recovered by Flight Duration")


def fig_plane_age_dist(clean_df):
    fig = px.histogram(clean_df, x="plane_age", nbins=30)
    fig.update_xaxes(title="Plane Age (years)")
    return _apply_theme(fig, "Distribution of Aircraft Age")


def fig_plane_age_delay(clean_df):
    sample = clean_df[["plane_age", "dep_delay"]].dropna()
    if len(sample) > 50000:
        sample = sample.sample(50000, random_state=42)
    fig = px.scatter(sample, x="plane_age", y="dep_delay", trendline="ols", opacity=0.2)
    fig.update_xaxes(title="Plane Age (years)")
    fig.update_yaxes(title="Departure Delay (min)")
    return _apply_theme(fig, "Aircraft Age vs Departure Delay")


def fig_airport_ci(stats_df):
    fig = go.Figure()
    for _, row in stats_df.iterrows():
        fig.add_trace(
            go.Scatter(
                x=[row["dep_delay_mean"]],
                y=[row["origin"]],
                mode="markers",
                marker=dict(size=11),
                error_x=dict(
                    type="data",
                    symmetric=False,
                    array=[row["ci_upper"] - row["dep_delay_mean"]],
                    arrayminus=[row["dep_delay_mean"] - row["ci_lower"]],
                    thickness=2,
                    width=0,
                ),
                name=row["origin"],
            )
        )
    fig.update_layout(
        template=THEME["template"],
        colorway=THEME["colorway"],
        title="Average Departure Delay by Airport (95% CI)",
        showlegend=False,
        margin=dict(l=40, r=20, t=70, b=40),
        xaxis_title="Departure Delay (min)",
        yaxis_title="Airport",
    )
    return fig
