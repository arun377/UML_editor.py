import networkx as nx
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
import matplotlib.pyplot as plt




def plot_node_edge_attribute_matching_comparison(process_a: Dict[str, Any],
                               process_b: Dict[str, Any],
                               mapping: List[Dict[str, Any]],
                               match_threshold: float = 0.7,
                               figsize: tuple = (14, 6),
                               node_size: int = 1600):
    """
    Draw process_a (left) and process_b (right) in a single figure.
    - process_*: BPMN-like dict with "entities" and "flows"
    - mapping: list of {"p1_id": ..., "p2_id": ..., "score": ...}
    - match_threshold: score above which a mapping is considered "matched"
    Returns (fig, ax)
    NOTE: requires `networkx as nx` and `matplotlib.pyplot as plt`.
    """
    # --- Build prefixed graphs to avoid id collisions ---
    def build_prefixed_graph(process, prefix):
        G = nx.DiGraph()
        for e in process.get("entities", []):
            pid = f"{prefix}{e['id']}"
            G.add_node(pid, label=e.get("name", e["id"]))
        for f in process.get("flows", []):
            u = f"{prefix}{f['from']}"
            v = f"{prefix}{f['to']}"
            G.add_edge(u, v, label=f.get('condition_label', ""))
        return G

    G1 = build_prefixed_graph(process_a, "A_")
    G2 = build_prefixed_graph(process_b, "B_")

    # --- Matched sets (with prefix) ---
    matched_pairs = [(m["p1_step_id"], m["p2_step_id"], m.get("score", 0.0)) for m in mapping]
    matched_a = {f"A_{p1}" for p1, p2, s in matched_pairs if s >= match_threshold}
    matched_b = {f"B_{p2}" for p1, p2, s in matched_pairs if s >= match_threshold}

    # --- Compute separate layouts, then offset the second graph to the right ---
    pos1 = nx.spring_layout(G1, seed=42)
    pos2 = nx.spring_layout(G2, seed=42)

    # determine offset (width of pos1) + margin
    xs1 = [x for x, y in pos1.values()] or [0]
    width1 = max(xs1) - min(xs1) if len(xs1) > 1 else 1.0
    x_offset = width1 + 2.0

    pos2 = {n: (x + x_offset, y) for n, (x, y) in pos2.items()}

    # combined positions for drawing
    pos = {**pos1, **pos2}

    # --- Prepare figure/axis ---
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_axis_off()

    # --- Draw nodes: G1 then G2 ---
    nodes_g1 = list(G1.nodes())
    colors_g1 = ['green' if n in matched_a else 'red' for n in nodes_g1]
    nx.draw_networkx_nodes(G1, pos, nodelist=nodes_g1, node_color=colors_g1,
                           node_size=node_size, ax=ax, linewidths=0.8)

    nodes_g2 = list(G2.nodes())
    colors_g2 = ['green' if n in matched_b else 'red' for n in nodes_g2]
    nx.draw_networkx_nodes(G2, pos, nodelist=nodes_g2, node_color=colors_g2,
                           node_size=node_size, ax=ax, linewidths=0.8)

    # --- Draw edges with highlighting if both endpoints are matched ---
    def edge_color_for_edge(u, v, matched_set):
        return 'blue' if (u in matched_set and v in matched_set) else 'lightgray'

    edges_g1 = list(G1.edges())
    edge_colors_g1 = [edge_color_for_edge(u, v, matched_a) for u, v in edges_g1]
    nx.draw_networkx_edges(G1, pos, edgelist=edges_g1, edge_color=edge_colors_g1, arrowsize=18, ax=ax)

    edges_g2 = list(G2.edges())
    edge_colors_g2 = [edge_color_for_edge(u, v, matched_b) for u, v in edges_g2]
    nx.draw_networkx_edges(G2, pos, edgelist=edges_g2, edge_color=edge_colors_g2, arrowsize=18, ax=ax)

    # --- Build a combined graph for labeling (fixes NodeDataView issue) ---
    G_combined = nx.DiGraph()
    G_combined.add_nodes_from(G1.nodes(data=True))
    G_combined.add_nodes_from(G2.nodes(data=True))
    G_combined.add_edges_from(G1.edges(data=True))
    G_combined.add_edges_from(G2.edges(data=True))

    # --- Labels for nodes (use the human label) ---
    labels = {n: d.get('label', n) for n, d in G_combined.nodes(data=True)}
    nx.draw_networkx_labels(G_combined, pos, labels=labels, font_size=8, ax=ax)

    # --- Edge labels (condition_label) ---
    edge_labels = {}
    for u, v, d in list(G1.edges(data=True)) + list(G2.edges(data=True)):
        lbl = d.get('label', "")
        if lbl:
            edge_labels[(u, v)] = lbl
    if edge_labels:
        nx.draw_networkx_edge_labels(G_combined, pos, edge_labels=edge_labels, font_size=6, ax=ax)

    # --- Draw faint cross-links between matched node pairs (visual connector) ---
    match_map = {f"A_{p1}": f"B_{p2}" for p1, p2, s in matched_pairs if s >= match_threshold}
    for a_pref, b_pref in match_map.items():
        if a_pref in pos and b_pref in pos:
            x1, y1 = pos[a_pref]
            x2, y2 = pos[b_pref]
            ax.plot([x1, x2], [y1, y2], linestyle='--', linewidth=0.8, color='orange', alpha=0.6, zorder=0)

    # --- Annotations / Titles ---
    xs_left = [x for n, (x, y) in pos.items() if n.startswith("A_")]
    xs_right = [x for n, (x, y) in pos.items() if n.startswith("B_")]
    if xs_left:
        x_center_left = (max(xs_left) + min(xs_left)) / 2.0
        ax.text(x_center_left, 1.02, "Process A", horizontalalignment='center',
                fontsize=12, fontweight='bold', va='bottom', transform=ax.transAxes)
    if xs_right:
        ax.text(0.78, 1.02, "Process B", horizontalalignment='center',
                fontsize=12, fontweight='bold', va='bottom', transform=ax.transAxes)

    plt.tight_layout()
    plt.show()
    return fig, ax


def plot_ed_comparison():
    """
    No plotting as the comparision itself is worse
    """
    pass 


def plot_common_subprocess_flows(
    common_subgraphs: List[Dict[str, Any]],
    process_a: Optional[Dict[str, Any]] = None,
    process_b: Optional[Dict[str, Any]] = None,
    max_rows: int = 8,
    figsize: Optional[Tuple[float, float]] = None,
    show: bool = True,
    node_label_key: str = "name",   # use 'name' field for labels if available
    annotate_edges: bool = True,    # add edge labels if processes are provided
    seed: int = 42,
):

    def index_entities(proc: Optional[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        if not proc:
            return {}
        return {e["id"]: e for e in proc.get("entities", [])}

    def index_flows(proc: Optional[Dict[str, Any]]) -> Dict[Tuple[str, str], List[Dict[str, Any]]]:
        idx = defaultdict(list)
        if not proc:
            return idx
        for f in proc.get("flows", []):
            key = (f["from"], f["to"])
            idx[key].append(f)
        return idx

    def node_label(ent: Optional[Dict[str, Any]], node_id: str) -> str:
        if not ent:
            return node_id
        val = ent.get(node_label_key)
        lane = ent.get("lane")
        if val and lane:
            return f"{val}\n[{lane}]"
        if val:
            return str(val)
        if lane:
            return f"{node_id}\n[{lane}]"
        return node_id

    def risk_color(ent: Optional[Dict[str, Any]]) -> str:
        # default neutral
        default = "#9aa0a6"  # gray
        if not ent:
            return default
        mapping = {
            "Low": "#2e7d32",       # green
            "Medium": "#f9a825",    # amber
            "High": "#fb8c00",      # orange
            "Critical": "#c62828",  # red
        }
        return mapping.get(ent.get("risk_rating"), default)

    def type_shape(ent: Optional[Dict[str, Any]]) -> str:
        # Matplotlib shapes allowed: 'o','s','D','^','v','<','>','p','h','8'
        if not ent:
            return 'o'
        t = ent.get("type", "")
        if t in {"task", "user_task", "service_task", "manual_check", "audit_step", "risk_control"}:
            return 'o'  # circle
        if t in {"exclusive_gateway", "parallel_gateway"}:
            return 's'  # square
        if t in {"decision_point"}:
            return 'D'  # diamond
        if t in {"start_event"}:
            return '^'  # triangle up
        if t in {"end_event"}:
            return 'v'  # triangle down
        return 'o'

    def edge_annotation(flows_idx: Dict[Tuple[str, str], List[Dict[str, Any]]], u: str, v: str) -> str:
        items = flows_idx.get((u, v), [])
        if not items:
            return ""
        # Prefer condition_label, fallback to flow_type
        # If multiple, pick the first non-empty label; else join unique flow_types.
        for f in items:
            lbl = f.get("condition_label")
            if lbl:
                return str(lbl)
        types = list({f.get("flow_type", "") for f in items if f.get("flow_type")})
        return types[0] if types else ""

    # --------- prepare ---------
    if not common_subgraphs:
        fig = plt.figure(figsize=(8, 2))
        plt.text(0.5, 0.5, "No common subgraphs to plot.", ha='center', va='center')
        plt.axis('off')
        if show:
            plt.show()
        return fig

    # Cap rows
    subgraphs = common_subgraphs[:max_rows]
    rows = len(subgraphs)
    cols = 2

    if figsize is None:
        # Width per panel ~6, height per row ~3.2
        figsize = (12, max(3.2 * rows, 3.2))

    ent_a = index_entities(process_a)
    ent_b = index_entities(process_b)
    flows_a = index_flows(process_a)
    flows_b = index_flows(process_b)

    fig, axes = plt.subplots(nrows=rows, ncols=cols, figsize=figsize)
    if rows == 1:
        # axes might be 1D in this case
        axes = [axes] if cols == 1 else [axes[0], axes[1]]

    # Alternate row background to give table feel
    for r in range(rows):
        for c in range(cols):
            ax = axes[r][c] if rows > 1 else axes[c]
            # light zebra striping
            if r % 2 == 0:
                ax.set_facecolor("#f7f7f7")
            else:
                ax.set_facecolor("#ffffff")
            ax.set_axis_off()

    # --------- draw per subgraph ---------
    for i, sg in enumerate(subgraphs):
        # A panel
        a_ax = axes[i][0] if rows > 1 else axes[0]
        b_ax = axes[i][1] if rows > 1 else axes[1]

        a_nodes = sg.get("a_nodes", [])
        b_nodes = sg.get("b_nodes", [])
        a_edges = [(e["from"], e["to"]) for e in sg.get("a_edges", [])]
        b_edges = [(e["from"], e["to"]) for e in sg.get("b_edges", [])]

        # Build graphs
        GA = nx.DiGraph()
        GA.add_nodes_from(a_nodes)
        GA.add_edges_from(a_edges)

        GB = nx.DiGraph()
        GB.add_nodes_from(b_nodes)
        GB.add_edges_from(b_edges)

        # Attempt layered layout if 'sequence' is available
        def compute_pos(G, entities_idx):
            # If sequence attribute exists, use it for multipartite layout
            seqs = {}
            for n in G.nodes():
                ent = entities_idx.get(n)
                if ent and isinstance(ent.get("sequence"), int):
                    seqs[n] = ent["sequence"]
            if seqs and len(seqs) == len(G.nodes()):
                for n, s in seqs.items():
                    G.nodes[n]["layer"] = s
                pos = nx.multipartite_layout(G, subset_key="layer", align="vertical", scale=2.0)
            else:
                # Spring fallback, consistent seed
                pos = nx.spring_layout(G, seed=seed, k=0.7)
            return pos

        posA = compute_pos(GA, ent_a)
        posB = compute_pos(GB, ent_b)

        # Group nodes by shape and draw with color per risk
        def draw_nodes(ax, G, pos, entities_idx):
            # Build groups
            shape_groups = defaultdict(list)
            colors = {}
            labels = {}
            for n in G.nodes():
                ent = entities_idx.get(n)
                s = type_shape(ent)
                shape_groups[s].append(n)
                colors[n] = risk_color(ent)
                labels[n] = node_label(ent, n)

            # Draw each shape group
            for s, nodes in shape_groups.items():
                nx.draw_networkx_nodes(
                    G, pos, nodelist=nodes, node_shape=s, node_size=950,
                    node_color=[colors[n] for n in nodes], edgecolors="#222222", ax=ax
                )
            # Labels
            nx.draw_networkx_labels(G, pos, labels=labels, font_size=8, ax=ax)

        def draw_edges(ax, G, pos, flows_idx, annotate: bool):
            nx.draw_networkx_edges(
                G, pos, arrowstyle='-|>', arrowsize=16, width=1.6, edge_color="#4a4a4a", ax=ax
            )
            if annotate:
                # Build edge label dict
                elbls = {}
                for (u, v) in G.edges():
                    txt = edge_annotation(flows_idx, u, v)
                    if txt:
                        elbls[(u, v)] = txt
                if elbls:
                    nx.draw_networkx_edge_labels(G, pos, edge_labels=elbls, font_size=7, label_pos=0.5, ax=ax)

        draw_nodes(a_ax, GA, posA, ent_a)
        draw_edges(a_ax, GA, posA, flows_a, annotate_edges and (process_a is not None))

        draw_nodes(b_ax, GB, posB, ent_b)
        draw_edges(b_ax, GB, posB, flows_b, annotate_edges and (process_b is not None))

        # Row headers/titles
        score = sg.get("score", 0.0)
        size = sg.get("size", {})
        shape_sig = sg.get("structure_summary", {}).get("shape_signature", "general")
        lanes = sg.get("structure_summary", {}).get("lanes", [])
        reg_cov = sg.get("regulatory_coverage", {})
        exc_a = reg_cov.get("exception_flows_a", 0)
        exc_b = reg_cov.get("exception_flows_b", 0)

        # Format lane summary and type counts
        type_counts = sg.get("structure_summary", {}).get("type_counts", {})
        type_summary = ", ".join(f"{t}:{cnt}" for t, cnt in sorted(type_counts.items()))
        lane_summary = ", ".join(lanes) if lanes else "—"

        # Titles
        a_ax.set_title(
            f"Subgraph #{i+1} — A\n"
            f"score={score:.3f} | nodes={size.get('nodes_a', len(a_nodes))} | edges={size.get('edges', len(a_edges))}\n"
            f"shape={shape_sig} | lanes={lane_summary}\n"
            f"types: {type_summary} | exceptions={exc_a}",
            fontsize=9, loc='left'
        )
        b_ax.set_title(
            f"Subgraph #{i+1} — B\n"
            f"score={score:.3f} | nodes={size.get('nodes_b', len(b_nodes))} | edges={size.get('edges', len(b_edges))}\n"
            f"shape={shape_sig} | lanes={lane_summary}\n"
            f"types: {type_summary} | exceptions={exc_b}",
            fontsize=9, loc='left'
        )

    fig.suptitle("Common Sub-Process Flows — A vs B (row-wise)", fontsize=12, y=0.995)
    fig.tight_layout(rect=[0, 0, 0.96, 0.97])

    if show:
        plt.show()

    return fig
