"""
ARGUS Visualization
====================
Generates interactive Pyvis HTML graphs for flagged clusters.

Each rendered graph shows:
  - Nodes color-coded by risk tier (high/medium/low/unknown)
  - Edges color-coded and labelled by shared-identifier type
  - Node tooltips with all account features
  - Cluster-level metadata (score, size, top evidence)
"""

import json
import logging
import sys
from pathlib import Path

from pyvis.network import Network

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg
from data.graph_builder import load_graph

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _risk_tier(score: float) -> str:
    if score >= cfg.VIZ_HIGH_RISK_THRESHOLD:
        return "high_risk"
    elif score >= cfg.VIZ_MEDIUM_RISK_THRESHOLD:
        return "medium_risk"
    return "low_risk"


def _node_label(account_id: int, node_data: dict) -> str:
    return f"Acc {account_id}"


def _node_title(account_id: int, node_data: dict, is_ring_member: bool) -> str:
    """HTML tooltip shown on hover."""
    ring_badge = "⚠️ FRAUD RING MEMBER" if is_ring_member else "✓ Legitimate"
    return (
        f"<b>Account {account_id}</b><br>"
        f"{ring_badge}<br>"
        f"Age: {node_data.get('account_age_days', '?')} days<br>"
        f"Tx Velocity: {node_data.get('transaction_velocity', '?'):.2f}/mo<br>"
        f"AOV: ₹{node_data.get('avg_order_value', 0):.0f}<br>"
        f"Refund Rate: {node_data.get('refund_rate', 0):.1%}<br>"
        f"Promo Rate: {node_data.get('promo_usage_rate', 0):.1%}"
    )


def _edge_color(edge_types: list[str]) -> str:
    """Use the color of the highest-weight edge type."""
    priority_order = ["shared_device", "shared_payment", "shared_ip", "shared_address"]
    for etype in priority_order:
        if etype in edge_types:
            return cfg.VIZ_EDGE_COLORS[etype]
    return "#888888"


def _edge_label(edge_types: list[str]) -> str:
    short = {
        "shared_device": "DEV",
        "shared_payment": "PAY",
        "shared_ip": "IP",
        "shared_address": "ADDR",
    }
    return "+".join(short.get(t, t) for t in edge_types)


# ---------------------------------------------------------------------------
# Cluster Graph Renderer
# ---------------------------------------------------------------------------

def render_cluster(
    cluster: dict,
    G,
    output_dir: Path = cfg.CLUSTER_VIZ_DIR,
    include_physics_controls: bool = False,
) -> Path:
    """
    Render a single cluster as an interactive Pyvis HTML graph.

    Parameters
    ----------
    cluster    : community dict from baseline_results.json
    G          : the full NetworkX graph (for node attributes)
    output_dir : directory to write the HTML file
    include_physics_controls : if True, show the physics control panel

    Returns
    -------
    Path to the written HTML file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    comm_id = cluster["community_id"]
    members = cluster["members"]
    score = cluster["risk_score"]
    tier = _risk_tier(score)
    node_color = cfg.VIZ_NODE_COLORS[tier]

    net = Network(
        height="600px",
        width="100%",
        bgcolor="#1a1a2e",
        font_color="#e0e0e0",
        directed=False,
        notebook=False,
        cdn_resources="in_line",
    )

    if include_physics_controls:
        net.show_buttons(filter_=["physics"])

    # Physics: Barnes-Hut for faster layout on large clusters
    net.barnes_hut(
        gravity=-8000,
        central_gravity=0.3,
        spring_length=150,
        spring_strength=0.05,
        damping=0.09,
    )

    # Determine which members are actual ring members (from graph node data)
    sub = G.subgraph(members)

    for node_id in members:
        node_data = G.nodes.get(node_id, {})
        is_ring = node_data.get("is_fraud_ring", False)
        size = 20 + min(node_data.get("transaction_velocity", 0) * 2, 30)

        net.add_node(
            node_id,
            label=_node_label(node_id, node_data),
            title=_node_title(node_id, node_data, is_ring),
            color=node_color,
            size=int(size),
            borderWidth=3 if is_ring else 1,
            borderWidthSelected=5,
        )

    for u, v, data in sub.edges(data=True):
        etypes = data.get("edge_types", [])
        weight = data.get("weight", 1.0)
        net.add_edge(
            u,
            v,
            color=_edge_color(etypes),
            title=", ".join(etypes),
            label=_edge_label(etypes),
            width=max(1.0, weight * 1.5),
            font={"color": "#cccccc", "size": 9},
        )

    # Inject a metadata banner into the HTML
    cluster_meta_html = f"""
    <div style="
        position:fixed; top:10px; right:10px; z-index:1000;
        background:rgba(26,26,46,0.95); border:1px solid {node_color};
        border-radius:8px; padding:12px 16px; min-width:220px;
        font-family:'Segoe UI',sans-serif; color:#e0e0e0; font-size:13px;
    ">
        <div style="font-size:15px; font-weight:700; color:{node_color}; margin-bottom:8px;">
            🚨 Cluster #{comm_id}
        </div>
        <div><b>Risk Score:</b> {score:.3f}
             <span style="color:{node_color}; font-weight:600;">({tier.replace('_', ' ').upper()})</span>
        </div>
        <div><b>Members:</b> {len(members)}</div>
        <div style="margin-top:8px; font-size:11px; color:#aaa;">
            <b>Top Evidence:</b><br>
            {'<br>'.join(
                ", ".join(e.get("shared_identifiers", [])) +
                f" (w={e.get('combined_weight','?')})"
                for e in cluster.get("evidence", [])[:5]
            )}
        </div>
    </div>
    """

    # Generate the base HTML and inject the metadata panel
    html_path = output_dir / f"cluster_{comm_id}.html"
    raw_html = net.generate_html()
    # Insert metadata panel before </body>
    raw_html = raw_html.replace("</body>", cluster_meta_html + "\n</body>")

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(raw_html)

    return html_path


# ---------------------------------------------------------------------------
# Batch Rendering
# ---------------------------------------------------------------------------

def render_top_clusters(
    results_path: Path = cfg.BASELINE_RESULTS_JSON,
    graph_path: Path = cfg.GRAPH_PICKLE,
    output_dir: Path = cfg.CLUSTER_VIZ_DIR,
    top_n: int = 20,
    score_threshold: float = cfg.VIZ_MEDIUM_RISK_THRESHOLD,
) -> list[Path]:
    """
    Render the top-N flagged clusters (by risk score) as interactive HTML graphs.

    Parameters
    ----------
    results_path     : path to baseline_results.json
    graph_path       : path to graph.gpickle
    output_dir       : directory to write HTML files
    top_n            : maximum number of clusters to render
    score_threshold  : only render clusters above this risk score

    Returns
    -------
    List of paths to the rendered HTML files.
    """
    log.info("Loading results from %s ...", results_path)
    with open(results_path) as f:
        all_clusters = json.load(f)

    log.info("Loading graph from %s ...", graph_path)
    G = load_graph(graph_path)

    flagged = [c for c in all_clusters if c["risk_score"] >= score_threshold]
    to_render = flagged[:top_n]

    log.info(
        "Rendering %d clusters (of %d flagged above %.2f) ...",
        len(to_render), len(flagged), score_threshold,
    )

    rendered_paths: list[Path] = []
    for cluster in to_render:
        path = render_cluster(cluster, G, output_dir=output_dir)
        log.info("  ✓ Rendered cluster %d → %s", cluster["community_id"], path.name)
        rendered_paths.append(path)

    log.info("Done. %d cluster visualizations written to %s", len(rendered_paths), output_dir)
    return rendered_paths


if __name__ == "__main__":
    render_top_clusters()
