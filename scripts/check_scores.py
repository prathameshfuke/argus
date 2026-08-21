"""
Threshold calibration: evaluate precision at multiple thresholds and pick
the best precision-recall operating points for the new realistic dataset.
"""
import json, sys
sys.path.insert(0, '.')
import config as cfg
from evaluation.metrics import match_clusters_to_rings, compute_fp_cost_table

with open(cfg.BASELINE_RESULTS_JSON) as f:
    clusters = json.load(f)

thresholds_to_try = [0.30, 0.35, 0.40, 0.42, 0.44, 0.46, 0.48, 0.50, 0.52, 0.55, 0.60]

print(f"{'Threshold':>10} {'Flagged':>8} {'Prec':>7} {'Recall':>7} {'F1':>7} {'TP':>5} {'FP':>5} {'FN':>5}")
print("-" * 62)
for thresh in thresholds_to_try:
    m = match_clusters_to_rings(clusters, ring_labels_csv=cfg.RING_LABELS_CSV, score_threshold=thresh)
    print(
        f"{thresh:>10.2f} {m['num_flagged_clusters']:>8} {m['precision']:>7.3f} "
        f"{m['recall']:>7.3f} {m['f1']:>7.3f} {m['true_positives']:>5} "
        f"{m['false_positives']:>5} {m['false_negatives']:>5}"
    )
