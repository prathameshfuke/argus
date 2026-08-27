"""
ARGUS Configuration
===================
All constants, hyperparameters, and file paths for the ARGUS pipeline.
Edit this file to tune the system; no magic numbers live elsewhere.
"""

import os
from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).parent
DATA_DIR = Path(os.getenv("ARGUS_DATA_DIR", ROOT_DIR / "data"))
OUTPUTS_DIR = Path(os.getenv("ARGUS_OUTPUTS_DIR", ROOT_DIR / "outputs"))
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

# Server and deployment settings
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))

# Allowed CORS origins
_raw_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
ALLOWED_ORIGINS = (
    [o.strip() for o in _raw_origins.split(",") if o.strip()]
    if _raw_origins and _raw_origins != "*"
    else ["*"]
)

# Rate limiting
RATE_LIMIT_DEFAULT = os.getenv("RATE_LIMIT_DEFAULT", "60/minute")

# Automatic pipeline generation on startup if outputs are missing
AUTO_RUN_PIPELINE_ON_STARTUP = os.getenv(
    "AUTO_RUN_PIPELINE_ON_STARTUP", "true"
).lower() in ("true", "1", "yes")

# Dataset scale
NUM_ACCOUNTS = 50_000
NUM_TRANSACTIONS = 200_000
NUM_FRAUD_RINGS = 50

# Fraud ring size distribution (min, max accounts per ring)
RING_SIZE_MIN = 4
RING_SIZE_MAX = 20

# Random seed for reproducibility
RANDOM_SEED = 42

# Shared identifier pool sizes (must be >> NUM_ACCOUNTS so legitimate accounts rarely collide)
NUM_DEVICES = 200_000
NUM_IPS = 100_000
NUM_ADDRESSES = 150_000
NUM_PAYMENT_INSTR = 180_000

# Fraud ring injection parameters
RING_SHARED_DEVICE_PROB = 0.85
RING_SHARED_IP_PROB = 0.75
RING_SHARED_ADDRESS_PROB = 0.65
RING_SHARED_PAYMENT_PROB = 0.80

# Behavioral signature of ring accounts vs normal baselines
RING_REFUND_RATE_MEAN = 0.35
RING_PROMO_USAGE_RATE_MEAN = 0.55
RING_VELOCITY_MULTIPLIER = 2.5
RING_ACCOUNT_AGE_MAX_DAYS = 90

# Probability distribution over how many identifier types a ring shares: [1-type, 2-type, 3-type, 4-type]
RING_IDENT_TYPE_PROBS = [0.15, 0.35, 0.35, 0.15]

# Graph construction edge weights
EDGE_WEIGHTS = {
    "shared_device": 1.5,
    "shared_payment": 1.5,
    "shared_ip": 0.6,
    "shared_address": 0.4,
}

MIN_SHARED_TO_EDGE = 1
USE_IDF_EDGE_WEIGHTS = True
FILTER_SINGLE_WEAK_EDGES = True
MULTI_IDENTIFIER_BOOST = 1.5

# Residual re-detection pass
RUN_RESIDUAL_REDETECTION = True

# Louvain community detection
LOUVAIN_RESOLUTION = 1.0
LOUVAIN_SEED = RANDOM_SEED

# Baseline cluster risk scorer weights (must sum to 1.0)
SCORER_WEIGHTS = {
    "density": 0.30,
    "avg_refund_rate": 0.25,
    "avg_promo_usage_rate": 0.20,
    "avg_transaction_velocity": 0.10,
    "young_account_fraction": 0.10,
    "edge_type_diversity": 0.05,
}

MIN_CLUSTER_SIZE = 3

# Evaluation
IOU_MATCH_THRESHOLD = 0.5
EVAL_THRESHOLDS = [0.35, 0.46, 0.50]
FP_COST_PER_ACCOUNT_USD = 25.0

# Optional GNN (GraphSAGE) hyperparameters
GNN_HIDDEN_CHANNELS = 64
GNN_NUM_LAYERS = 2
GNN_DROPOUT = 0.3
GNN_LEARNING_RATE = 1e-3
GNN_WEIGHT_DECAY = 5e-4
GNN_EPOCHS = 100
GNN_BATCH_SIZE = 512

NODE_FEATURE_COLS = [
    "account_age_days",
    "transaction_velocity",
    "avg_order_value",
    "refund_rate",
    "promo_usage_rate",
]

# Account feature distributions for legitimate population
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

# Visualization settings
VIZ_NODE_COLORS = {
    "high_risk": "#FF4B4B",
    "medium_risk": "#FFA500",
    "low_risk": "#4CAF50",
    "unknown": "#9E9E9E",
}

VIZ_HIGH_RISK_THRESHOLD = 0.48
VIZ_MEDIUM_RISK_THRESHOLD = 0.35

VIZ_EDGE_COLORS = {
    "shared_device": "#E91E63",
    "shared_payment": "#9C27B0",
    "shared_ip": "#2196F3",
    "shared_address": "#FF9800",
}
