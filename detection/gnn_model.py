"""
ARGUS GNN Model — GraphSAGE-based Fraud Ring Detector (Stretch Goal)
=====================================================================
Converts the shared-identifier graph to a PyTorch Geometric Data object,
trains a 2-layer GraphSAGE model on labeled fraud-ring nodes, and produces
per-community risk scores benchmarked against the Louvain baseline.

Pipeline
--------
1. Load the NetworkX graph + accounts CSV
2. Convert to PyG Data with node features and binary node labels
3. Time-based train/test split (by account_age_days — older accounts in train)
4. Train GraphSAGE with weighted cross-entropy (class imbalance)
5. Compute per-community embedding (mean pooling over members)
6. Score each community with an MLP head
7. Evaluate at ring level using the same IoU harness as the baseline

Dependencies
------------
    pip install torch torch-geometric
"""

import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazy imports — only required when this module is actually used
# ---------------------------------------------------------------------------
try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    from torch_geometric.data import Data
    from torch_geometric.nn import SAGEConv
    from torch_geometric.utils import from_networkx
    _TORCH_AVAILABLE = True
except ImportError:
    _TORCH_AVAILABLE = False
    log.warning(
        "PyTorch or PyTorch Geometric not installed. "
        "Install with: pip install torch torch-geometric\n"
        "The GNN stretch goal requires these packages."
    )


# ---------------------------------------------------------------------------
# Graph → PyG Conversion
# ---------------------------------------------------------------------------

def build_pyg_data(G, accounts_csv: Path = cfg.ACCOUNTS_CSV) -> "Data":
    """
    Convert the NetworkX graph to a PyTorch Geometric Data object.

    Node ordering is determined by G.nodes() (insertion order in Python 3.7+).
    Node features are read from *accounts_csv* and aligned by account_id.

    Returns
    -------
    data : torch_geometric.data.Data
        - x            : (N, num_features) float32 node feature matrix
        - edge_index   : (2, E) long tensor
        - edge_weight  : (E,) float32 edge weights
        - y            : (N,) long binary labels (1 = fraud ring member)
        - node_ids     : list of account_ids in node order
    """
    if not _TORCH_AVAILABLE:
        raise RuntimeError("PyTorch Geometric not installed.")

    accounts = pd.read_csv(accounts_csv)
    accounts = accounts.set_index("account_id")

    node_ids = list(G.nodes())
    node_id_to_idx = {nid: i for i, nid in enumerate(node_ids)}

    # Build feature matrix
    feature_rows = []
    labels = []
    for nid in node_ids:
        row = accounts.loc[nid]
        feature_rows.append([float(row[col]) for col in cfg.NODE_FEATURE_COLS])
        labels.append(1 if row["is_fraud_ring"] else 0)

    x = torch.tensor(feature_rows, dtype=torch.float32)

    # Normalise features (min-max per column)
    x_min = x.min(dim=0).values
    x_max = x.max(dim=0).values
    x = (x - x_min) / (x_max - x_min + 1e-8)

    y = torch.tensor(labels, dtype=torch.long)

    # Build edge_index and edge_weight
    src_list, dst_list, weight_list = [], [], []
    for u, v, data in G.edges(data=True):
        u_idx = node_id_to_idx[u]
        v_idx = node_id_to_idx[v]
        w = float(data.get("weight", 1.0))
        # Undirected: add both directions
        src_list += [u_idx, v_idx]
        dst_list += [v_idx, u_idx]
        weight_list += [w, w]

    edge_index = torch.tensor([src_list, dst_list], dtype=torch.long)
    edge_weight = torch.tensor(weight_list, dtype=torch.float32)

    data = Data(x=x, edge_index=edge_index, edge_attr=edge_weight, y=y)
    data.node_ids = node_ids
    return data


# ---------------------------------------------------------------------------
# GraphSAGE Model
# ---------------------------------------------------------------------------


if _TORCH_AVAILABLE:
    class GraphSAGEClassifier(nn.Module):
        """
        2-layer GraphSAGE encoder followed by an MLP classification head.

        Architecture
        ------------
        Input → SAGEConv(hidden) → ReLU → Dropout
              → SAGEConv(hidden) → ReLU → Dropout
              → Linear(hidden, 2) → log_softmax
        """

        def __init__(
            self,
            in_channels: int,
            hidden_channels: int = cfg.GNN_HIDDEN_CHANNELS,
            num_layers: int = cfg.GNN_NUM_LAYERS,
            dropout: float = cfg.GNN_DROPOUT,
        ):
            super().__init__()
            self.convs = nn.ModuleList()
            self.dropout = dropout

            for i in range(num_layers):
                in_ch = in_channels if i == 0 else hidden_channels
                self.convs.append(SAGEConv(in_ch, hidden_channels))

            self.classifier = nn.Linear(hidden_channels, 2)

        def forward(self, x, edge_index):
            for conv in self.convs:
                x = conv(x, edge_index)
                x = F.relu(x)
                x = F.dropout(x, p=self.dropout, training=self.training)
            return F.log_softmax(self.classifier(x), dim=1)

        def embed(self, x, edge_index):
            """Return node embeddings (before the classifier head)."""
            for conv in self.convs:
                x = conv(x, edge_index)
                x = F.relu(x)
            return x
else:
    class GraphSAGEClassifier:  # type: ignore[no-redef]
        """Stub class — only instantiated when _TORCH_AVAILABLE is True."""
        def __init__(self, *args, **kwargs):
            raise RuntimeError(
                "GraphSAGEClassifier requires PyTorch and PyTorch Geometric.\n"
                "Install with: pip install torch torch-geometric\n"
                "Or skip the GNN stage with: python run_pipeline.py --skip-gnn"
            )




# ---------------------------------------------------------------------------
# Training
# ---------------------------------------------------------------------------

def _time_based_split(data: "Data", accounts_csv: Path = cfg.ACCOUNTS_CSV):
    """
    Time-based split: accounts with age > median go into the train mask;
    younger (more recently created) accounts go into the test mask.
    This avoids leakage across accounts created close together.
    """
    accounts = pd.read_csv(accounts_csv).set_index("account_id")
    ages = [accounts.loc[nid, "account_age_days"] for nid in data.node_ids]
    median_age = float(np.median(ages))

    train_mask = torch.tensor([a >= median_age for a in ages], dtype=torch.bool)
    test_mask = ~train_mask
    return train_mask, test_mask


def train_gnn(
    data: "Data",
    accounts_csv: Path = cfg.ACCOUNTS_CSV,
    model_output_path: Path = cfg.OUTPUTS_DIR / "gnn_model.pt",
) -> tuple["GraphSAGEClassifier", "Data"]:
    """
    Train the GraphSAGE classifier on the fraud-ring node classification task.

    Parameters
    ----------
    data             : PyG Data object from build_pyg_data()
    accounts_csv     : used for time-based split
    model_output_path: where to save the trained model state dict

    Returns
    -------
    model : trained GraphSAGEClassifier
    data  : same Data object with train_mask and test_mask attached
    """
    if not _TORCH_AVAILABLE:
        raise RuntimeError("PyTorch Geometric not installed.")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    log.info("Training on device: %s", device)

    train_mask, test_mask = _time_based_split(data, accounts_csv)
    data.train_mask = train_mask
    data.test_mask = test_mask
    data = data.to(device)

    # Handle class imbalance: weight the fraud class higher
    num_legit = int((data.y[train_mask] == 0).sum())
    num_fraud = int((data.y[train_mask] == 1).sum())
    class_weight = torch.tensor(
        [1.0, num_legit / max(num_fraud, 1)], dtype=torch.float32
    ).to(device)

    model = GraphSAGEClassifier(
        in_channels=data.x.size(1),
        hidden_channels=cfg.GNN_HIDDEN_CHANNELS,
        num_layers=cfg.GNN_NUM_LAYERS,
        dropout=cfg.GNN_DROPOUT,
    ).to(device)

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=cfg.GNN_LEARNING_RATE,
        weight_decay=cfg.GNN_WEIGHT_DECAY,
    )

    log.info(
        "Starting training: %d epochs, lr=%.4f, class_weight=[%.2f, %.2f]",
        cfg.GNN_EPOCHS, cfg.GNN_LEARNING_RATE, *class_weight.cpu().tolist(),
    )

    best_val_loss = float("inf")
    for epoch in range(1, cfg.GNN_EPOCHS + 1):
        model.train()
        optimizer.zero_grad()
        out = model(data.x, data.edge_index)
        loss = F.nll_loss(out[data.train_mask], data.y[data.train_mask], weight=class_weight)
        loss.backward()
        optimizer.step()

        if epoch % 10 == 0 or epoch == 1:
            model.eval()
            with torch.no_grad():
                val_out = model(data.x, data.edge_index)
                val_loss = F.nll_loss(
                    val_out[data.test_mask],
                    data.y[data.test_mask],
                    weight=class_weight,
                ).item()
                pred = val_out[data.test_mask].argmax(dim=1)
                acc = (pred == data.y[data.test_mask]).float().mean().item()
            log.info(
                "Epoch %3d | train_loss=%.4f | val_loss=%.4f | val_acc=%.4f",
                epoch, loss.item(), val_loss, acc,
            )
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                torch.save(model.state_dict(), model_output_path)

    log.info("Training complete. Best model saved to %s", model_output_path)
    return model, data


# ---------------------------------------------------------------------------
# Inference: Score Communities
# ---------------------------------------------------------------------------

def score_communities_with_gnn(
    model: "GraphSAGEClassifier",
    data: "Data",
    communities: list[dict],
) -> list[dict]:
    """
    Attach GNN-derived risk scores to each community.

    Strategy: mean-pool node embeddings within a community, then use the
    classifier head's fraud probability as the community risk score.

    Returns
    -------
    communities with an added 'gnn_risk_score' key.
    """
    if not _TORCH_AVAILABLE:
        raise RuntimeError("PyTorch Geometric not installed.")

    device = next(model.parameters()).device
    model.eval()

    node_id_to_idx = {nid: i for i, nid in enumerate(data.node_ids)}

    with torch.no_grad():
        embeddings = model.embed(data.x.to(device), data.edge_index.to(device))
        # Fraud probability: softmax over the classifier output
        logits = model.classifier(embeddings)
        fraud_prob = torch.softmax(logits, dim=1)[:, 1]  # class 1 = fraud

    results = []
    for comm in communities:
        member_indices = [
            node_id_to_idx[m] for m in comm["members"] if m in node_id_to_idx
        ]
        if not member_indices:
            gnn_score = 0.0
        else:
            member_probs = fraud_prob[member_indices]
            gnn_score = float(member_probs.mean().cpu())

        updated = dict(comm)
        updated["gnn_risk_score"] = round(gnn_score, 4)
        # Use GNN score as the primary risk_score for downstream evaluation
        updated["risk_score"] = updated["gnn_risk_score"]
        results.append(updated)

    results.sort(key=lambda x: x["risk_score"], reverse=True)
    return results


# ---------------------------------------------------------------------------
# Full GNN Pipeline
# ---------------------------------------------------------------------------

def run_gnn_pipeline(
    graph_path: Path = cfg.GRAPH_PICKLE,
    baseline_results_path: Path = cfg.BASELINE_RESULTS_JSON,
    gnn_results_path: Path = cfg.GNN_RESULTS_JSON,
) -> list[dict]:
    """
    End-to-end GNN pipeline:
    1. Load graph + convert to PyG
    2. Train GraphSAGE
    3. Score communities using GNN
    4. Save results

    Returns
    -------
    GNN-scored community list.
    """
    if not _TORCH_AVAILABLE:
        raise RuntimeError(
            "Cannot run GNN pipeline: PyTorch or PyTorch Geometric not installed.\n"
            "Install with:\n"
            "  pip install torch==2.6.0 torch-geometric==2.8.0.post1\n"
            "Or install from the bundled GNN requirements file:\n"
            "  pip install -r requirements-gnn.txt\n"
            "Or skip the GNN stage entirely:\n"
            "  python run_pipeline.py --skip-gnn"
        )

    from data.graph_builder import load_graph

    log.info("Loading graph ...")
    G = load_graph(graph_path)

    log.info("Converting graph to PyG format ...")
    data = build_pyg_data(G)

    model, data = train_gnn(data)

    log.info("Loading baseline community structure ...")
    with open(baseline_results_path) as f:
        communities = json.load(f)

    log.info("Scoring %d communities with GNN ...", len(communities))
    gnn_results = score_communities_with_gnn(model, data, communities)

    gnn_results_path.parent.mkdir(parents=True, exist_ok=True)
    with open(gnn_results_path, "w") as f:
        json.dump(gnn_results, f, indent=2)
    log.info("GNN results saved to %s", gnn_results_path)

    return gnn_results


if __name__ == "__main__":
    run_gnn_pipeline()
