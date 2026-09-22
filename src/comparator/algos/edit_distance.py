"""
Edit Distance Concept Based Comparision
the complete comparision is done using exact string match, not embeddings, or even fuzzy

 this doesn't work almost all the time as it is straight up the worst logic, 
"""

from typing import Any, Dict, List, Tuple
import networkx as nx
from src.utils.embedding_model import EmbeddingModel


class EditDistanceComparision:
    def __init__(
        self,
        process_a: dict[str, Any],
        process_b: dict[str, Any],
        node_match_threshold: float = 0.5,
        edge_match_threshold: float = 0.5,
    ):
        """
        Structurally compare two processes using a greedy, edit-distance-like approach.

        Args:
            process_a: Process schema dict with "entities" and "flows".
            process_b: Process schema dict with "entities" and "flows".
            node_match_threshold: Minimum similarity to count a node match (default 0.5).
            edge_match_threshold: Minimum similarity to count an edge match (default 0.5).
        """
        self.process_a = process_a
        self.process_b = process_b
        self.node_match_threshold = node_match_threshold
        self.edge_match_threshold = edge_match_threshold

        # embedding is not yet added,
        self.model = EmbeddingModel.get_instance()


    

    def _schema_to_graph(self, schema: Dict[str, Any]) -> nx.DiGraph:
        """
        Convert a process schema to a directed graph with attributes on nodes and edges.
        """
        G = nx.DiGraph()
        for entity in schema.get("entities", []):
            if "id" in entity:
                G.add_node(entity["id"], **entity)
        for flow in schema.get("flows", []):
            frm = flow.get("from")
            to = flow.get("to")
            if frm is not None and to is not None:
                G.add_edge(frm, to, **flow)
        return G

    def _node_similarity(self, n1: Dict[str, Any], n2: Dict[str, Any]) -> float:
        
        # TODO: add more checks for better similarity
        score = 0.0
        if n1.get("type") == n2.get("type"):
            score += 1.0
        if n1.get("role_type") == n2.get("role_type"):
            score += 1.0
        if n1.get("risk_rating") == n2.get("risk_rating"):
            score += 1.0
        return score / 3.0

    def _edge_similarity(self, e1: Dict[str, Any], e2: Dict[str, Any]) -> float:
        """
        Edge similarity: exact equality on 'flow_type' → 1.0 else 0.0.
        """
        return 1.0 if e1.get("flow_type") == e2.get("flow_type") else 0.0

    

    def _compute_node_ed(self, graph_a: nx.DiGraph, graph_b: nx.DiGraph) -> Dict[str, Any]:
        matched_nodes: List[Tuple[str, str, float]] = []
        unmatched_a_nodes: List[str] = []
        unmatched_b_nodes: List[str] = list(graph_b.nodes)
        node_ed_score: float = 0.0

        for node_a in graph_a.nodes:
            best_match = None
            best_score = 0.0
            for node_b in graph_b.nodes:
                sim = self._node_similarity(graph_a.nodes[node_a], graph_b.nodes[node_b])
                if sim > best_score:
                    best_score = sim
                    best_match = node_b
            
            if best_score > self.node_match_threshold and best_match is not None:
                matched_nodes.append((node_a, best_match, best_score))
                if best_match in unmatched_b_nodes:
                    unmatched_b_nodes.remove(best_match)
            else:
                unmatched_a_nodes.append(node_a)
            
            node_ed_score += (1.0 - best_score)

        return {
            "matched_nodes": matched_nodes,
            "unique_nodes_in_A": unmatched_a_nodes,
            "unique_nodes_in_B": unmatched_b_nodes,
            "node_ed_score": node_ed_score,
        }

    def _compute_edge_ed(self, graph_a: nx.DiGraph, graph_b: nx.DiGraph) -> Dict[str, Any]:
        matched_edges: List[Tuple[Tuple[str, str], Tuple[str, str], float]] = []
        unmatched_a_edges: List[Tuple[str, str]] = []
        unmatched_b_edges: List[Tuple[str, str]] = list(graph_b.edges)
        edge_ed_score: float = 0.0

        for edge_a in graph_a.edges:
            best_match = None
            best_score = 0.0
            for edge_b in graph_b.edges:
                sim = self._edge_similarity(graph_a.edges[edge_a], graph_b.edges[edge_b])
                if sim > best_score:
                    best_score = sim
                    best_match = edge_b
            
            if best_score > self.edge_match_threshold and best_match is not None:
                matched_edges.append((edge_a, best_match, best_score))
                if best_match in unmatched_b_edges:
                    unmatched_b_edges.remove(best_match)
            else:
                unmatched_a_edges.append(edge_a)
            
            edge_ed_score += (1.0 - best_score)

        return {
            "matched_edges": matched_edges,
            "unique_edges_in_A": unmatched_a_edges,
            "unique_edges_in_B": unmatched_b_edges,
            "edge_ed_score": edge_ed_score,
        }

    

    def compare(self) -> Any:

        graph_a = self._schema_to_graph(self.process_a)
        graph_b = self._schema_to_graph(self.process_b)

        node_res = self._compute_node_ed(graph_a, graph_b)
        edge_res = self._compute_edge_ed(graph_a, graph_b)

        
        ed_score_total = float(node_res["node_ed_score"]) + float(edge_res["edge_ed_score"])

        return {
                "matched_nodes": node_res["matched_nodes"],
                "unique_nodes_in_A": node_res["unique_nodes_in_A"],
                "unique_nodes_in_B": node_res["unique_nodes_in_B"],
                "matched_edges": edge_res["matched_edges"],
                "unique_edges_in_A": edge_res["unique_edges_in_A"],
                "unique_edges_in_B": edge_res["unique_edges_in_B"],
                "ed_score": ed_score_total,
            }
        