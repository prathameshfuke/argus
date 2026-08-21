"""
ARGUS Configuration
===================
All constants, hyperparameters, and file paths for the ARGUS pipeline.
Edit this file to tune the system; no magic numbers live elsewhere.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).parent
DATA_DIR = ROOT_DIR / "data"
OUTPUTS_DIR = ROOT_DIR / "outputs"
CLUSTER_VIZ_DIR = OUTPUTS_DIR / "clusters"

# Raw data files
ACCOUNTS_CSV = OUTPUTS_DIR / "accounts.csv"
TRANSACTIONS_CSV = OUTPUTS_DIR / "transactions.csv"
EDGES_RAW_CSV = OUTPUTS_DIR / "edges_raw.csv"
RING_LABELS_CSV = OUTPUTS_DIR / "ring_labels.csv"

# Graph artifact
GRAPH_PICKLE = OUTPUTS_DIR / "graph.gpickle"

# Results
BASELINE_RESULTS_JSON = OUTPUTS_DIR / "baseline_results.json"
METRICS_REPORT_JSON = OUTPUTS_DIR / "metrics_report.json"
FP_COST_TABLE_CSV = OUTPUTS_DIR / "fp_cost_table.csv"
GNN_RESULTS_JSON = OUTPUTS_DIR / "gnn_results.json"

# ---------------------------------------------------------------------------
# Dataset Scale
# ---------------------------------------------------------------------------
NUM_ACCOUNTS = 50_000
NUM_TRANSACTIONS = 200_000
NUM_FRAUD_RINGS = 50

# Fraud ring size distribution (min, max accounts per ring)
RING_SIZE_MIN = 4
RING_SIZE_MAX = 20

# Random seed for reproducibility
RANDOM_SEED = 42

# ---------------------------------------------------------------------------
# Shared-Identifier Pool Sizes
# (how many unique identifiers exist in the synthetic population)
# Pool sizes MUST be >> NUM_ACCOUNTS so legitimate accounts rarely collide
# ---------------------------------------------------------------------------
NUM_DEVICES = 200_000     # unique device fingerprints (4x accounts → very rare sharing)
NUM_IPS = 100_000         # unique IP addresses (2x accounts → rare collisions)
NUM_ADDRESSES = 150_000   # unique billing/shipping addresses (3x accounts)
NUM_PAYMENT_INSTR = 180_000  # unique payment instrument fingerprints (3.6x)

# ---------------------------------------------------------------------------
# Fraud Ring Injection Parameters
# ---------------------------------------------------------------------------
# Probability that two ring members share a given identifier
RING_SHARED_DEVICE_PROB = 0.85
RING_SHARED_IP_PROB = 0.75
RING_SHARED_ADDRESS_PROB = 0.65
RING_SHARED_PAYMENT_PROB = 0.80

# Behavioral signature of ring accounts (vs. legitimate baselines)
RING_REFUND_RATE_MEAN = 0.35       # legitimate mean ≈ 0.05
RING_PROMO_USAGE_RATE_MEAN = 0.55  # legitimate mean ≈ 0.10
RING_VELOCITY_MULTIPLIER = 2.5     # transaction velocity vs. normal
RING_ACCOUNT_AGE_MAX_DAYS = 90     # ring accounts tend to be newer

# ---------------------------------------------------------------------------
# Graph Construction
# ---------------------------------------------------------------------------
# Edge weight per identifier type (higher = stronger evidence)
EDGE_WEIGHTS = {
    "shared_device": 1.0,
    "shared_payment": 0.9,
    "shared_ip": 0.7,
    "shared_address": 0.5,
}

# Minimum number of shared identifiers to create an edge
# (set to 1 to create an edge for any single shared identifier)
MIN_SHARED_TO_EDGE = 1

# ---------------------------------------------------------------------------
# Louvain Community Detection
# ---------------------------------------------------------------------------
LOUVAIN_RESOLUTION = 1.0   # higher → smaller, more numerous communities
LOUVAIN_SEED = RANDOM_SEED

# ---------------------------------------------------------------------------
# Baseline Cluster Risk Scorer
# ---------------------------------------------------------------------------
# Weights for the weighted-sum risk score (must sum to 1.0)
SCORER_WEIGHTS = {
    "density": 0.30,
    "avg_refund_rate": 0.25,
    "avg_promo_usage_rate": 0.20,
    "avg_transaction_velocity": 0.10,
    "young_account_fraction": 0.10,
    "edge_type_diversity": 0.05,
}

# Minimum community size to consider for flagging
MIN_CLUSTER_SIZE = 3

# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
# IoU threshold for matching a predicted cluster to a ground-truth ring
IOU_MATCH_THRESHOLD = 0.5

# Risk-score thresholds to evaluate at (FP cost table columns)
EVAL_THRESHOLDS = [0.3, 0.5, 0.7]

# Estimated cost of wrongly flagging one legitimate account ($)
FP_COST_PER_ACCOUNT_USD = 25.0

# ---------------------------------------------------------------------------
# GNN (GraphSAGE) Hyperparameters
# ---------------------------------------------------------------------------
GNN_HIDDEN_CHANNELS = 64
GNN_NUM_LAYERS = 2
GNN_DROPOUT = 0.3
GNN_LEARNING_RATE = 1e-3
GNN_WEIGHT_DECAY = 5e-4
GNN_EPOCHS = 100
GNN_BATCH_SIZE = 512

# Node feature columns (must match accounts.csv column names)
NODE_FEATURE_COLS = [
    "account_age_days",
    "transaction_velocity",
    "avg_order_value",
    "refund_rate",
    "promo_usage_rate",
]

# ---------------------------------------------------------------------------
# Account Feature Distributions (legitimate population)
# ---------------------------------------------------------------------------
LEGIT_ACCOUNT_AGE_MEAN = 540       # days
LEGIT_ACCOUNT_AGE_STD = 365
LEGIT_TX_VELOCITY_MEAN = 4.0       # transactions/month
LEGIT_TX_VELOCITY_STD = 3.0
LEGIT_AOV_MEAN = 1500.0            # INR
LEGIT_AOV_STD = 800.0
LEGIT_REFUND_RATE_MEAN = 0.05
LEGIT_REFUND_RATE_STD = 0.04
LEGIT_PROMO_RATE_MEAN = 0.10
LEGIT_PROMO_RATE_STD = 0.08

# ---------------------------------------------------------------------------
# Visualization
# ---------------------------------------------------------------------------
# Node color by risk tier
VIZ_NODE_COLORS = {
    "high_risk": "#FF4B4B",      # red
    "medium_risk": "#FFA500",    # orange
    "low_risk": "#4CAF50",       # green
    "unknown": "#9E9E9E",        # grey
}

# Risk tier thresholds
VIZ_HIGH_RISK_THRESHOLD = 0.65
VIZ_MEDIUM_RISK_THRESHOLD = 0.35

# Edge color by type
VIZ_EDGE_COLORS = {
    "shared_device": "#E91E63",
    "shared_payment": "#9C27B0",
    "shared_ip": "#2196F3",
    "shared_address": "#FF9800",
}
