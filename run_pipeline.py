"""
ARGUS — End-to-End Pipeline Runner
====================================
Runs all pipeline stages in sequence. Skips stages whose outputs already exist
unless --force is passed.

Usage
-----
    python run_pipeline.py                  # run all stages
    python run_pipeline.py --skip-gnn       # skip the GNN stretch goal
    python run_pipeline.py --force          # re-run all stages even if outputs exist
    python run_pipeline.py --stage data     # run only the data generation stage

Stages (in order)
-----------------
  data      → data/generator.py      → accounts.csv, transactions.csv, edges_raw.csv, ring_labels.csv
  graph     → data/graph_builder.py  → graph.gpickle
  baseline  → detection/baseline.py  → baseline_results.json
  evaluate  → evaluation/metrics.py  → metrics_report.json, fp_cost_table.csv
  visualize → visualization/plot.py  → outputs/clusters/*.html
  gnn       → detection/gnn_model.py → gnn_results.json  (requires torch + torch-geometric)
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import config as cfg

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

STAGE_ORDER = ["data", "graph", "baseline", "evaluate", "visualize", "gnn"]


def _should_run(stage: str, force: bool) -> bool:
    """Determine if a stage needs to run based on whether its output exists."""
    output_markers = {
        "data": cfg.ACCOUNTS_CSV,
        "graph": cfg.GRAPH_PICKLE,
        "baseline": cfg.BASELINE_RESULTS_JSON,
        "evaluate": cfg.METRICS_REPORT_JSON,
        "visualize": cfg.CLUSTER_VIZ_DIR,
        "gnn": cfg.GNN_RESULTS_JSON,
    }
    marker = output_markers.get(stage)
    if marker is None:
        return True
    if force:
        return True
    return not marker.exists()


def run_data():
    log.info("=" * 60)
    log.info("STAGE: Data Generation")
    log.info("=" * 60)
    from data.generator import generate_dataset
    generate_dataset()


def run_graph():
    log.info("=" * 60)
    log.info("STAGE: Graph Construction")
    log.info("=" * 60)
    from data.graph_builder import build_graph
    build_graph()


def run_baseline():
    log.info("=" * 60)
    log.info("STAGE: Louvain Baseline Detection")
    log.info("=" * 60)
    from detection.baseline import run_baseline as _run
    _run()


def run_evaluate():
    log.info("=" * 60)
    log.info("STAGE: Evaluation")
    log.info("=" * 60)
    from evaluation.metrics import evaluate
    evaluate()


def run_visualize():
    log.info("=" * 60)
    log.info("STAGE: Cluster Visualization")
    log.info("=" * 60)
    from visualization.plot import render_top_clusters
    render_top_clusters()


def run_gnn():
    log.info("=" * 60)
    log.info("STAGE: GNN (GraphSAGE)")
    log.info("=" * 60)
    from detection.gnn_model import run_gnn_pipeline
    run_gnn_pipeline()


STAGE_RUNNERS = {
    "data": run_data,
    "graph": run_graph,
    "baseline": run_baseline,
    "evaluate": run_evaluate,
    "visualize": run_visualize,
    "gnn": run_gnn,
}


def main(args=None):
    parser = argparse.ArgumentParser(description="ARGUS End-to-End Pipeline")
    parser.add_argument(
        "--stage",
        choices=STAGE_ORDER,
        default=None,
        help="Run only a specific stage.",
    )
    parser.add_argument(
        "--skip-gnn",
        action="store_true",
        help="Skip the GNN stage (requires PyTorch Geometric).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-run all stages even if outputs already exist.",
    )
    parsed_args = parser.parse_args(args)

    stages_to_run = [parsed_args.stage] if parsed_args.stage else list(STAGE_ORDER)
    if parsed_args.skip_gnn and "gnn" in stages_to_run:
        stages_to_run.remove("gnn")

    log.info("ARGUS Pipeline starting. Stages: %s", stages_to_run)
    log.info("Output directory: %s", cfg.OUTPUTS_DIR)

    for stage in stages_to_run:
        if _should_run(stage, parsed_args.force):
            try:
                STAGE_RUNNERS[stage]()
            except Exception as exc:
                log.error("Stage '%s' failed: %s", stage, exc, exc_info=True)
                sys.exit(1)
        else:
            log.info("Stage '%s': output already exists, skipping (use --force to override).", stage)

    log.info("Pipeline complete.")
    log.info("React frontend: cd frontend && npm run dev  (http://127.0.0.1:5173)")
    log.info("FastAPI backend: uvicorn api.main:app --host 127.0.0.1 --port 8000")


if __name__ == "__main__":
    main()
