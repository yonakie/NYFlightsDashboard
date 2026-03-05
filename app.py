import os

from dash import Dash, Input, Output, dcc, html, dash_table

from data_pipeline import (
    airport_comparison,
    apply_global_filters,
    cancelled_by_month,
    carrier_delay_ranking,
    carrier_route_mix,
    delay_recovery,
    kpis,
    load_base_tables,
    plane_age_metrics,
    route_difficulty,
    sfo_cancellation_by_month,
    sfo_carrier_shares,
    simpson_data,
    weather_impacts,
    weather_join_summary,
)
from figures import (
    fig_airport_ci,
    fig_cancelled_by_month,
    fig_carrier_ranking,
    fig_delay_recovery,
    fig_dep_arr,
    fig_plane_age_delay,
    fig_plane_age_dist,
    fig_precip,
    fig_route_difficulty,
    fig_route_mix,
    fig_sfo_cancel,
    fig_sfo_shares,
    fig_simpson_carrier,
    fig_simpson_overall,
    fig_temp,
    fig_visibility,
    fig_wind,
)


flights, airlines, planes, weather = load_base_tables()

origin_options = [{"label": x, "value": x} for x in sorted(flights["origin"].dropna().unique())]
carrier_options = [{"label": x, "value": x} for x in sorted(flights["carrier"].dropna().unique())]
dest_values = sorted(flights["dest"].dropna().unique())
dest_options = [{"label": "All Destinations", "value": "ALL"}] + [
    {"label": x, "value": x} for x in dest_values
]

app = Dash(__name__)
app.title = "HW2 Interactive Dashboard"
server = app.server

app.layout = html.Div(
    className="page",
    children=[
        html.Div(
            className="hero",
            children=[
                html.H1("NYC Flights 2013: Interactive Causality Dashboard"),
                html.P(
                    "From HW2 notebook to an explorable dashboard. "
                    "Use filters to inspect confounding, selection bias, and operational tradeoffs."
                ),
            ],
        ),
        html.Div(
            className="controls-panel",
            children=[
                html.Div(
                    className="control-item",
                    children=[
                        html.Label("Origin Airports"),
                        dcc.Dropdown(
                            id="origin-filter",
                            options=origin_options,
                            value=[o["value"] for o in origin_options],
                            multi=True,
                        ),
                    ],
                ),
                html.Div(
                    className="control-item",
                    children=[
                        html.Label("Carriers"),
                        dcc.Dropdown(
                            id="carrier-filter",
                            options=carrier_options,
                            value=[],
                            multi=True,
                            placeholder="All carriers",
                        ),
                    ],
                ),
                html.Div(
                    className="control-item",
                    children=[
                        html.Label("Destination Focus"),
                        dcc.Dropdown(
                            id="dest-filter",
                            options=dest_options,
                            value="ALL",
                            multi=False,
                        ),
                    ],
                ),
                html.Div(
                    className="control-item",
                    children=[
                        html.Label("Month Range"),
                        dcc.RangeSlider(
                            id="month-filter",
                            min=1,
                            max=12,
                            value=[1, 12],
                            marks={i: str(i) for i in range(1, 13)},
                            step=1,
                            allowCross=False,
                        ),
                    ],
                ),
            ],
        ),
        html.Div(
            className="kpi-row",
            children=[
                html.Div([html.H3(id="kpi-total"), html.P("Total Flights")], className="kpi-card"),
                html.Div([html.H3(id="kpi-cancel"), html.P("Cancellation Rate")], className="kpi-card"),
                html.Div([html.H3(id="kpi-carriers"), html.P("Active Carriers")], className="kpi-card"),
                html.Div([html.H3(id="kpi-dest"), html.P("Destinations")], className="kpi-card"),
            ],
        ),
        html.Div(id="join-summary", className="callout"),
        dcc.Tabs(
            id="tabs",
            value="tab-cancel",
            children=[
                dcc.Tab(
                    label="Cancellations & SFO",
                    value="tab-cancel",
                    children=[
                        html.Div(className="grid2", children=[dcc.Graph(id="fig-cancel-month"), dcc.Graph(id="fig-sfo-share")]),
                        dcc.Graph(id="fig-sfo-cancel"),
                    ],
                ),
                dcc.Tab(
                    label="Carriers & Confounding",
                    value="tab-carrier",
                    children=[
                        html.Div(className="grid2", children=[dcc.Graph(id="fig-carrier-rank"), dcc.Graph(id="fig-route-hist")]),
                        dcc.Graph(id="fig-route-mix"),
                        dash_table.DataTable(
                            id="table-route-mix",
                            page_size=10,
                            style_table={"overflowX": "auto"},
                            style_cell={"textAlign": "left", "minWidth": "120px"},
                        ),
                    ],
                ),
                dcc.Tab(
                    label="Weather & Simpson",
                    value="tab-weather",
                    children=[
                        html.Div(className="grid2", children=[dcc.Graph(id="fig-precip"), dcc.Graph(id="fig-vis")]),
                        html.Div(className="grid2", children=[dcc.Graph(id="fig-temp"), dcc.Graph(id="fig-wind")]),
                        html.Div(className="grid2", children=[dcc.Graph(id="fig-simpson-overall"), dcc.Graph(id="fig-simpson-carrier")]),
                        html.Div(className="grid2", children=[dcc.Graph(id="fig-dep-arr"), dcc.Graph(id="fig-delay-rec")]),
                    ],
                ),
                dcc.Tab(
                    label="Plane Age & Airports",
                    value="tab-plane",
                    children=[
                        html.Div(className="grid2", children=[dcc.Graph(id="fig-plane-dist"), dcc.Graph(id="fig-plane-delay")]),
                        dcc.Graph(id="fig-airport-ci"),
                        dash_table.DataTable(
                            id="table-airport",
                            page_size=10,
                            style_table={"overflowX": "auto"},
                            style_cell={"textAlign": "left", "minWidth": "120px"},
                        ),
                    ],
                ),
                dcc.Tab(
                    label="Finance Challenge (Optional)",
                    value="tab-finance",
                    children=[
                        html.Div(
                            className="callout",
                            children=(
                                "Finance challenge section is reserved in this app structure. "
                                "If you want, I can add the full risk-return and yield-curve interactive pages next."
                            ),
                        )
                    ],
                ),
            ],
        ),
    ],
)


@app.callback(
    Output("kpi-total", "children"),
    Output("kpi-cancel", "children"),
    Output("kpi-carriers", "children"),
    Output("kpi-dest", "children"),
    Output("join-summary", "children"),
    Output("fig-cancel-month", "figure"),
    Output("fig-sfo-share", "figure"),
    Output("fig-sfo-cancel", "figure"),
    Output("fig-carrier-rank", "figure"),
    Output("fig-route-hist", "figure"),
    Output("fig-route-mix", "figure"),
    Output("table-route-mix", "data"),
    Output("table-route-mix", "columns"),
    Output("fig-precip", "figure"),
    Output("fig-vis", "figure"),
    Output("fig-temp", "figure"),
    Output("fig-wind", "figure"),
    Output("fig-simpson-overall", "figure"),
    Output("fig-simpson-carrier", "figure"),
    Output("fig-dep-arr", "figure"),
    Output("fig-delay-rec", "figure"),
    Output("fig-plane-dist", "figure"),
    Output("fig-plane-delay", "figure"),
    Output("fig-airport-ci", "figure"),
    Output("table-airport", "data"),
    Output("table-airport", "columns"),
    Input("origin-filter", "value"),
    Input("month-filter", "value"),
    Input("carrier-filter", "value"),
    Input("dest-filter", "value"),
)
def update_dashboard(origins, month_range, carriers, destination):
    filtered = apply_global_filters(
        flights=flights,
        origins=origins,
        month_range=month_range,
        carriers=carriers,
        destination=destination,
    )

    kpi_vals = kpis(filtered)

    fw, join_meta = weather_join_summary(filtered, weather)
    join_text = (
        f"Weather Join Diagnostics -> rows before: {join_meta['rows_before']:,}, "
        f"rows after: {join_meta['rows_after']:,}, with weather: {join_meta['with_weather']:,}, "
        f"missing weather: {join_meta['missing_weather']:,}"
    )

    cancel_df = cancelled_by_month(filtered)
    sfo_share_df = sfo_carrier_shares(filtered, airlines)
    sfo_cancel_df = sfo_cancellation_by_month(filtered, airlines)
    carrier_df = carrier_delay_ranking(filtered, airlines)

    route_df = route_difficulty(filtered, min_flights=50)
    route_mix_df = carrier_route_mix(filtered, airlines, min_flights=50)

    _, precip_df, vis_df, temp_df, wind_df = weather_impacts(filtered, weather)
    simpson_overall_df, simpson_carrier_df = simpson_data(filtered, airlines)
    valid_df, recovery_df = delay_recovery(filtered)
    plane_clean, _, _ = plane_age_metrics(filtered, planes)
    airport_ci_df, airport_perf_df = airport_comparison(filtered)

    route_mix_cols = [{"name": c, "id": c} for c in route_mix_df.columns]
    airport_cols = [{"name": c, "id": c} for c in airport_perf_df.columns]

    return (
        f"{kpi_vals['total_flights']:,}",
        f"{kpi_vals['cancel_rate']:.2f}%",
        f"{kpi_vals['carriers']}",
        f"{kpi_vals['destinations']}",
        join_text,
        fig_cancelled_by_month(cancel_df),
        fig_sfo_shares(sfo_share_df),
        fig_sfo_cancel(sfo_cancel_df),
        fig_carrier_ranking(carrier_df),
        fig_route_difficulty(route_df),
        fig_route_mix(route_mix_df),
        route_mix_df.round(3).to_dict("records"),
        route_mix_cols,
        fig_precip(precip_df),
        fig_visibility(vis_df),
        fig_temp(temp_df),
        fig_wind(wind_df),
        fig_simpson_overall(simpson_overall_df),
        fig_simpson_carrier(simpson_carrier_df),
        fig_dep_arr(valid_df),
        fig_delay_recovery(recovery_df),
        fig_plane_age_dist(plane_clean),
        fig_plane_age_delay(plane_clean),
        fig_airport_ci(airport_ci_df),
        airport_perf_df.round(3).to_dict("records"),
        airport_cols,
    )


if __name__ == "__main__":
    app.run(
        debug=False,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8080")),
    )
