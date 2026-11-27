"""
SafeSphere AI – GNN Worker Graph Builder
Constructs a spatial proximity graph of workers and safety equipment
from GPS and camera detection data. Nodes = workers/objects, edges =
proximity relationships. Used as input to GCN/GraphSAGE.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

import torch
from torch_geometric.data import Data


@dataclass
class WorkerNode:
    node_id:    str
    node_type:  str       # "worker" | "helmet" | "vest" | "camera_zone"
    latitude:   float = 0.0
    longitude:  float = 0.0
    heart_rate: int   = 0
    spo2:       float = 100.0
    has_helmet: bool  = True
    has_vest:   bool  = True
    zone:       str   = ""
    feature_vec: list[float] = field(default_factory=list)


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return distance in metres between two lat/lon coordinates."""
    R = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class WorkerGraphBuilder:
    """
    Build a PyTorch Geometric graph from a list of worker readings
    and PPE detection results.

    The graph captures:
      - Node features: heart_rate, spo2, has_helmet, has_vest, zone encoding
      - Edges:  workers within *proximity_m* metres are connected

    Returns:
      torch_geometric.data.Data with:
        x          – (N, F) node feature tensor
        edge_index – (2, E) edge connectivity (COO format)
        node_ids   – list of node identifier strings
    """

    ZONE_MAP = {"Zone-A": 0, "Zone-B": 1, "Zone-C": 2, "Zone-D": 3}

    def __init__(self, proximity_m: float = 10.0) -> None:
        """
        Args:
            proximity_m: maximum distance (metres) to create an edge between nodes.
        """
        self.proximity_m = proximity_m

    def build(self, workers: list[WorkerNode]) -> Optional[Data]:
        """
        Build the proximity graph.

        Args:
            workers: list of WorkerNode instances.

        Returns:
            PyG Data object or None if fewer than 2 nodes.
        """
        if len(workers) < 2:
            return None

        node_ids:  list[str]        = []
        x_rows:    list[list[float]]= []
        edge_src:  list[int]        = []
        edge_dst:  list[int]        = []

        # Build node features
        for w in workers:
            node_ids.append(w.node_id)
            zone_enc = self.ZONE_MAP.get(w.zone, -1) / 4.0   # normalised
            x_rows.append([
                w.heart_rate / 200.0,           # normalised HR
                w.spo2 / 100.0,                 # SpO2
                1.0 if w.has_helmet else 0.0,
                1.0 if w.has_vest   else 0.0,
                zone_enc,
                1.0 if w.node_type == "worker" else 0.0,
            ])

        # Build edges (undirected, proximity-based)
        n = len(workers)
        for i in range(n):
            for j in range(i + 1, n):
                dist = haversine_distance(
                    workers[i].latitude, workers[i].longitude,
                    workers[j].latitude, workers[j].longitude,
                )
                if dist <= self.proximity_m:
                    edge_src.extend([i, j])
                    edge_dst.extend([j, i])

        x          = torch.tensor(x_rows, dtype=torch.float)
        edge_index = torch.tensor([edge_src, edge_dst], dtype=torch.long)

        graph = Data(x=x, edge_index=edge_index)
        graph.node_ids = node_ids   # custom attribute
        return graph
