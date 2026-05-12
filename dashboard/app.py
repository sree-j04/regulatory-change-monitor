"""
Regulatory Change Monitor — Dash Dashboard
Provides a visual interface for:
  - Regulatory update feed
  - Compliance gap heatmap
  - Control coverage metrics
  - Severity distribution
"""

import json
import os
from datetime import datetime, timedelta

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, dcc, html
from dotenv import load_dotenv
from sqlalchemy import func

from src.models.database import (
    ComplianceGap, Control, ControlMapping, GapStatus,
    RegulatoryUpdate, Severity, SessionLocal, init_db,
)

load_dotenv()
init_db()

# ── App Init ─────────────────────────────────────────────────────────────────

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.CYBORG, dbc.icons.BOOTSTRAP],
    title="Regulatory Change Monitor",
    suppress_callback_exceptions=True,
)


# ── Color Palette ─────────────────────────────────────────────────────────────
COLORS = {
    "bg":       "#0d1117",
    "card":     "#161b22",
    "border":   "#30363d",
    "accent":   "#238636",
    "warning":  "#d29922",
    "danger":   "#da3633",
    "info":     "#388bfd",
    "text":     "#e6edf3",
    "muted":    "#8b949e",
    "Critical": "#da3633",
    "High":     "#d29922",
    "Medium":   "#388bfd",
    "Low":      "#238636",
}

SEVERITY_ORDER = ["Critical", "High", "Medium", "Low"]


# ── Data Fetchers ─────────────────────────────────────────────────────────────

def get_summary_stats() -> dict:
    db = SessionLocal()
    try:
        total_regs  = db.query(RegulatoryUpdate).count()
        open_gaps   = db.query(ComplianceGap).filter_by(status=GapStatus.OPEN).count()
        critical    = db.query(ComplianceGap).filter_by(severity=Severity.CRITICAL, status=GapStatus.OPEN).count()
        total_ctrl  = db.query(Control).filter_by(is_active=True).count()
        mapped_ctrl = (
            db.query(func.count(func.distinct(ControlMapping.control_id)))
            .scalar()
        )
        coverage_pct = round((mapped_ctrl / total_ctrl * 100) if total_ctrl else 0, 1)
        return {
            "total_regulations": total_regs,
            "open_gaps":         open_gaps,
            "critical_gaps":     critical,
            "control_coverage":  coverage_pct,
        }
    finally:
        db.close()


def get_regulations_df() -> pd.DataFrame:
    db = SessionLocal()
    try:
        rows = db.query(RegulatoryUpdate).order_by(RegulatoryUpdate.scraped_at.desc()).all()
        data = []
        for r in rows:
            impact = {}
            if r.ai_impact:
                try:
                    impact = json.loads(r.ai_impact)
                except Exception:
                    pass
            data.append({
                "id":              r.id,
                "Source":          r.source,
                "Title":           r.title[:80] + ("…" if len(r.title) > 80 else ""),
                "Type":            r.regulation_type,
                "Status":          r.status.value if r.status else "",
                "Published":       r.published_date.strftime("%Y-%m-%d") if r.published_date else "N/A",
                "Impact":          impact.get("impact_level", "Medium"),
                "AI Summary":      r.ai_summary or r.summary or "",
                "Gaps":            len(r.compliance_gaps),
                "URL":             r.source_url or "",
            })
        return pd.DataFrame(data) if data else pd.DataFrame()
    finally:
        db.close()


def get_gaps_df() -> pd.DataFrame:
    db = SessionLocal()
    try:
        rows = (
            db.query(ComplianceGap)
            .order_by(ComplianceGap.identified_at.desc())
            .all()
        )
        data = []
        for g in rows:
            data.append({
                "id":          g.id,
                "Control":     g.control.control_id if g.control else "N/A",
                "Control Name":g.control.name if g.control else "Unmapped",
                "Regulation":  g.regulation.title[:60] + "…" if g.regulation and len(g.regulation.title) > 60 else (g.regulation.title if g.regulation else "N/A"),
                "Source":      g.regulation.source if g.regulation else "N/A",
                "Severity":    g.severity.value if g.severity else "Medium",
                "Status":      g.status.value if g.status else "Open",
                "Gap":         g.gap_description,
                "Remediation": g.remediation_rec or "",
                "Identified":  g.identified_at.strftime("%Y-%m-%d") if g.identified_at else "N/A",
            })
        return pd.DataFrame(data) if data else pd.DataFrame()
    finally:
        db.close()


# ── Chart Builders ─────────────────────────────────────────────────────────────

def build_severity_donut(gaps_df: pd.DataFrame) -> go.Figure:
    if gaps_df.empty:
        fig = go.Figure()
        fig.add_annotation(text="No gaps found", x=0.5, y=0.5, showarrow=False,
                           font=dict(color=COLORS["muted"], size=14))
    else:
        counts = gaps_df[gaps_df["Status"] == "Open"]["Severity"].value_counts().reindex(SEVERITY_ORDER, fill_value=0)
        fig = go.Figure(go.Pie(
            labels      = counts.index.tolist(),
            values      = counts.values.tolist(),
            hole        = 0.65,
            marker_colors = [COLORS.get(s, "#888") for s in counts.index],
            textfont    = dict(size=13, color=COLORS["text"]),
        ))
    fig.update_layout(
        paper_bgcolor = "rgba(0,0,0,0)",
        plot_bgcolor  = "rgba(0,0,0,0)",
        font_color    = COLORS["text"],
        margin        = dict(t=10, b=10, l=10, r=10),
        showlegend    = True,
        legend        = dict(font=dict(color=COLORS["text"])),
    )
    return fig


def build_source_bar(regs_df: pd.DataFrame) -> go.Figure:
    if regs_df.empty:
        fig = go.Figure()
        fig.add_annotation(text="No data yet", x=0.5, y=0.5, showarrow=False,
                           font=dict(color=COLORS["muted"], size=14))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        return fig

    src = regs_df["Source"].value_counts().reset_index()
    src.columns = ["Source", "Count"]
    fig = px.bar(
        src, x="Count", y="Source", orientation="h",
        color="Count", color_continuous_scale=["#238636", "#388bfd", "#d29922", "#da3633"],
    )
    fig.update_layout(
        paper_bgcolor  = "rgba(0,0,0,0)",
        plot_bgcolor   = "rgba(0,0,0,0)",
        font_color     = COLORS["text"],
        margin         = dict(t=10, b=10, l=10, r=10),
        coloraxis_showscale = False,
        xaxis = dict(gridcolor=COLORS["border"]),
        yaxis = dict(gridcolor="rgba(0,0,0,0)"),
    )
    return fig


def build_gap_heatmap(gaps_df: pd.DataFrame) -> go.Figure:
    if gaps_df.empty or "Control" not in gaps_df.columns:
        fig = go.Figure()
        fig.add_annotation(text="No gaps to display", x=0.5, y=0.5, showarrow=False,
                           font=dict(color=COLORS["muted"], size=14))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        return fig

    sev_num = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}
    open_gaps = gaps_df[gaps_df["Status"] == "Open"].copy()
    if open_gaps.empty:
        fig = go.Figure()
        fig.add_annotation(text="All gaps resolved ✓", x=0.5, y=0.5, showarrow=False,
                           font=dict(color=COLORS["accent"], size=16))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        return fig

    open_gaps["sev_num"] = open_gaps["Severity"].map(sev_num).fillna(2)
    pivot = open_gaps.pivot_table(index="Control", columns="Source", values="sev_num",
                                   aggfunc="max", fill_value=0)
    fig = go.Figure(go.Heatmap(
        z             = pivot.values,
        x             = pivot.columns.tolist(),
        y             = pivot.index.tolist(),
        colorscale    = [[0, "#161b22"], [0.25, "#238636"], [0.5, "#388bfd"],
                         [0.75, "#d29922"], [1.0, "#da3633"]],
        showscale     = False,
        hovertemplate = "Control: %{y}<br>Source: %{x}<br>Max Severity: %{z}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor = "rgba(0,0,0,0)",
        plot_bgcolor  = "rgba(0,0,0,0)",
        font_color    = COLORS["text"],
        margin        = dict(t=10, b=60, l=90, r=10),
        xaxis         = dict(tickangle=-30),
    )
    return fig


# ── KPI Card ──────────────────────────────────────────────────────────────────

def kpi_card(title: str, value, icon: str, color: str) -> dbc.Card:
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.I(className=f"bi {icon} fs-3", style={"color": color}),
                html.Div([
                    html.H3(str(value), className="mb-0 fw-bold", style={"color": color}),
                    html.Small(title, style={"color": COLORS["muted"]}),
                ], className="ms-3"),
            ], className="d-flex align-items-center"),
        ]),
        style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}"},
        className="h-100",
    )


# ── Layout ────────────────────────────────────────────────────────────────────

app.layout = dbc.Container([
    # Header
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H2("⚖ Regulatory Change Monitor", className="mb-0 fw-bold",
                        style={"color": COLORS["text"]}),
                html.Small("Financial Services Compliance Intelligence Platform",
                           style={"color": COLORS["muted"]}),
            ], className="py-3"),
        ], width=8),
        dbc.Col([
            dbc.Button(
                [html.I(className="bi bi-arrow-clockwise me-2"), "Refresh Data"],
                id="refresh-btn", color="success", outline=True, className="mt-3 float-end",
            ),
        ], width=4),
    ], className="border-bottom mb-4", style={"borderColor": COLORS["border"] + " !important"}),

    # Refresh trigger
    dcc.Interval(id="auto-refresh", interval=60 * 1000, n_intervals=0),  # 60s auto
    dcc.Store(id="data-store"),

    # KPI Row
    dbc.Row(id="kpi-row", className="mb-4 g-3"),

    # Charts Row
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Open Gaps by Severity", style={"color": COLORS["text"]}),
                dbc.CardBody(dcc.Graph(id="severity-donut", config={"displayModeBar": False})),
            ], style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}"}),
        ], md=4),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Regulations by Source", style={"color": COLORS["text"]}),
                dbc.CardBody(dcc.Graph(id="source-bar", config={"displayModeBar": False})),
            ], style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}"}),
        ], md=4),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Gap Heatmap: Control × Source", style={"color": COLORS["text"]}),
                dbc.CardBody(dcc.Graph(id="gap-heatmap", config={"displayModeBar": False})),
            ], style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}"}),
        ], md=4),
    ], className="mb-4 g-3"),

    # Tabs
    dbc.Tabs([
        dbc.Tab(label="Regulatory Updates", tab_id="tab-regs"),
        dbc.Tab(label="Compliance Gaps", tab_id="tab-gaps"),
    ], id="main-tabs", active_tab="tab-regs", className="mb-3"),

    html.Div(id="tab-content"),

    # Detail Modal
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle(id="modal-title")),
        dbc.ModalBody(id="modal-body"),
        dbc.ModalFooter(dbc.Button("Close", id="modal-close", className="ms-auto")),
    ], id="detail-modal", size="xl", scrollable=True),

    html.Hr(style={"borderColor": COLORS["border"]}),
    html.Small(
        "Powered by Anthropic Claude · Data sourced from Federal Reserve, SEC, OCC, FDIC, CFPB, FinCEN, CFTC",
        style={"color": COLORS["muted"]},
    ),
], fluid=True, style={"background": COLORS["bg"], "minHeight": "100vh", "color": COLORS["text"]})


# ── Callbacks ─────────────────────────────────────────────────────────────────

@app.callback(
    Output("data-store", "data"),
    [Input("refresh-btn", "n_clicks"), Input("auto-refresh", "n_intervals")],
)
def refresh_data(n_clicks, n_intervals):
    stats   = get_summary_stats()
    regs_df = get_regulations_df()
    gaps_df = get_gaps_df()
    return {
        "stats":   stats,
        "regs":    regs_df.to_json(orient="records") if not regs_df.empty else "[]",
        "gaps":    gaps_df.to_json(orient="records") if not gaps_df.empty else "[]",
        "updated": datetime.utcnow().isoformat(),
    }


@app.callback(
    Output("kpi-row", "children"),
    Input("data-store", "data"),
)
def update_kpis(data):
    if not data:
        return []
    s = data["stats"]
    return [
        dbc.Col(kpi_card("Total Regulations",   s["total_regulations"], "bi-file-earmark-text", COLORS["info"]),    md=3),
        dbc.Col(kpi_card("Open Gaps",           s["open_gaps"],          "bi-exclamation-triangle", COLORS["warning"]), md=3),
        dbc.Col(kpi_card("Critical Gaps",       s["critical_gaps"],      "bi-shield-x",         COLORS["danger"]), md=3),
        dbc.Col(kpi_card("Control Coverage",    f"{s['control_coverage']}%", "bi-shield-check", COLORS["accent"]), md=3),
    ]


@app.callback(
    [Output("severity-donut", "figure"),
     Output("source-bar", "figure"),
     Output("gap-heatmap", "figure")],
    Input("data-store", "data"),
)
def update_charts(data):
    if not data:
        empty = go.Figure()
        return empty, empty, empty
    regs_df = pd.read_json(data["regs"], orient="records") if data["regs"] != "[]" else pd.DataFrame()
    gaps_df = pd.read_json(data["gaps"], orient="records") if data["gaps"] != "[]" else pd.DataFrame()
    return build_severity_donut(gaps_df), build_source_bar(regs_df), build_gap_heatmap(gaps_df)


@app.callback(
    Output("tab-content", "children"),
    [Input("main-tabs", "active_tab"), Input("data-store", "data")],
)
def render_tab(active_tab, data):
    if not data:
        return html.P("Loading…", style={"color": COLORS["muted"]})

    if active_tab == "tab-regs":
        regs = pd.read_json(data["regs"], orient="records") if data["regs"] != "[]" else pd.DataFrame()
        if regs.empty:
            return html.P("No regulatory updates yet. Run the pipeline to fetch data.",
                          style={"color": COLORS["muted"]})
        rows = []
        for _, r in regs.iterrows():
            sev_color = COLORS.get(r.get("Impact", "Medium"), COLORS["info"])
            rows.append(
                dbc.Card([
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                html.Span(r["Source"], className="badge me-2",
                                          style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}"}),
                                html.Span(r["Type"], className="badge me-2 text-muted",
                                          style={"background": "transparent", "border": f"1px solid {COLORS['border']}"}),
                                html.Span(r.get("Impact", "Medium"), className="badge",
                                          style={"background": sev_color}),
                            ], width=12, className="mb-2"),
                            dbc.Col([
                                html.H6(r["Title"], className="mb-1", style={"color": COLORS["text"]}),
                                html.Small(r.get("AI Summary", "")[:200], style={"color": COLORS["muted"]}),
                            ], md=9),
                            dbc.Col([
                                html.Small(f"Published: {r['Published']}", className="d-block text-muted"),
                                html.Small(f"Gaps: {r.get('Gaps', 0)}", className="d-block",
                                           style={"color": COLORS["danger"] if r.get("Gaps", 0) > 0 else COLORS["accent"]}),
                                dbc.Button("Details", id={"type": "reg-btn", "index": r["id"]},
                                           size="sm", color="secondary", outline=True, className="mt-1"),
                            ], md=3, className="text-end"),
                        ]),
                    ])
                ], style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}"}, className="mb-2")
            )
        return html.Div(rows)

    elif active_tab == "tab-gaps":
        gaps = pd.read_json(data["gaps"], orient="records") if data["gaps"] != "[]" else pd.DataFrame()
        if gaps.empty:
            return html.P("No compliance gaps identified yet.",
                          style={"color": COLORS["accent"]})
        rows = []
        for _, g in gaps.iterrows():
            sev_color = COLORS.get(g.get("Severity", "Medium"), COLORS["info"])
            status_color = COLORS["accent"] if g.get("Status") == "Remediated" else COLORS["warning"]
            rows.append(
                dbc.Card([
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                html.Span(g["Control"], className="badge me-2",
                                          style={"background": COLORS["info"]}),
                                html.Span(g["Severity"], className="badge me-2",
                                          style={"background": sev_color}),
                                html.Span(g["Status"], className="badge",
                                          style={"background": status_color}),
                            ], width=12, className="mb-2"),
                            dbc.Col([
                                html.H6(g["Control Name"], className="mb-1", style={"color": COLORS["text"]}),
                                html.Small(f"Regulation: {g['Regulation']}", className="d-block text-muted"),
                                html.P(g["Gap"][:200], className="mt-2 mb-1", style={"color": COLORS["text"], "fontSize": "0.85rem"}),
                                html.Small(f"Remediation: {g['Remediation'][:150]}", style={"color": COLORS["warning"]}),
                            ], md=9),
                            dbc.Col([
                                html.Small(f"Identified: {g['Identified']}", className="d-block text-muted"),
                                html.Small(f"Source: {g['Source']}", className="d-block text-muted"),
                            ], md=3, className="text-end"),
                        ]),
                    ])
                ], style={"background": COLORS["card"], "border": f"1px solid {sev_color}"}, className="mb-2")
            )
        return html.Div(rows)


@app.callback(
    [Output("detail-modal", "is_open"),
     Output("modal-title", "children"),
     Output("modal-body", "children")],
    [Input({"type": "reg-btn", "index": dash.ALL}, "n_clicks"),
     Input("modal-close", "n_clicks")],
    [State("detail-modal", "is_open"), State("data-store", "data")],
    prevent_initial_call=True,
)
def toggle_modal(reg_clicks, close_click, is_open, data):
    ctx = dash.callback_context
    if not ctx.triggered:
        return False, "", ""
    trigger = ctx.triggered[0]["prop_id"]
    if "modal-close" in trigger:
        return False, "", ""
    if not any(reg_clicks):
        return False, "", ""

    # Find which button was clicked
    import json as _json
    triggered_id = _json.loads(trigger.split(".")[0])
    reg_id = triggered_id.get("index")

    db = SessionLocal()
    try:
        reg = db.query(RegulatoryUpdate).filter_by(id=reg_id).first()
        if not reg:
            return True, "Not found", "Record not found."

        impact = {}
        if reg.ai_impact:
            try:
                impact = _json.loads(reg.ai_impact)
            except Exception:
                pass

        body = [
            dbc.Row([
                dbc.Col([
                    html.Strong("Source: "), html.Span(reg.source),
                    html.Br(),
                    html.Strong("Type: "), html.Span(reg.regulation_type),
                    html.Br(),
                    html.Strong("Published: "), html.Span(str(reg.published_date)[:10] if reg.published_date else "N/A"),
                ], md=6),
                dbc.Col([
                    html.Strong("Impact Level: "),
                    html.Span(impact.get("impact_level", "N/A"),
                              style={"color": COLORS.get(impact.get("impact_level", ""), COLORS["info"])}),
                    html.Br(),
                    html.Strong("Effort: "), html.Span(impact.get("estimated_effort", "N/A")),
                ], md=6),
            ], className="mb-3"),
            html.Hr(),
            html.H6("AI Summary"),
            html.P(reg.ai_summary or "No summary available."),
            html.H6("Impact Rationale"),
            html.P(impact.get("impact_rationale", "N/A")),
            html.H6("Risk Areas"),
            html.Ul([html.Li(a) for a in impact.get("primary_risk_areas", [])]),
            html.H6("Recommended Actions"),
            html.Ul([html.Li(a) for a in impact.get("recommended_actions", [])]),
            html.H6("Compliance Gaps"),
        ]
        if reg.compliance_gaps:
            for g in reg.compliance_gaps:
                body.append(
                    dbc.Alert([
                        html.Strong(f"[{g.severity.value}] "), g.gap_description,
                        html.Br(),
                        html.Em(f"Remediation: {g.remediation_rec or 'N/A'}"),
                    ], color="danger" if g.severity.value == "Critical" else "warning", className="mb-2")
                )
        else:
            body.append(html.P("No gaps identified.", style={"color": COLORS["accent"]}))

        if reg.source_url:
            body.append(html.A("View Original Source →", href=reg.source_url, target="_blank", className="btn btn-outline-info btn-sm"))

        return True, reg.title, body
    finally:
        db.close()


# ── Entry Point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.getenv("DASHBOARD_PORT", 8050))
    app.run(debug=os.getenv("DEBUG", "false").lower() == "true", port=port)