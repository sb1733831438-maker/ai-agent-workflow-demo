"""Visualization with Plotly - generates interactive HTML report."""
import os
import plotly.graph_objects as go
from plotly.subplots import make_subplots

COLORS = {"time": "#4472C4", "conflict": "#ED7D31", "opportunity": "#70AD47"}


def plot_coverage_per_window(all_results, save_path=None):
    windows = [r["window"] + 1 for r in all_results]
    executed = [r["executed"] for r in all_results]
    cumulative = [r["cumulative"] for r in all_results]
    coverage = [r["coverage"] for r in all_results]
    mechanisms = [r.get("mechanism", "time") for r in all_results]
    bar_colors = [COLORS.get(m, "#999") for m in mechanisms]

    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=("Tasks per Window", "Cumulative Completion", "Coverage %")
    )
    fig.add_trace(go.Bar(
        x=windows, y=executed, marker_color=bar_colors,
        text=executed, textposition="outside", name="Executed"
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=windows, y=cumulative, mode="lines+markers",
        line=dict(color="#4472C4", width=3), marker=dict(size=10), name="Cumulative"
    ), row=1, col=2)
    fig.add_trace(go.Scatter(
        x=windows, y=coverage, mode="lines+markers",
        line=dict(color="#70AD47", width=3), marker=dict(size=10), name="Coverage"
    ), row=1, col=3)
    fig.add_hline(y=100, line_dash="dash", line_color="gray", opacity=0.5, row=1, col=3)

    fig.update_layout(
        title="HRP-BWOA Rolling Window Planning Results",
        height=400, width=1100, showlegend=False
    )
    for c in [1, 2, 3]:
        fig.update_xaxes(title_text="Rolling Window", row=1, col=c)
    fig.update_yaxes(title_text="Tasks Executed", row=1, col=1)
    fig.update_yaxes(title_text="Cumulative Completed", row=1, col=2)
    fig.update_yaxes(title_text="Coverage (%)", row=1, col=3)
    return fig


def plot_algorithm_comparison(results_dict, save_path=None):
    algs = list(results_dict.keys())
    tasks = [results_dict[a]["tasks"] for a in algs]
    times = [results_dict[a]["time"] for a in algs]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(
        name="Tasks Completed", x=algs, y=tasks,
        marker_color="#4472C4", text=tasks, textposition="outside"
    ), secondary_y=False)
    fig.add_trace(go.Bar(
        name="Runtime (s)", x=algs, y=times,
        marker_color="#ED7D31",
        text=[round(t, 1) for t in times], textposition="outside"
    ), secondary_y=True)

    fig.update_layout(
        title="Algorithm Comparison",
        height=450, width=700,
        legend=dict(x=0.01, y=0.99)
    )
    fig.update_yaxes(title_text="Tasks Completed", secondary_y=False)
    fig.update_yaxes(title_text="Runtime (s)", secondary_y=True)
    return fig


def generate_html_report(all_results, comparison, total_targets,
                         total_runtime, save_path="report.html"):
    fig1 = plot_coverage_per_window(all_results)
    fig2 = plot_algorithm_comparison(comparison)

    rows_html = ""
    for r in all_results:
        rows_html += (
            "<tr>"
            + "<td>" + str(r["window"] + 1) + "</td>"
            + "<td>" + str(r["executed"]) + "</td>"
            + "<td>" + str(r["cumulative"]) + "</td>"
            + "<td>" + str(round(r["coverage"], 1)) + "%</td>"
            + "<td>" + str(r["mechanism"]) + "</td>"
            + "</tr>\n"
        )

    comp_rows = ""
    for name, data in comparison.items():
        cov = data["tasks"] / total_targets * 100
        comp_rows += (
            "<tr><td>" + str(name) + "</td>"
            + "<td>" + str(data["tasks"]) + "</td>"
            + "<td>" + str(round(cov, 1)) + "%</td>"
            + "<td>" + str(round(data["time"], 1)) + "s</td></tr>\n"
        )

    coverage_pct = all_results[-1]["coverage"] if all_results else 0

    css = (
        "body{font-family:'Segoe UI',Arial,sans-serif;max-width:1200px;"
        "margin:0 auto;padding:20px;background:#f5f5f5}"
        ".card{background:#fff;border-radius:8px;padding:20px;margin:20px 0;"
        "box-shadow:0 2px 8px rgba(0,0,0,.1)}"
        "h1{color:#1a1a2e;border-bottom:3px solid #4472C4;padding-bottom:10px}"
        "h2{color:#333}"
        ".metrics{display:flex;gap:20px;flex-wrap:wrap}"
        ".metric{background:linear-gradient(135deg,#4472C4,#2b4a8e);color:#fff;"
        "padding:20px;border-radius:8px;min-width:150px;text-align:center}"
        ".metric.green{background:linear-gradient(135deg,#70AD47,#4a8a2e)}"
        ".metric.orange{background:linear-gradient(135deg,#ED7D31,#b85a1a)}"
        ".metric .value{font-size:36px;font-weight:bold}"
        ".metric .label{font-size:14px;opacity:.9;margin-top:5px}"
        "table{border-collapse:collapse;width:100%}"
        "th,td{padding:10px 15px;text-align:left;border-bottom:1px solid #ddd}"
        "th{background:#4472C4;color:#fff}"
        "tr:hover{background:#f0f4ff}"
    )

    html = (
        "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n"
        "<meta charset=\"UTF-8\">\n"
        "<title>HRP-BWOA Simulation Report</title>\n"
        "<script src=\"https://cdn.plot.ly/plotly-latest.min.js\"></script>\n"
        "<style>" + css + "</style>\n"
        "</head>\n<body>\n"
        "<h1>HRP-BWOA: Mega-constellation Situational Awareness<br>"
        "<small>Multi-constraint Task Planning Simulation Report</small></h1>\n"
        "\n<div class=\"metrics\">\n"
        "  <div class=\"metric green\">\n"
        "    <div class=\"value\">" + str(round(coverage_pct)) + "%</div>\n"
        "    <div class=\"label\">Coverage Rate</div>\n"
        "  </div>\n"
        "  <div class=\"metric\">\n"
        "    <div class=\"value\">" + str(len(all_results)) + "</div>\n"
        "    <div class=\"label\">Rolling Windows</div>\n"
        "  </div>\n"
        "  <div class=\"metric orange\">\n"
        "    <div class=\"value\">" + str(round(total_runtime, 1)) + "s</div>\n"
        "    <div class=\"label\">Total Runtime</div>\n"
        "  </div>\n"
        "  <div class=\"metric\">\n"
        "    <div class=\"value\">" + str(total_targets) + "</div>\n"
        "    <div class=\"label\">Target Satellites</div>\n"
        "  </div>\n"
        "</div>\n"
        "\n<div class=\"card\">\n"
        "  <h2>1. Rolling Window Planning Results</h2>\n"
        "  <div id=\"chart1\"></div>\n"
        "  <br>\n"
        "  <table>\n"
        "    <tr><th>Window</th><th>Executed</th><th>Cumulative</th>"
        "<th>Coverage</th><th>Best Mechanism</th></tr>\n"
        "    " + rows_html + "\n"
        "  </table>\n"
        "</div>\n"
        "\n<div class=\"card\">\n"
        "  <h2>2. Algorithm Comparison</h2>\n"
        "  <div id=\"chart2\"></div>\n"
        "  <br>\n"
        "  <table>\n"
        "    <tr><th>Algorithm</th><th>Tasks</th><th>Coverage</th>"
        "<th>Runtime</th></tr>\n"
        "    " + comp_rows + "\n"
        "  </table>\n"
        "</div>\n"
    )

    fig1_json = fig1.to_json()
    fig2_json = fig2.to_json()
    html += (
        "\n<script>\n"
        "var f1 = " + fig1_json + ";\n"
        "var f2 = " + fig2_json + ";\n"
        "Plotly.newPlot('chart1', f1.data, f1.layout, {responsive: true});\n"
        "Plotly.newPlot('chart2', f2.data, f2.layout, {responsive: true});\n"
        "</script>\n"
        "</body>\n</html>"
    )

    if save_path:
        with open(save_path, "w", encoding="utf-8") as f:
            f.write(html)
        print("Report saved to: " + os.path.abspath(save_path))
    return html
