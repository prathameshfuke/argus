"""
ARGUS Evaluation Harness
=========================
Ring-level precision, recall, and false-positive cost analysis.

Approach
--------
Predicted clusters are matched to ground-truth rings using the Intersection
over Union (IoU) metric.  A predicted cluster C is considered a *hit* for
ground-truth ring R if:

    IoU(C, R) = |C ∩ R| / |C ∪ R| ≥ IOU_MATCH_THRESHOLD

Precision and recall are computed at the ring level, not at the account level.

Outputs
-------
metrics_report.json   — precision, recall, F1 at each eval threshold
fp_cost_table.csv     — false-positive cost analysis at each threshold
"""

import json
import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# IoU Matching
# ---------------------------------------------------------------------------

def _iou(set_a: set, set_b: set) -> float:
    """Intersection over Union of two sets."""
    if not set_a and not set_b:
        return 1.0
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    return intersection / union if union > 0 else 0.0


def match_clusters_to_rings(
    predicted_clusters: list[dict],
    ring_labels_csv: Path = cfg.RING_LABELS_CSV,
    iou_threshold: float = cfg.IOU_MATCH_THRESHOLD,
    score_threshold: float = 0.5,
) -> dict:
    """
    Match predicted clusters (above *score_threshold*) to ground-truth rings.

    Each ground-truth ring is matched to at most one predicted cluster
    (greedy, highest-IoU first).

    Parameters
    ----------
    predicted_clusters : list of community dicts from baseline/GNN
    ring_labels_csv    : path to ring_labels.csv
    iou_threshold      : minimum IoU to count as a match
    score_threshold    : only clusters with risk_score ≥ this are considered flagged

    Returns
    -------
    dict with keys: true_positives, false_positives, false_negatives,
                    precision, recall, f1, matched_pairs, unmatched_predicted,
                    unmatched_ground_truth
    """
    labels = pd.read_csv(ring_labels_csv)

    # Ground-truth rings: ring_id → set of account_ids
    gt_rings: dict[int, set] = {}
    for ring_id, group in labels.groupby("ring_id"):
        gt_rings[int(ring_id)] = set(group["account_id"].tolist())

    # Flagged predicted clusters
    flagged = [
        c for c in predicted_clusters if c["risk_score"] >= score_threshold
    ]
    predicted_sets = [set(c["members"]) for c in flagged]

    # Compute all pairwise IoUs
    iou_matrix: list[tuple[float, int, int]] = []  # (iou, pred_idx, gt_idx)
    gt_indices = list(gt_rings.keys())

    for pred_idx, pred_set in enumerate(predicted_sets):
        for gt_idx, ring_id in enumerate(gt_indices):
            gt_set = gt_rings[ring_id]
            score = _iou(pred_set, gt_set)
            if score >= iou_threshold:
                iou_matrix.append((score, pred_idx, gt_idx))

    # Greedy matching: assign best IoU pair first, then mark as used
    iou_matrix.sort(reverse=True)
    matched_pred: set[int] = set()
    matched_gt: set[int] = set()
    matched_pairs: list[dict] = []

    for iou_score, pred_idx, gt_idx in iou_matrix:
        if pred_idx in matched_pred or gt_idx in matched_gt:
            continue
        matched_pred.add(pred_idx)
        matched_gt.add(gt_idx)
        matched_pairs.append(
            {
                "predicted_community_id": flagged[pred_idx]["community_id"],
                "matched_ring_id": gt_indices[gt_idx],
                "iou": round(iou_score, 4),
                "predicted_size": len(predicted_sets[pred_idx]),
                "ground_truth_size": len(gt_rings[gt_indices[gt_idx]]),
            }
        )

    tp = len(matched_pairs)
    fp = len(flagged) - tp
    fn = len(gt_rings) - len(matched_gt)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    unmatched_pred = [
        flagged[i]["community_id"]
        for i in range(len(flagged))
        if i not in matched_pred
    ]
    unmatched_gt = [
        gt_indices[i]
        for i in range(len(gt_indices))
        if i not in matched_gt
    ]

    return {
        "score_threshold": score_threshold,
        "iou_threshold": iou_threshold,
        "num_flagged_clusters": len(flagged),
        "num_ground_truth_rings": len(gt_rings),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "matched_pairs": matched_pairs,
        "unmatched_predicted_community_ids": unmatched_pred,
        "unmatched_ground_truth_ring_ids": unmatched_gt,
    }


# ---------------------------------------------------------------------------
# False-Positive Cost Analysis
# ---------------------------------------------------------------------------

def compute_fp_cost_table(
    predicted_clusters: list[dict],
    ring_labels_csv: Path = cfg.RING_LABELS_CSV,
    thresholds: list[float] = cfg.EVAL_THRESHOLDS,
    fp_cost_per_account: float = cfg.FP_COST_PER_ACCOUNT_USD,
) -> pd.DataFrame:
    """
    For each threshold in *thresholds*, compute:
    - Number of flagged clusters
    - Total accounts flagged
    - Number of FP clusters
    - Total legitimate accounts wrongly flagged
    - Estimated FP cost in USD
    """
    labels = pd.read_csv(ring_labels_csv)
    ring_accounts: set[int] = set(labels["account_id"].tolist())

    rows: list[dict] = []
    for threshold in thresholds:
        metrics = match_clusters_to_rings(
            predicted_clusters,
            ring_labels_csv=ring_labels_csv,
            score_threshold=threshold,
        )
        flagged = [c for c in predicted_clusters if c["risk_score"] >= threshold]

        # Count legitimate accounts caught in flagged clusters
        legitimate_accounts_flagged = sum(
            sum(1 for m in c["members"] if m not in ring_accounts)
            for c in flagged
        )

        rows.append(
            {
                "threshold": threshold,
                "flagged_clusters": metrics["num_flagged_clusters"],
                "precision": metrics["precision"],
                "recall": metrics["recall"],
                "f1": metrics["f1"],
                "true_positives": metrics["true_positives"],
                "false_positives": metrics["false_positives"],
                "false_negatives": metrics["false_negatives"],
                "legitimate_accounts_flagged": legitimate_accounts_flagged,
                "estimated_fp_cost_usd": round(
                    legitimate_accounts_flagged * fp_cost_per_account, 2
                ),
            }
        )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Full Evaluation Run
# ---------------------------------------------------------------------------

def evaluate(
    results_path: Path = cfg.BASELINE_RESULTS_JSON,
    ring_labels_csv: Path = cfg.RING_LABELS_CSV,
    output_metrics_path: Path = cfg.METRICS_REPORT_JSON,
    output_fp_table_path: Path = cfg.FP_COST_TABLE_CSV,
    model_label: str = "baseline",
) -> dict:
    """
    Run the full evaluation pipeline for a given set of cluster results.

    Parameters
    ----------
    results_path       : path to JSON results (from baseline or GNN)
    ring_labels_csv    : path to ground-truth ring labels
    output_metrics_path: where to save the metrics JSON
    output_fp_table_path: where to save the FP cost CSV
    model_label        : 'baseline' or 'gnn' (used in output labelling)

    Returns
    -------
    dict with metrics at all thresholds
    """
    log.info("Loading results from %s ...", results_path)
    with open(results_path) as f:
        clusters = json.load(f)

    all_metrics: dict = {"model": model_label, "thresholds": {}}

    for threshold in cfg.EVAL_THRESHOLDS:
        log.info("Evaluating at threshold=%.2f ...", threshold)
        metrics = match_clusters_to_rings(
            clusters,
            ring_labels_csv=ring_labels_csv,
            score_threshold=threshold,
        )
        all_metrics["thresholds"][str(threshold)] = metrics
        log.info(
            "  threshold=%.2f | precision=%.3f | recall=%.3f | F1=%.3f | "
            "TP=%d | FP=%d | FN=%d",
            threshold,
            metrics["precision"],
            metrics["recall"],
            metrics["f1"],
            metrics["true_positives"],
            metrics["false_positives"],
            metrics["false_negatives"],
        )

    # Save metrics report
    output_metrics_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_metrics_path, "w") as f:
        json.dump(all_metrics, f, indent=2)
    log.info("Metrics report saved to %s", output_metrics_path)

    # FP cost table
    fp_table = compute_fp_cost_table(clusters, ring_labels_csv=ring_labels_csv)
    fp_table.to_csv(output_fp_table_path, index=False)
    log.info("FP cost table saved to %s", output_fp_table_path)
    print("\n=== False-Positive Cost Table ===")
    print(fp_table.to_string(index=False))

    return all_metrics


if __name__ == "__main__":
    evaluate()
