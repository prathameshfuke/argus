"""
Unit tests for ARGUS core modules.
Run with: python -m pytest tests/ -v
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg


# ---------------------------------------------------------------------------
# Tests: Graph Builder
# ---------------------------------------------------------------------------

class TestGraphBuilder:
    """Tests for data/graph_builder.py"""

    def test_iou_identical_sets(self):
        from evaluation.metrics import _iou
        assert _iou({1, 2, 3}, {1, 2, 3}) == 1.0

    def test_iou_disjoint_sets(self):
        from evaluation.metrics import _iou
        assert _iou({1, 2}, {3, 4}) == 0.0

    def test_iou_partial_overlap(self):
        from evaluation.metrics import _iou
        # |{1,2} ∩ {2,3}| = 1, |{1,2} ∪ {2,3}| = 3
        result = _iou({1, 2}, {2, 3})
        assert abs(result - 1/3) < 1e-9

    def test_iou_empty_sets(self):
        from evaluation.metrics import _iou
        assert _iou(set(), set()) == 1.0


# ---------------------------------------------------------------------------
# Tests: Risk Scorer
# ---------------------------------------------------------------------------

class TestRiskScorer:
    """Tests for detection/baseline.py risk scoring"""

    def test_score_in_valid_range(self):
        from detection.baseline import _score_community
        features = {
            "density": 0.8,
            "avg_refund_rate": 0.4,
            "avg_promo_usage_rate": 0.6,
            "avg_transaction_velocity": 15.0,
            "young_account_fraction": 0.9,
            "edge_type_diversity": 1.0,
            "avg_order_value": 1000.0,
            "size": 10,
        }
        score = _score_community(features)
        assert 0.0 <= score <= 1.0, f"Score {score} out of [0, 1]"

    def test_high_risk_features_yield_high_score(self):
        from detection.baseline import _score_community
        features = {
            "density": 1.0,
            "avg_refund_rate": 1.0,
            "avg_promo_usage_rate": 1.0,
            "avg_transaction_velocity": 100.0,
            "young_account_fraction": 1.0,
            "edge_type_diversity": 1.0,
            "avg_order_value": 500.0,
            "size": 15,
        }
        score = _score_community(features)
        assert score >= cfg.VIZ_HIGH_RISK_THRESHOLD, f"Expected high risk, got {score}"

    def test_low_risk_features_yield_low_score(self):
        from detection.baseline import _score_community
        features = {
            "density": 0.0,
            "avg_refund_rate": 0.0,
            "avg_promo_usage_rate": 0.0,
            "avg_transaction_velocity": 0.0,
            "young_account_fraction": 0.0,
            "edge_type_diversity": 0.0,
            "avg_order_value": 2000.0,
            "size": 3,
        }
        score = _score_community(features)
        assert score < cfg.VIZ_MEDIUM_RISK_THRESHOLD, f"Expected low risk, got {score}"

    def test_scorer_weights_sum_to_one(self):
        total = sum(cfg.SCORER_WEIGHTS.values())
        assert abs(total - 1.0) < 1e-9, f"Scorer weights sum to {total}, expected 1.0"


# ---------------------------------------------------------------------------
# Tests: Data Generator (smoke)
# ---------------------------------------------------------------------------

class TestDataGenerator:
    """Smoke tests for data/generator.py (no file I/O)"""

    def test_clip_rate(self):
        from data.generator import _clip_rate
        arr = np.array([-0.5, 0.0, 0.5, 1.0, 1.5])
        clipped = _clip_rate(arr)
        assert clipped.min() >= 0.0
        assert clipped.max() <= 1.0

    def test_positive(self):
        from data.generator import _positive
        arr = np.array([-10.0, 0.0, 5.0])
        result = _positive(arr)
        assert result.min() >= 0.0
        assert result[2] == 5.0


# ---------------------------------------------------------------------------
# Tests: Evaluation — match_clusters_to_rings
# ---------------------------------------------------------------------------

class TestEvaluation:
    """Tests for evaluation/metrics.py"""

    def _make_ring_labels_csv(self, rings: dict, path: Path) -> Path:
        """Helper: build and write a ring_labels CSV from {ring_id: [account_ids]}"""
        rows = []
        for ring_id, members in rings.items():
            for m in members:
                rows.append({"account_id": m, "ring_id": ring_id})
        pd.DataFrame(rows).to_csv(path, index=False)
        return path

    def test_perfect_match(self):
        """A predicted cluster that exactly matches a ground-truth ring → TP=1."""
        from evaluation.metrics import match_clusters_to_rings

        tmp = Path("outputs/_test_ring_labels.csv")
        self._make_ring_labels_csv({0: [1, 2, 3, 4]}, tmp)
        try:
            clusters = [
                {
                    "community_id": 0,
                    "members": [1, 2, 3, 4],
                    "risk_score": 0.9,
                    "size": 4,
                    "features": {},
                    "evidence": [],
                }
            ]

            result = match_clusters_to_rings(
                clusters, ring_labels_csv=tmp, score_threshold=0.5
            )
            assert result["true_positives"] == 1
            assert result["false_positives"] == 0
            assert result["precision"] == 1.0
            assert result["recall"] == 1.0
        finally:
            tmp.unlink(missing_ok=True)

    def test_no_match_below_threshold(self):
        """A predicted cluster below threshold → not flagged → FN=1."""
        from evaluation.metrics import match_clusters_to_rings

        tmp = Path("outputs/_test_ring_labels.csv")
        self._make_ring_labels_csv({0: [1, 2, 3, 4]}, tmp)
        try:
            clusters = [
                {
                    "community_id": 0,
                    "members": [1, 2, 3, 4],
                    "risk_score": 0.2,  # below threshold
                    "size": 4,
                    "features": {},
                    "evidence": [],
                }
            ]

            result = match_clusters_to_rings(
                clusters, ring_labels_csv=tmp, score_threshold=0.5
            )
            assert result["false_negatives"] == 1
            assert result["num_flagged_clusters"] == 0
        finally:
            tmp.unlink(missing_ok=True)

    def test_false_positive(self):
        """A flagged cluster that doesn't match any ring → FP=1."""
        from evaluation.metrics import match_clusters_to_rings

        tmp = Path("outputs/_test_ring_labels.csv")
        self._make_ring_labels_csv({0: [1, 2, 3, 4]}, tmp)
        try:
            clusters = [
                {
                    "community_id": 99,
                    "members": [10, 11, 12],  # completely disjoint from ground truth
                    "risk_score": 0.9,
                    "size": 3,
                    "features": {},
                    "evidence": [],
                }
            ]

            result = match_clusters_to_rings(
                clusters, ring_labels_csv=tmp, score_threshold=0.5
            )
            assert result["false_positives"] == 1
            assert result["true_positives"] == 0
        finally:
            tmp.unlink(missing_ok=True)
