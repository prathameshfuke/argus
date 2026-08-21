"""
ARGUS — Streamlit Dashboard
============================
Interactive fraud ring investigation dashboard.

Run with:
    streamlit run dashboard/app.py

Layout
------
Sidebar  : model selector (Baseline / GNN), risk threshold slider, cluster size filter
Main tab : ranked cluster table → click row → interactive Pyvis graph
Metrics  : precision/recall at current threshold + FP cost estimate
"""

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg
from data.graph_builder import load_graph
from evaluation.metrics import match_clusters_to_rings, compute_fp_cost_table
from visualization.plot import render_cluster

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="ARGUS — Fraud Ring Detector",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Dark gradient background */
    .stApp {
        background: linear-gradient(135deg, #0d0d1a 0%, #1a1a2e 50%, #16213e 100%);
        color: #e0e0e0;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: rgba(255,255,255,0.04);
        border-right: 1px solid rgba(255,255,255,0.08);
    }

    /* Metric cards */
    [data-testid="metric-container"] {
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 10px;
        padding: 12px;
    }

    /* Header */
    .argus-header {
        background: linear-gradient(90deg, #e94560, #7b2ff7);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.2rem;
        font-weight: 700;
        letter-spacing: -0.5px;
    }

    /* Risk score badge */
    .badge-high   { background:#ff4b4b22; color:#ff4b4b; border:1px solid #ff4b4b55; border-radius:4px; padding:2px 8px; font-size:12px; font-weight:600; }
    .badge-medium { background:#ffa50022; color:#ffa500; border:1px solid #ffa50055; border-radius:4px; padding:2px 8px; font-size:12px; font-weight:600; }
    .badge-low    { background:#4caf5022; color:#4caf50; border:1px solid #4caf5055; border-radius:4px; padding:2px 8px; font-size:12px; font-weight:600; }

    /* Cluster row hover */
    .cluster-row {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 6px;
        cursor: pointer;
        transition: all 0.15s ease;
    }
    .cluster-row:hover {
        background: rgba(233,69,96,0.12);
        border-color: rgba(233,69,96,0.4);
    }

    /* Dataframe */
    .stDataFrame { border-radius: 8px; overflow: hidden; }

    /* Tabs */
    [data-baseweb="tab-list"] {
        gap: 4px;
        background: rgba(255,255,255,0.03);
        border-radius: 8px;
        padding: 4px;
    }
    [data-baseweb="tab"] {
        border-radius: 6px !important;
        color: #888 !important;
    }
    [aria-selected="true"] {
        background: rgba(233,69,96,0.2) !important;
        color: #e94560 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Data loading (cached)
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def load_results(results_path: Path) -> list[dict]:
    if not results_path.exists():
        return []
    with open(results_path) as f:
        return json.load(f)


@st.cache_data(show_spinner=False)
def load_ring_labels() -> pd.DataFrame:
    if not cfg.RING_LABELS_CSV.exists():
        return pd.DataFrame()
    return pd.read_csv(cfg.RING_LABELS_CSV)


@st.cache_resource(show_spinner=False)
def load_graph_cached():
    if not cfg.GRAPH_PICKLE.exists():
        return None
    return load_graph(cfg.GRAPH_PICKLE)


def _render_cluster_html(cluster: dict, G) -> str:
    """Render cluster to a temporary HTML string (in-memory)."""
    tmp_dir = cfg.CLUSTER_VIZ_DIR
    tmp_dir.mkdir(parents=True, exist_ok=True)
    path = render_cluster(cluster, G, output_dir=tmp_dir)
    with open(path, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.markdown(
    '<div class="argus-header">🛡️ ARGUS</div>'
    '<div style="color:#888; font-size:14px; margin-bottom:20px;">'
    'Abuse-Ring Graph-based User Sentinel — Collusion Detection Dashboard'
    '</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("### ⚙️ Controls")
    st.markdown("---")

    # Model selector
    model_choice = st.radio(
        "Detection Model",
        options=["Louvain Baseline", "GraphSAGE (GNN)"],
        index=0,
        help="Switch between the Louvain baseline and the GNN stretch model.",
    )

    results_path = (
        cfg.BASELINE_RESULTS_JSON
        if model_choice == "Louvain Baseline"
        else cfg.GNN_RESULTS_JSON
    )

    st.markdown("---")

    # Threshold
    threshold = st.slider(
        "Risk Score Threshold",
        min_value=0.0,
        max_value=1.0,
        value=0.5,
        step=0.05,
        help="Only show clusters with risk score ≥ this value.",
    )

    # Cluster size filter
    min_size, max_size = st.slider(
        "Cluster Size Range",
        min_value=1,
        max_value=100,
        value=(3, 50),
        help="Filter clusters by number of member accounts.",
    )

    # Top-N
    top_n = st.number_input(
        "Max Clusters to Display",
        min_value=5,
        max_value=200,
        value=50,
        step=5,
    )

    st.markdown("---")
    st.markdown(
        "**🔴 High risk** ≥ {:.0f}%  \n"
        "**🟠 Medium risk** ≥ {:.0f}%  \n"
        "**🟢 Low risk** below".format(
            cfg.VIZ_HIGH_RISK_THRESHOLD * 100,
            cfg.VIZ_MEDIUM_RISK_THRESHOLD * 100,
        )
    )
    st.markdown("---")
    st.caption("Defense-only system. No automated blocking. Human review required before any enforcement action.")


# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------

all_clusters = load_results(results_path)
ring_labels_df = load_ring_labels()
G = load_graph_cached()

if not all_clusters:
    st.warning(
        f"⚠️ No results found at `{results_path}`. "
        "Run the pipeline first:\n\n"
        "```bash\n"
        "python -m data.generator\n"
        "python -m data.graph_builder\n"
        "python -m detection.baseline\n"
        "```"
    )
    st.stop()

# Filter
filtered = [
    c for c in all_clusters
    if c["risk_score"] >= threshold and min_size <= c["size"] <= max_size
]
filtered = filtered[:top_n]

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

tab_clusters, tab_metrics, tab_about = st.tabs(
    ["🔍 Flagged Clusters", "📊 Metrics & FP Cost", "ℹ️ About"]
)

# ===========================================================================
# TAB 1: Flagged Clusters
# ===========================================================================

with tab_clusters:
    col_left, col_right = st.columns([1, 2], gap="medium")

    with col_left:
        st.markdown(
            f"**{len(filtered)} clusters** flagged above threshold **{threshold:.2f}**"
        )

        if not filtered:
            st.info("No clusters match the current filters.")
        else:
            # Build a display dataframe
            rows = []
            for c in filtered:
                score = c["risk_score"]
                if score >= cfg.VIZ_HIGH_RISK_THRESHOLD:
                    tier_html = '<span class="badge-high">HIGH</span>'
                elif score >= cfg.VIZ_MEDIUM_RISK_THRESHOLD:
                    tier_html = '<span class="badge-medium">MED</span>'
                else:
                    tier_html = '<span class="badge-low">LOW</span>'
                rows.append(
                    {
                        "ID": c["community_id"],
                        "Score": f"{score:.3f}",
                        "Size": c["size"],
                        "Tier": tier_html,
                        "Top Evidence": (
                            ", ".join(c["evidence"][0]["shared_identifiers"])
                            if c.get("evidence") else "—"
                        ),
                    }
                )

            table_df = pd.DataFrame(rows)
            selected_idx = st.dataframe(
                table_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Score": st.column_config.ProgressColumn(
                        "Score", min_value=0.0, max_value=1.0, format="%.3f"
                    ),
                    "Tier": st.column_config.Column("Tier"),
                },
                on_select="rerun",
                selection_mode="single-row",
                key="cluster_table",
            )

    with col_right:
        selected_rows = (
            selected_idx.selection.rows if selected_idx and hasattr(selected_idx, "selection") else []
        )

        if selected_rows and G is not None:
            sel_cluster = filtered[selected_rows[0]]
            st.markdown(
                f"#### Cluster #{sel_cluster['community_id']} — "
                f"Risk Score: `{sel_cluster['risk_score']:.3f}`"
            )

            # Render graph
            with st.spinner("Rendering graph ..."):
                html_content = _render_cluster_html(sel_cluster, G)

            components.html(html_content, height=620, scrolling=False)

            # Evidence table
            st.markdown("**Evidence (Shared Identifiers)**")
            ev_rows = [
                {
                    "Account A": e["account_a"],
                    "Account B": e["account_b"],
                    "Shared Identifiers": ", ".join(e["shared_identifiers"]),
                    "Combined Weight": e["combined_weight"],
                }
                for e in sel_cluster.get("evidence", [])[:15]
            ]
            if ev_rows:
                st.dataframe(pd.DataFrame(ev_rows), use_container_width=True, hide_index=True)

            # Feature breakdown
            st.markdown("**Community Features**")
            features = sel_cluster.get("features", {})
            feat_cols = st.columns(4)
            feat_items = [
                ("Density", f"{features.get('density', 0):.3f}"),
                ("Avg Refund Rate", f"{features.get('avg_refund_rate', 0):.1%}"),
                ("Avg Promo Rate", f"{features.get('avg_promo_usage_rate', 0):.1%}"),
                ("Young Accts", f"{features.get('young_account_fraction', 0):.1%}"),
                ("Avg Velocity", f"{features.get('avg_transaction_velocity', 0):.2f}/mo"),
                ("Edge Diversity", f"{features.get('edge_type_diversity', 0):.2f}"),
                ("Avg AOV", f"₹{features.get('avg_order_value', 0):,.0f}"),
                ("Size", f"{features.get('size', 0)} accounts"),
            ]
            for k, (label, val) in enumerate(feat_items):
                feat_cols[k % 4].metric(label, val)

        elif G is None:
            st.warning("Graph not found. Run the pipeline to generate `outputs/graph.gpickle`.")
        else:
            st.info("👈 Select a cluster from the table to view its graph and evidence.")

# ===========================================================================
# TAB 2: Metrics & FP Cost
# ===========================================================================

with tab_metrics:
    st.markdown("### Ring-Level Evaluation")
    st.caption(
        "Clusters are matched to ground-truth rings using IoU ≥ "
        f"{cfg.IOU_MATCH_THRESHOLD} (configurable in `config.py`)."
    )

    if ring_labels_df.empty:
        st.warning("Ring labels not found. Run the data generator first.")
    else:
        metrics_rows = []
        for thr in cfg.EVAL_THRESHOLDS:
            m = match_clusters_to_rings(all_clusters, score_threshold=thr)
            metrics_rows.append(
                {
                    "Threshold": thr,
                    "Flagged Clusters": m["num_flagged_clusters"],
                    "TP": m["true_positives"],
                    "FP": m["false_positives"],
                    "FN": m["false_negatives"],
                    "Precision": m["precision"],
                    "Recall": m["recall"],
                    "F1": m["f1"],
                }
            )

        metrics_df = pd.DataFrame(metrics_rows)
        st.dataframe(
            metrics_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Precision": st.column_config.ProgressColumn(
                    "Precision", min_value=0, max_value=1, format="%.3f"
                ),
                "Recall": st.column_config.ProgressColumn(
                    "Recall", min_value=0, max_value=1, format="%.3f"
                ),
                "F1": st.column_config.ProgressColumn(
                    "F1", min_value=0, max_value=1, format="%.3f"
                ),
            },
        )

        st.markdown("---")
        st.markdown("### False-Positive Cost Analysis")
        st.caption(
            f"Estimated cost of wrongly flagging one legitimate account: "
            f"**${cfg.FP_COST_PER_ACCOUNT_USD:.0f}** (configurable in `config.py`)"
        )

        fp_table = compute_fp_cost_table(all_clusters)
        st.dataframe(
            fp_table[[
                "threshold", "flagged_clusters", "precision", "recall",
                "legitimate_accounts_flagged", "estimated_fp_cost_usd"
            ]].rename(columns={
                "threshold": "Threshold",
                "flagged_clusters": "Flagged Clusters",
                "precision": "Precision",
                "recall": "Recall",
                "legitimate_accounts_flagged": "Legit Accounts Flagged",
                "estimated_fp_cost_usd": "Est. FP Cost (USD)",
            }),
            use_container_width=True,
            hide_index=True,
        )

        # Summary metrics at current threshold
        st.markdown("---")
        st.markdown(f"### At Current Threshold ({threshold:.2f})")
        current_m = match_clusters_to_rings(all_clusters, score_threshold=threshold)
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Precision", f"{current_m['precision']:.3f}")
        c2.metric("Recall", f"{current_m['recall']:.3f}")
        c3.metric("F1", f"{current_m['f1']:.3f}")
        c4.metric("True Positives", current_m["true_positives"])
        c5.metric("False Positives", current_m["false_positives"])

# ===========================================================================
# TAB 3: About
# ===========================================================================

with tab_about:
    st.markdown(
        """
        ## ARGUS — Abuse-Ring Graph-based User Sentinel

        **Defense-only system.** ARGUS identifies clusters of accounts likely
        operating as a coordinated abuse ring. It does **not** take any automated
        action — all flagged clusters require human review before any enforcement.

        ### How It Works
        1. **Graph Construction** — Accounts are linked by shared identifiers:
           device fingerprint, IP address, billing address, payment instrument.
        2. **Louvain Detection** — Community detection groups densely-connected
           accounts into clusters.
        3. **Risk Scoring** — Each cluster is scored 0–1 based on density,
           refund rate, promo abuse, account age distribution, and edge diversity.
        4. **GNN (Stretch)** — A 2-layer GraphSAGE model provides a learned
           alternative score, benchmarked against the Louvain baseline.

        ### Edge Types & Weights
        | Identifier | Edge Type | Weight |
        |---|---|---|
        | Device fingerprint | shared_device | 1.0 |
        | Payment instrument | shared_payment | 0.9 |
        | IP address | shared_ip | 0.7 |
        | Billing/shipping address | shared_address | 0.5 |

        ### Configuration
        All parameters live in [`config.py`](../config.py) — no magic numbers in code.

        ### Reproducing Results
        ```bash
        python -m data.generator          # Step 1: synthetic data
        python -m data.graph_builder      # Step 2: build graph
        python -m detection.baseline      # Step 3: Louvain + scoring
        python -m evaluation.metrics      # Step 4: evaluate
        python -m visualization.plot      # Step 5: render cluster graphs
        python -m detection.gnn_model     # Step 6 (stretch): GNN
        streamlit run dashboard/app.py    # Step 7: this dashboard
        ```
        """
    )
