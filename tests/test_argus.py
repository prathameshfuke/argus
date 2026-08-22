import asyncio
import json
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
import pytest
from starlette.requests import Request

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg
from api.main import app
from data.graph_builder import build_graph, load_graph


# ---------------------------------------------------------------------------
# Tests: Metrics Helpers (IoU Math)
# ---------------------------------------------------------------------------

class TestMetricsHelpers:
    """Unit tests for evaluation/metrics.py helper calculations"""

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
# Tests: Graph Builder (Real Graph Construction)
# ---------------------------------------------------------------------------

class TestGraphBuilder:
    """Real graph construction and weighting tests for data/graph_builder.py"""

    def test_build_graph_structure_and_attributes(self, tmp_path):
        """
        Verify that build_graph correctly creates nodes, node attributes,
        edges, accumulated edge types, and IDF weights on a known synthetic input.
        """
        # 1. Create known accounts
        accounts_df = pd.DataFrame([
            {
                "account_id": 0,
                "account_age_days": 120,
                "transaction_velocity": 4.5,
                "avg_order_value": 1200.0,
                "refund_rate": 0.05,
                "promo_usage_rate": 0.10,
                "device_id": 100,
                "ip_id": 200,
                "address_id": 300,
                "payment_id": 400,
                "is_fraud_ring": True,
                "ring_id": 1,
            },
            {
                "account_id": 1,
                "account_age_days": 300,
                "transaction_velocity": 3.0,
                "avg_order_value": 800.0,
                "refund_rate": 0.02,
                "promo_usage_rate": 0.05,
                "device_id": 100,  # shares device with 0
                "ip_id": 200,      # shares IP with 0
                "address_id": 301,
                "payment_id": 500, # shares payment with 2
                "is_fraud_ring": True,
                "ring_id": 1,
            },
            {
                "account_id": 2,
                "account_age_days": 500,
                "transaction_velocity": 2.0,
                "avg_order_value": 1500.0,
                "refund_rate": 0.01,
                "promo_usage_rate": 0.02,
                "device_id": 102,
                "ip_id": 202,
                "address_id": 302,
                "payment_id": 500, # shares payment with 1
                "is_fraud_ring": False,
                "ring_id": pd.NA,
            },
            {
                "account_id": 3,
                "account_age_days": 40,
                "transaction_velocity": 1.0,
                "avg_order_value": 500.0,
                "refund_rate": 0.00,
                "promo_usage_rate": 0.00,
                "device_id": 103,
                "ip_id": 203,
                "address_id": 303,
                "payment_id": 603,
                "is_fraud_ring": False,
                "ring_id": pd.NA,
            },
        ])

        # 2. Create raw edges
        edges_df = pd.DataFrame([
            {"account_a": 0, "account_b": 1, "edge_type": "shared_device", "identifier_value": 100},
            {"account_a": 0, "account_b": 1, "edge_type": "shared_ip", "identifier_value": 200},
            {"account_a": 1, "account_b": 2, "edge_type": "shared_payment", "identifier_value": 500},
        ])

        acc_csv = tmp_path / "test_accounts.csv"
        edges_csv = tmp_path / "test_edges.csv"
        graph_out = tmp_path / "test_graph.gpickle"

        accounts_df.to_csv(acc_csv, index=False)
        edges_df.to_csv(edges_csv, index=False)

        # 3. Build graph
        G = build_graph(accounts_csv=acc_csv, edges_csv=edges_csv, output_path=graph_out)

        # 4. Verify graph structure
        assert G.number_of_nodes() == 4
        assert G.number_of_edges() == 2

        # Verify node features
        assert G.nodes[0]["account_age_days"] == 120
        assert G.nodes[0]["is_fraud_ring"] is True
        assert G.nodes[0]["ring_id"] == 1
        assert G.nodes[2]["ring_id"] is None
        assert G.nodes[3]["transaction_velocity"] == 1.0

        # Verify edges and accumulated edge types
        assert G.has_edge(0, 1)
        assert set(G[0][1]["edge_types"]) == {"shared_device", "shared_ip"}
        assert G[0][1]["weight"] > 0

        assert G.has_edge(1, 2)
        assert G[1][2]["edge_types"] == ["shared_payment"]

        # Isolated account 3 should have degree 0
        assert G.degree(3) == 0
        assert not G.has_edge(0, 3)
        assert not G.has_edge(1, 3)
        assert not G.has_edge(2, 3)

        # Verify graph-level metadata
        assert G.graph["num_nodes"] == 4
        assert G.graph["num_edges"] == 2
        assert G.graph["num_connected_components"] == 2  # {0,1,2} and {3}

        # Verify persistence and loading
        loaded_G = load_graph(graph_out)
        assert loaded_G.number_of_nodes() == 4
        assert loaded_G.number_of_edges() == 2

    def test_evidentiary_pruning_drops_single_weak_edges(self, tmp_path):
        """
        Verify that when FILTER_SINGLE_WEAK_EDGES is enabled, isolated single shared_ip
        and single shared_address edges are dropped, while single device/payment are kept.
        """
        accounts_df = pd.DataFrame([
            {"account_id": 0, "account_age_days": 100, "transaction_velocity": 2.0, "avg_order_value": 500.0, "refund_rate": 0.0, "promo_usage_rate": 0.0, "is_fraud_ring": False, "ring_id": pd.NA},
            {"account_id": 1, "account_age_days": 100, "transaction_velocity": 2.0, "avg_order_value": 500.0, "refund_rate": 0.0, "promo_usage_rate": 0.0, "is_fraud_ring": False, "ring_id": pd.NA},
            {"account_id": 2, "account_age_days": 100, "transaction_velocity": 2.0, "avg_order_value": 500.0, "refund_rate": 0.0, "promo_usage_rate": 0.0, "is_fraud_ring": False, "ring_id": pd.NA},
            {"account_id": 3, "account_age_days": 100, "transaction_velocity": 2.0, "avg_order_value": 500.0, "refund_rate": 0.0, "promo_usage_rate": 0.0, "is_fraud_ring": False, "ring_id": pd.NA},
            {"account_id": 4, "account_age_days": 100, "transaction_velocity": 2.0, "avg_order_value": 500.0, "refund_rate": 0.0, "promo_usage_rate": 0.0, "is_fraud_ring": False, "ring_id": pd.NA},
        ])

        edges_df = pd.DataFrame([
            {"account_a": 0, "account_b": 1, "edge_type": "shared_ip", "identifier_value": 101},       # single weak -> pruned
            {"account_a": 1, "account_b": 2, "edge_type": "shared_address", "identifier_value": 102},  # single weak -> pruned
            {"account_a": 2, "account_b": 3, "edge_type": "shared_device", "identifier_value": 103},   # single strong -> kept
            {"account_a": 3, "account_b": 4, "edge_type": "shared_payment", "identifier_value": 104},  # single strong -> kept
        ])

        acc_csv = tmp_path / "acc.csv"
        edges_csv = tmp_path / "edges.csv"
        graph_out = tmp_path / "g.gpickle"
        accounts_df.to_csv(acc_csv, index=False)
        edges_df.to_csv(edges_csv, index=False)

        G = build_graph(accounts_csv=acc_csv, edges_csv=edges_csv, output_path=graph_out)
        assert not G.has_edge(0, 1), "Single shared_ip edge should be pruned"
        assert not G.has_edge(1, 2), "Single shared_address edge should be pruned"
        assert G.has_edge(2, 3), "Single shared_device edge should be preserved"
        assert G.has_edge(3, 4), "Single shared_payment edge should be preserved"
        assert G.number_of_edges() == 2

    def test_multi_identifier_boost_scaling(self, tmp_path):
        """
        Verify that edges sharing multiple identifier types receive an exponential boost factor.
        """
        accounts_df = pd.DataFrame([
            {"account_id": 0, "account_age_days": 100, "transaction_velocity": 2.0, "avg_order_value": 500.0, "refund_rate": 0.0, "promo_usage_rate": 0.0, "is_fraud_ring": True, "ring_id": 1},
            {"account_id": 1, "account_age_days": 100, "transaction_velocity": 2.0, "avg_order_value": 500.0, "refund_rate": 0.0, "promo_usage_rate": 0.0, "is_fraud_ring": True, "ring_id": 1},
            {"account_id": 2, "account_age_days": 100, "transaction_velocity": 2.0, "avg_order_value": 500.0, "refund_rate": 0.0, "promo_usage_rate": 0.0, "is_fraud_ring": True, "ring_id": 1},
            {"account_id": 3, "account_age_days": 100, "transaction_velocity": 2.0, "avg_order_value": 500.0, "refund_rate": 0.0, "promo_usage_rate": 0.0, "is_fraud_ring": True, "ring_id": 1},
        ])

        # (0,1) shares device + ip (2 types) -> boost 1.5^1 = 1.5
        # (2,3) shares device + ip + payment (3 types) -> boost 1.5^2 = 2.25
        edges_df = pd.DataFrame([
            {"account_a": 0, "account_b": 1, "edge_type": "shared_device", "identifier_value": 201},
            {"account_a": 0, "account_b": 1, "edge_type": "shared_ip", "identifier_value": 202},
            {"account_a": 2, "account_b": 3, "edge_type": "shared_device", "identifier_value": 203},
            {"account_a": 2, "account_b": 3, "edge_type": "shared_ip", "identifier_value": 204},
            {"account_a": 2, "account_b": 3, "edge_type": "shared_payment", "identifier_value": 205},
        ])

        acc_csv = tmp_path / "acc.csv"
        edges_csv = tmp_path / "edges.csv"
        graph_out = tmp_path / "g.gpickle"
        accounts_df.to_csv(acc_csv, index=False)
        edges_df.to_csv(edges_csv, index=False)

        G = build_graph(accounts_csv=acc_csv, edges_csv=edges_csv, output_path=graph_out)
        assert G.has_edge(0, 1)
        assert G.has_edge(2, 3)
        assert len(G[0][1]["edge_types"]) == 2
        assert len(G[2][3]["edge_types"]) == 3
        # Weight on 3-type link should be significantly higher than 2-type link
        assert G[2][3]["weight"] > G[0][1]["weight"]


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

    def test_perfect_match(self, tmp_path):
        """A predicted cluster that exactly matches a ground-truth ring → TP=1."""
        from evaluation.metrics import match_clusters_to_rings

        tmp = tmp_path / "test_ring_labels.csv"
        self._make_ring_labels_csv({0: [1, 2, 3, 4]}, tmp)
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

    def test_no_match_below_threshold(self, tmp_path):
        """A predicted cluster below threshold → not flagged → FN=1."""
        from evaluation.metrics import match_clusters_to_rings

        tmp = tmp_path / "test_ring_labels.csv"
        self._make_ring_labels_csv({0: [1, 2, 3, 4]}, tmp)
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

    def test_false_positive(self, tmp_path):
        """A flagged cluster that doesn't match any ring → FP=1."""
        from evaluation.metrics import match_clusters_to_rings

        tmp = tmp_path / "test_ring_labels.csv"
        self._make_ring_labels_csv({0: [1, 2, 3, 4]}, tmp)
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


# ---------------------------------------------------------------------------
# Tests: FastAPI Endpoints (ASGI Integration)
# ---------------------------------------------------------------------------

class ASGIResponse:
    def __init__(self, status_code: int, body_bytes: bytes, headers: list):
        self.status_code = status_code
        self.body = body_bytes
        self.headers = {k.decode("latin1") if isinstance(k, bytes) else k: v.decode("latin1") if isinstance(v, bytes) else v for k, v in headers}

    def json(self):
        return json.loads(self.body.decode("utf-8")) if self.body else {}


class ASGIClient:
    """Zero-dependency ASGI TestClient for FastAPI that runs full middleware/routing."""

    def __init__(self, asgi_app):
        self.app = asgi_app

    def request(self, method: str, path: str, params: dict = None, headers: dict = None) -> ASGIResponse:
        import urllib.parse
        clean_path = path.split("?")[0]
        qs = path.split("?")[1].encode() if "?" in path else b""
        if params:
            qs = urllib.parse.urlencode(params).encode()

        raw_headers = [(b"host", b"testserver"), (b"user-agent", b"pytest")]
        if headers:
            for k, v in headers.items():
                raw_headers.append((k.lower().encode("latin1"), str(v).encode("latin1")))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method.upper(),
            "path": clean_path,
            "raw_path": clean_path.encode(),
            "query_string": qs,
            "headers": raw_headers,
            "client": ("127.0.0.1", 50000),
            "server": ("testserver", 80),
            "scheme": "http",
            "app": self.app,
        }

        status_code = 500
        response_headers = []
        response_body = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            nonlocal status_code, response_headers, response_body
            if message["type"] == "http.response.start":
                status_code = message["status"]
                response_headers = message.get("headers", [])
            elif message["type"] == "http.response.body":
                response_body.append(message.get("body", b""))

        async def _call():
            await self.app(scope, receive, send)

        asyncio.run(_call())
        return ASGIResponse(status_code, b"".join(response_body), response_headers)

    def get(self, path: str, params: dict = None, headers: dict = None) -> ASGIResponse:
        return self.request("GET", path, params, headers)


class TestAPIEndpoints:
    """FastAPI integration tests for all endpoints + /health + /config + CORS + 503 failure paths"""

    @pytest.fixture
    def client(self):
        return ASGIClient(app)

    def test_root(self, client):
        res = client.get("/")
        assert res.status_code == 200
        data = res.json()
        assert data["service"] == "ARGUS API"
        assert data["version"] == "1.0.0"
        assert data["health"] == "/health"

    def test_health_endpoint(self, client):
        res = client.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert "status" in data
        assert "pipeline_ready" in data
        assert data["service"] == "ARGUS API"
        assert data["version"] == "1.0.0"

    def test_cors_allowed_origin(self, client):
        # http://localhost:5173 is in ALLOWED_ORIGINS by default
        res = client.get("/health", headers={"origin": "http://localhost:5173"})
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"

    def test_cors_rejected_origin(self, client):
        # Arbitrary unauthorized origin should NOT receive CORS allow header
        res = client.get("/health", headers={"origin": "http://unauthorized-evil-domain.com"})
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") is None

    def test_config_endpoint(self, client):
        res = client.get("/config")
        assert res.status_code == 200
        data = res.json()
        assert data["iou_match_threshold"] == cfg.IOU_MATCH_THRESHOLD
        assert data["fp_cost_per_account_usd"] == cfg.FP_COST_PER_ACCOUNT_USD
        assert data["edge_weights"] == cfg.EDGE_WEIGHTS
        assert data["scorer_weights"] == cfg.SCORER_WEIGHTS
        assert data["louvain_resolution"] == cfg.LOUVAIN_RESOLUTION

    def test_clusters_endpoint(self, client):
        res = client.get("/clusters?threshold=0.35&limit=10")
        assert res.status_code == 200
        data = res.json()
        assert "total" in data
        assert "clusters" in data
        assert "threshold" in data
        assert isinstance(data["clusters"], list)
        if data["clusters"]:
            c = data["clusters"][0]
            required_keys = {
                "community_id", "size", "risk_score", "risk_tier",
                "top_edge_types", "density", "avg_refund_rate",
                "avg_promo_usage_rate", "young_account_fraction"
            }
            assert required_keys.issubset(set(c.keys()))
            assert c["risk_score"] >= 0.35
            assert c["risk_tier"] in ("high", "medium", "low")
            assert isinstance(c["top_edge_types"], list)

    def test_clusters_endpoint_matching_known_fixture(self, client, monkeypatch, tmp_path):
        """Verify /clusters correctly filters and shapes output from a known fixture."""
        known_clusters = [
            {
                "community_id": 10,
                "size": 5,
                "risk_score": 0.85,
                "members": [1, 2, 3, 4, 5],
                "features": {
                    "density": 0.9,
                    "avg_refund_rate": 0.4,
                    "avg_promo_usage_rate": 0.5,
                    "young_account_fraction": 0.8,
                    "avg_transaction_velocity": 8.0,
                    "edge_type_diversity": 0.75,
                },
                "evidence": [
                    {"account_a": 1, "account_b": 2, "shared_identifiers": ["shared_device"], "combined_weight": 1.0}
                ]
            },
            {
                "community_id": 20,
                "size": 2,
                "risk_score": 0.20,
                "members": [6, 7],
                "features": {"density": 0.1, "avg_refund_rate": 0.01, "avg_promo_usage_rate": 0.02, "young_account_fraction": 0.0},
                "evidence": []
            }
        ]
        fixture_file = tmp_path / "mock_clusters.json"
        with open(fixture_file, "w") as f:
            json.dump(known_clusters, f)

        monkeypatch.setattr(cfg, "BASELINE_RESULTS_JSON", fixture_file)

        # Query with threshold 0.50 -> should return only community 10
        res = client.get("/clusters?threshold=0.50")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 1
        assert len(data["clusters"]) == 1
        c = data["clusters"][0]
        assert c["community_id"] == 10
        assert c["size"] == 5
        assert c["risk_score"] == 0.85
        assert c["risk_tier"] == "high"
        assert c["density"] == 0.9
        assert c["avg_refund_rate"] == 0.4
        assert c["top_edge_types"] == ["shared_device"]

    def test_cluster_detail_and_graph(self, client):
        res = client.get("/clusters?threshold=0.35&limit=1")
        assert res.status_code == 200
        data = res.json()
        if data["clusters"]:
            cid = data["clusters"][0]["community_id"]
            # Test detail
            detail_res = client.get(f"/clusters/{cid}")
            assert detail_res.status_code == 200
            detail = detail_res.json()
            assert detail["community_id"] == cid
            assert "features" in detail
            assert "evidence" in detail
            assert "members" in detail

            # Test graph
            graph_res = client.get(f"/clusters/{cid}/graph")
            assert graph_res.status_code == 200
            graph = graph_res.json()
            assert graph["community_id"] == cid
            assert "elements" in graph
            assert isinstance(graph["elements"], list)

    def test_cluster_not_found_404(self, client):
        res = client.get("/clusters/999999999")
        assert res.status_code == 404
        assert "not found" in res.json()["detail"].lower()

        graph_res = client.get("/clusters/999999999/graph")
        assert graph_res.status_code == 404
        assert "not found" in graph_res.json()["detail"].lower()

    def test_metrics_endpoint(self, client):
        res = client.get("/metrics")
        assert res.status_code == 200
        data = res.json()
        assert "model" in data
        assert "thresholds" in data
        for thr_key, thr_data in data["thresholds"].items():
            assert "score_threshold" in thr_data
            assert "iou_threshold" in thr_data
            assert "precision" in thr_data
            assert "recall" in thr_data
            assert "f1" in thr_data
            assert "true_positives" in thr_data
            assert "false_positives" in thr_data
            assert "false_negatives" in thr_data

    def test_metrics_endpoint_matching_known_fixture(self, client, monkeypatch, tmp_path):
        """Verify /metrics returns real computed values matching a known small fixture."""
        known_fixture = {
            "model": "baseline_test",
            "thresholds": {
                "0.5": {
                    "score_threshold": 0.5,
                    "iou_threshold": 0.5,
                    "num_flagged_clusters": 5,
                    "num_ground_truth_rings": 10,
                    "true_positives": 4,
                    "false_positives": 1,
                    "false_negatives": 6,
                    "precision": 0.8,
                    "recall": 0.4,
                    "f1": 0.5333,
                    "matched_pairs": [
                        {"predicted_community_id": 1, "matched_ring_id": 101, "iou": 0.85, "predicted_size": 4, "ground_truth_size": 4}
                    ],
                    "unmatched_predicted_community_ids": [2],
                    "unmatched_ground_truth_ring_ids": [102, 103, 104, 105, 106, 107],
                }
            }
        }
        fixture_file = tmp_path / "mock_metrics.json"
        with open(fixture_file, "w") as f:
            json.dump(known_fixture, f)

        monkeypatch.setattr(cfg, "METRICS_REPORT_JSON", fixture_file)
        res = client.get("/metrics")
        assert res.status_code == 200
        data = res.json()
        assert data["model"] == "baseline_test"
        assert data["thresholds"]["0.5"]["precision"] == 0.8
        assert data["thresholds"]["0.5"]["recall"] == 0.4
        assert data["thresholds"]["0.5"]["true_positives"] == 4
        assert data["thresholds"]["0.5"]["false_positives"] == 1
        assert data["thresholds"]["0.5"]["false_negatives"] == 6
        assert len(data["thresholds"]["0.5"]["matched_pairs"]) == 1
        assert data["thresholds"]["0.5"]["matched_pairs"][0]["iou"] == 0.85

    def test_fp_cost_endpoint(self, client):
        res = client.get("/fp-cost")
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)
        if data:
            row = data[0]
            assert "threshold" in row
            assert "precision" in row
            assert "estimated_fp_cost_usd" in row

    def test_dataset_stats_endpoint(self, client):
        res = client.get("/dataset-stats")
        assert res.status_code == 200
        data = res.json()
        assert "total_accounts" in data
        assert "fraud_ring_accounts" in data
        assert "fraud_ring_pct" in data
        assert "dataset_label" in data

    def test_503_when_pipeline_output_missing(self, client, monkeypatch):
        """
        Verify the system fails loudly with HTTP 503 and clear actionable message
        when pipeline output files are absent.
        """
        non_existent_path = Path("outputs/_non_existent_file_for_test.json")

        # Monkeypatch BASELINE_RESULTS_JSON
        monkeypatch.setattr(cfg, "BASELINE_RESULTS_JSON", non_existent_path)
        res = client.get("/clusters")
        assert res.status_code == 503
        assert "not found" in res.json()["detail"].lower()
        assert "run 'python run_pipeline.py'" in res.json()["detail"].lower()

        # Monkeypatch METRICS_REPORT_JSON
        monkeypatch.setattr(cfg, "METRICS_REPORT_JSON", non_existent_path)
        res_m = client.get("/metrics")
        assert res_m.status_code == 503
        assert "not found" in res_m.json()["detail"].lower()

        # Monkeypatch FP_COST_TABLE_CSV
        monkeypatch.setattr(cfg, "FP_COST_TABLE_CSV", non_existent_path)
        res_fp = client.get("/fp-cost")
        assert res_fp.status_code == 503
        assert "not found" in res_fp.json()["detail"].lower()

        # Monkeypatch ACCOUNTS_CSV
        monkeypatch.setattr(cfg, "ACCOUNTS_CSV", non_existent_path)
        res_ds = client.get("/dataset-stats")
        assert res_ds.status_code == 503
        assert "not found" in res_ds.json()["detail"].lower()

