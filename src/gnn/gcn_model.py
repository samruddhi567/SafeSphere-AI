"""
SafeSphere AI – GCN / GraphSAGE Model
Graph Neural Network that predicts worker safety risk scores
based on the proximity graph of workers and PPE compliance.

Two architectures are provided:
  1. GCNRiskModel   – lightweight GCN (2 layers)
  2. SAGERiskModel  – GraphSAGE (better for large, sparse graphs)
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.data import Data
from torch_geometric.nn import GCNConv, SAGEConv, global_mean_pool


class GCNRiskModel(nn.Module):
    """
    2-layer GCN that outputs a per-node risk score in [0, 1].

    Input features per node (6-dim):
        [heart_rate_norm, spo2_norm, has_helmet, has_vest, zone_enc, is_worker]
    """

    def __init__(self, in_channels: int = 6, hidden: int = 32, out_channels: int = 1) -> None:
        super().__init__()
        self.conv1 = GCNConv(in_channels, hidden)
        self.conv2 = GCNConv(hidden, hidden)
        self.head  = nn.Linear(hidden, out_channels)

    def forward(self, data: Data) -> torch.Tensor:
        x, edge_index = data.x, data.edge_index
        x = F.relu(self.conv1(x, edge_index))
        x = F.dropout(x, p=0.3, training=self.training)
        x = F.relu(self.conv2(x, edge_index))
        x = self.head(x)
        return torch.sigmoid(x).squeeze(-1)    # (N,) risk scores in [0, 1]


class SAGERiskModel(nn.Module):
    """
    GraphSAGE model for risk prediction.
    Better suited for large industrial sites with many workers.
    """

    def __init__(self, in_channels: int = 6, hidden: int = 64, out_channels: int = 1) -> None:
        super().__init__()
        self.conv1 = SAGEConv(in_channels, hidden)
        self.conv2 = SAGEConv(hidden, hidden)
        self.conv3 = SAGEConv(hidden, hidden // 2)
        self.head  = nn.Linear(hidden // 2, out_channels)
        self.bn1   = nn.BatchNorm1d(hidden)
        self.bn2   = nn.BatchNorm1d(hidden)

    def forward(self, data: Data) -> torch.Tensor:
        x, edge_index = data.x, data.edge_index
        x = F.relu(self.bn1(self.conv1(x, edge_index)))
        x = F.relu(self.bn2(self.conv2(x, edge_index)))
        x = F.relu(self.conv3(x, edge_index))
        x = self.head(x)
        return torch.sigmoid(x).squeeze(-1)


class RiskPredictor:
    """
    High-level wrapper around GCN/GraphSAGE for inference.

    Usage::

        predictor = RiskPredictor(architecture="sage")
        graph = WorkerGraphBuilder().build(workers)
        risk_scores = predictor.predict(graph)
    """

    def __init__(
        self,
        architecture: str = "sage",   # "gcn" | "sage"
        model_path: str | None = None,
        in_channels: int = 6,
        hidden: int = 64,
    ) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        if architecture == "gcn":
            self.model = GCNRiskModel(in_channels=in_channels, hidden=hidden)
        else:
            self.model = SAGERiskModel(in_channels=in_channels, hidden=hidden)

        if model_path:
            state = torch.load(model_path, map_location=self.device)
            self.model.load_state_dict(state)

        self.model.to(self.device)
        self.model.eval()

    @torch.no_grad()
    def predict(self, graph: Data) -> list[float]:
        """
        Predict risk scores for each node in the graph.

        Returns:
            List of float risk scores in [0, 1], one per node.
        """
        if graph is None or graph.num_nodes == 0:
            return []
        graph = graph.to(self.device)
        scores = self.model(graph)
        return scores.cpu().tolist()

    def predict_with_ids(self, graph: Data) -> list[dict]:
        """Return risk scores paired with node IDs."""
        scores = self.predict(graph)
        node_ids = getattr(graph, "node_ids", [f"node_{i}" for i in range(len(scores))])
        return [
            {"node_id": nid, "risk_score": round(s, 4)}
            for nid, s in zip(node_ids, scores)
        ]
