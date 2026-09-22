"""
Common Sub-Process Flows (structural comparison)
Extends NodeEdgeAttributeComparision to discover multiple common subgraphs
between two BPMN-like process definitions, using the existing node mapping
and matched flows.
"""

from typing import Any, Dict, List, Tuple, Set , Optional
from collections import defaultdict, deque
from statistics import mean
from src.comparator.algos import NodeEdgeAttributeComparision


class CommonSubProcessFlows(NodeEdgeAttributeComparision):
    def __init__(
        self,
        process_a: Dict[str, Any],
        process_b: Dict[str, Any],
        min_nodes: int = 2,
        min_edges: int = 1,
        strict_edge_match: bool = False,
        process_a_id: Optional[str] = None,
        process_b_id: Optional[str] = None,
    ):
        """
        Discover common subprocess flows (structural) between two processes.
        """
        super().__init__(process_a, process_b, process_a_id, process_b_id)
        self.min_nodes = min_nodes
        self.min_edges = min_edges
        self.strict_edge_match = strict_edge_match

        self._entity_idx_a = self._index_entities(self.process_a)
        self._entity_idx_b = self._index_entities(self.process_b)
        self._flow_idx_a = self._index_flows(self.process_a)
        self._flow_idx_b = self._index_flows(self.process_b)

    def _index_entities(self, p: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        return {e["id"]: e for e in p.get("entities", [])}

    def _index_flows(self, p: Dict[str, Any]) -> Dict[Tuple[str, str], List[Dict[str, Any]]]:
        idx: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)
        for f in p.get("flows", []):
            key = (f["from"], f["to"])
            idx[key].append(f)
        return idx

    def _get_flow_obj(
        self,
        flow_idx: Dict[Tuple[str, str], List[Dict[str, Any]]],
        from_id: str,
        to_id: str,
        flow_type: str,
        condition_label: str,
    ) -> Dict[str, Any] | None:
        """
        Resolve the exact flow in the process by (from,to,flow_type,condition_label).
        Returns None if not found (or multiple ambiguous, in which case first exact match is used).
        """
        candidates = flow_idx.get((from_id, to_id), [])
        for f in candidates:
            if f.get("flow_type", "") != flow_type:
                continue
            if (f.get("condition_label", "") or "") != (condition_label or ""):
                continue
            return f
        # No exact match; optionally relax if strict_edge_match=False
        if not self.strict_edge_match:
            for f in candidates:
                # Relaxed: require flow_type equality; ignore condition_label differences
                if f.get("flow_type", "") == flow_type:
                    return f
        return None

    def _edge_list_from_similar(self, similar_flows: List[Dict[str, Any]]) -> List[Tuple[str, str]]:
        """
        Return list of (from,to) for A-process matched edges.
        """
        edges = []
        for pair in similar_flows:
            p1e = pair["p1_edge"]
            edges.append((p1e["from"], p1e["to"]))
        return edges


    def _build_undirected_adj(self, edges: List[Tuple[str, str]]) -> Dict[str, Set[str]]:
        """
        Build undirected adjacency for component discovery from directed edges.
        """
        # TODO: fix: Nodes that are attached to similar nodes are also captured.
        adj: Dict[str, Set[str]] = defaultdict(set)
        for u, v in edges:
            adj[u].add(v)
            adj[v].add(u)
        return adj

    def _connected_components(self, adj: Dict[str, Set[str]]) -> List[Set[str]]:
        """
        BFS over undirected adjacency to find connected components.
        As NodeEdgeAttribute Matching only gives similar edges and similar mappings, but doesn't give similar flows
        """
        seen: Set[str] = set()
        comps: List[Set[str]] = []

        for node in adj.keys():
            if node in seen:
                continue
            comp = set()
            q = deque([node])
            seen.add(node)
            while q:
                x = q.popleft()
                comp.add(x)
                for y in adj[x]:
                    if y not in seen:
                        seen.add(y)
                        q.append(y)
            comps.append(comp)
        return comps

    def _has_cycle(self, directed_edges: List[Tuple[str, str]], nodes_subset: Set[str]) -> bool:
        """
        Detect cycles via DFS on subset of nodes. Typical BPMN graphs are DAG-like,
        but we implement a generic cycle check.
        """
        adj: Dict[str, List[str]] = defaultdict(list)
        for u, v in directed_edges:
            if u in nodes_subset and v in nodes_subset:
                adj[u].append(v)

        # 0 = unvisited, 1 = visiting, 2 = visited
        state: Dict[str, int] = {n: 0 for n in nodes_subset}

        def dfs(u: str) -> bool:
            state[u] = 1
            for v in adj[u]:
                if state[v] == 1:
                    return True
                if state[v] == 0 and dfs(v):
                    return True
            state[u] = 2
            return False

        for n in nodes_subset:
            if state[n] == 0 and dfs(n):
                return True
        return False

    def _shape_signature(self, nodes: Set[str], directed_edges: List[Tuple[str, str]]) -> str:
        """
        Rough structure classification: path / branch / gateway / cyclic.
        """
        if self._has_cycle(directed_edges, nodes):
            return "cyclic"

        deg_in = defaultdict(int)
        deg_out = defaultdict(int)
        for u, v in directed_edges:
            if u in nodes and v in nodes:
                deg_out[u] += 1
                deg_in[v] += 1

        # Path: all nodes have in<=1 and out<=1 and exactly (len-1) edges
        edges_in_comp = [(u, v) for u, v in directed_edges if u in nodes and v in nodes]
        if len(edges_in_comp) == max(0, len(nodes) - 1):
            if all(deg_in[n] <= 1 and deg_out[n] <= 1 for n in nodes):
                return "linear_path"

        # Branch: any node with out-degree >= 2
        if any(deg_out[n] >= 2 for n in nodes):
            return "branched"

        return "general"


    def find_common_subprocess_flows(self) -> List[Dict[str, Any]]:
        """
        Returns a list of common subgraphs discovered between the two processes.
        """
        base_result = super().compare()
        mapping_list: List[Dict[str, Any]] = base_result["entity_mapping"]
        similar_flows: List[Dict[str, Any]] = base_result["similar_edges"]

        if not similar_flows:
            return []

        # Use p1_step_id and p2_step_id
        map_a_to_b: Dict[str, str] = {m["p1_step_id"]: m["p2_step_id"] for m in mapping_list}
        map_a_score: Dict[str, float] = {m["p1_step_id"]: m["score"] for m in mapping_list}


        # 2) Componentize the matched edges over A's nodes
        a_directed_edges = [(p["p1_edge"]["from"], p["p1_edge"]["to"]) for p in similar_flows]
        a_undirected_adj = self._build_undirected_adj(a_directed_edges)
        components = self._connected_components(a_undirected_adj)

        # 3) Build subgraphs per component
        subgraphs: List[Dict[str, Any]] = []
        for comp_nodes_a in components:
            # Filter edges in this component (A)
            comp_edges_a = [
                (u, v) for (u, v) in a_directed_edges if u in comp_nodes_a and v in comp_nodes_a
            ]

            if len(comp_nodes_a) < self.min_nodes or len(comp_edges_a) < self.min_edges:
                continue  # too small

            # Corresponding B nodes via mapping
            comp_nodes_b = []
            for a_id in comp_nodes_a:
                b_id = map_a_to_b.get(a_id)
                if b_id is not None:
                    comp_nodes_b.append(b_id)
            comp_nodes_b = list(set(comp_nodes_b))

            # Corresponding B edges using similar_flows pairing (exact one-to-one already)
            comp_pairs = [
                p for p in similar_flows
                if p["p1_edge"]["from"] in comp_nodes_a and p["p1_edge"]["to"] in comp_nodes_a
            ]
            comp_edges_b = [(p["p2_edge"]["from"], p["p2_edge"]["to"]) for p in comp_pairs]

            # Regulatory flags and exact flow objects for enrichment
            regulatory_exception_count_a = 0
            regulatory_exception_count_b = 0
            regulatory_tags_a: Set[str] = set()
            regulatory_tags_b: Set[str] = set()

            # for p in comp_pairs:
            #     a_from = p["p1_edge"]["from"]
            #     a_to = p["p1_edge"]["to"]
            #     a_ftype = p["p1_edge"]["flow_type"]
            #     a_clabel = p["p1_edge"]["condition_label"]

            #     b_from = p["p2_edge"]["from"]
            #     b_to = p["p2_edge"]["to"]
            #     b_ftype = p["p2_edge"]["flow_type"]
            #     b_clabel = p["p2_edge"]["condition_label"]

                # a_flow_obj = self._get_flow_obj(self._flow_idx_a, a_from, a_to, a_ftype, a_clabel)
                # b_flow_obj = self._get_flow_obj(self._flow_idx_b, b_from, b_to, b_ftype, b_clabel)

                # if a_flow_obj:
                #     if a_flow_obj.get("regulatory_exception_flag", False):
                #         regulatory_exception_count_a += 1
                # if b_flow_obj:
                #     if b_flow_obj.get("regulatory_exception_flag", False):
                #         regulatory_exception_count_b += 1

            # Structure summary & stats
            shape = self._shape_signature(set(comp_nodes_a), a_directed_edges)
            type_counts = defaultdict(int)
            lane_set = set()
            risk_counts = defaultdict(int)
            gateway_types_present = set()

            for a_id in comp_nodes_a:
                ent = self._entity_idx_a.get(a_id)
                if not ent:
                    continue
                t = ent.get("type", "")
                type_counts[t] += 1
                lane = ent.get("lane")
                if lane:
                    lane_set.add(lane)
                risk = ent.get("risk_rating")
                if risk:
                    risk_counts[risk] += 1
                if t in {"exclusive_gateway", "parallel_gateway", "decision_point"}:
                    gateway_types_present.add(t)
                tag = ent.get("regulatory_tag")
                if tag:
                    regulatory_tags_a.add(tag)

            for b_id in comp_nodes_b:
                ent = self._entity_idx_b.get(b_id)
                if not ent:
                    continue
                tag = ent.get("regulatory_tag")
                if tag:
                    regulatory_tags_b.add(tag)

            # Node-level similarity average for component
            node_scores = [map_a_score.get(a_id, 0.0) for a_id in comp_nodes_a]
            node_similarity_avg = round(mean(node_scores), 4) if node_scores else 0.0

            # Flow-type distribution in component
            flow_type_counts = defaultdict(int)
            for p in comp_pairs:
                flow_type_counts[p["p1_edge"]["flow_type"]] += 1

            # Build output subgraph object
            subgraph = {
                "score": node_similarity_avg,
                "size": {
                    "nodes_a": len(comp_nodes_a),
                    "nodes_b": len(comp_nodes_b),
                    "edges": len(comp_edges_a),
                },
                "a_nodes": sorted(list(comp_nodes_a)),
                "b_nodes": sorted(list(comp_nodes_b)),
                "a_edges": [{"from": u, "to": v} for (u, v) in comp_edges_a],
                "b_edges": [{"from": u, "to": v} for (u, v) in comp_edges_b],
                "mapping_subset": [
    {
        "match_id": next(  # 👈 ADD THIS
            (m["match_id"] for m in mapping_list if m["p1_step_id"] == a_id),
            None
        ),
        "p1_id": self.process_a_id,
        "p1_step_id": a_id,
        "p2_id": self.process_b_id,
        "p2_step_id": map_a_to_b.get(a_id),
        "score": round(map_a_score.get(a_id, 0.0), 4),
    }
    for a_id in sorted(list(comp_nodes_a))
    if map_a_to_b.get(a_id) is not None
        ],
                "structure_summary": {
                    "shape_signature": shape,
                    "gateway_types_present": sorted(list(gateway_types_present)),
                    "type_counts": dict(sorted(type_counts.items(), key=lambda x: x[0])),
                    "lanes": sorted(list(lane_set)),
                    "risk_counts": dict(sorted(risk_counts.items(), key=lambda x: x[0])),
                    "flow_type_counts": dict(sorted(flow_type_counts.items(), key=lambda x: x[0])),
                },
                "regulatory_coverage": {
                    "tags_a": sorted(list(regulatory_tags_a)),
                    "tags_b": sorted(list(regulatory_tags_b)),
                    "exception_flows_a": regulatory_exception_count_a,
                    "exception_flows_b": regulatory_exception_count_b,
                },
            }
            subgraphs.append(subgraph)

        # Sort and cap per requested limit
        subgraphs.sort(key=lambda s: (-s["score"], -s["size"]["edges"], -s["size"]["nodes_a"]))
        
        return subgraphs

