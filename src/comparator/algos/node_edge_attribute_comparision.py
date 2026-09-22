"""
Node Edge Attribute Matching
"""

from typing import Any, Optional
from sklearn.metrics.pairwise import cosine_similarity
from scipy.optimize import linear_sum_assignment
from src.utils.embedding_model import EmbeddingModel
from sentence_transformers import util
import numpy as np
from src.comparator.algos.config.domain_config import BANKING_KEYWORDS  

class NodeEdgeAttributeComparision:
    def __init__(
        self,
        process_a: dict[str, Any],
        process_b: dict[str, Any],
        process_a_id: Optional[str] = None,
        process_b_id: Optional[str] = None,
        similarity_threshold: float = 0.7,  # NEW: Adjustable similarity threshold
        dissimilarity_threshold: float = 0.5,  # NEW: Adjustable dissimilarity threshold
    ):
        """
        Structurally Compare 2 process.
        
        Args:
            process_a: First process JSON object
            process_b: Second process JSON object
            process_a_id: ID of first process (optional)
            process_b_id: ID of second process (optional)
            similarity_threshold: Minimum score for entity matching (default: 0.7)
            dissimilarity_threshold: Maximum score for dissimilarity detection (default: 0.5)
        """
        self.process_a = process_a
        self.process_b = process_b
        self.process_a_id = process_a_id or process_a.get("process_id", "process_a")
        self.process_b_id = process_b_id or process_b.get("process_id", "process_b")
        self.model = EmbeddingModel.get_instance()
        
        # NEW: Store thresholds
        self.similarity_threshold = similarity_threshold
        self.dissimilarity_threshold = dissimilarity_threshold
        
        self.domain_keywords = BANKING_KEYWORDS
        self.domain_vec = self.model.encode(self.domain_keywords, normalize_embeddings=True)
        
    def _embed_texts_with_domain(self, texts: list[str]):
        """
        Domain-weighted embedding strategy (NO vector shifting).
        This avoids global inflation and boosts only domain-relevant matches.

        Returns unmodified embeddings + per-step domain weights.
        """
        # Step embeddings (normalized)
        step_vec = self.model.encode(texts, normalize_embeddings=True)

        # Domain similarities: (num_steps, num_domain_keywords)
        domain_sim = cosine_similarity(step_vec, self.domain_vec)

        # Per-step domain relevance (0..1)
        domain_relevance = domain_sim.max(axis=1)  # shape: (num_steps,)

        # Print debug info
        for i, idx in enumerate(domain_sim.argmax(axis=1)):
            print(f"[DOMAIN] Step {i} → `{BANKING_KEYWORDS[idx]}` (rel={domain_relevance[i]:.4f})")

        return step_vec, domain_relevance

    def get_similarity_details(self, sim_matrix, threshold=None):
        """
        Get details about low similarity matches.
        
        Args:
            sim_matrix: Similarity matrix
            threshold: Threshold for low similarity (uses dissimilarity_threshold if None)
        """
        if threshold is None:
            threshold = self.dissimilarity_threshold  # NEW: Use instance threshold
        
        similarity_details = []

        for i in range(sim_matrix.shape[0]):
            row = sim_matrix[i]

            # keep only similarity < threshold
            low_pairs = [
                (j, float(row[j])) 
                for j in range(len(row)) 
                if float(row[j]) < threshold
            ]

            # Sort by similarity
            low_pairs.sort(key=lambda x: x[1])

            similarity_details.append({
                "p1_index": i,
                "low_similarity_matches": low_pairs
            })

        return similarity_details

    def _entity_as_text(self, entity: dict[str, Any]) -> str:
        parts = []
        for key in [
            "name",
            "original_text",
            "type",
            "lane",
            "role_type",
            "features",
            
            
        ]:
            if key in entity:
                parts.append(str(entity[key]))
        if "requires_compliance_log" in entity:
            parts.append(
                "compliance_required"
                if entity["requires_compliance_log"]
                else "no_compliance"
            )
        return " | ".join(parts)

    def _embed_texts_shared(self, texts1: list[str], texts2: list[str]):
        all_texts = texts1 + texts2
        all_emb = self.model.encode(
            all_texts, convert_to_numpy=True, normalize_embeddings=True
        )
        e1 = all_emb[: len(texts1)]
        e2 = all_emb[len(texts1) :]
        return e1, e2

    def _activity_similarity_score(self, p1: dict[str, Any], p2: dict[str, Any]):
        entities1 = p1.get("entities", [])
        entities2 = p2.get("entities", [])
        ids1 = [a["id"] for a in entities1]
        ids2 = [a["id"] for a in entities2]
        texts1 = [self._entity_as_text(a) for a in entities1]
        texts2 = [self._entity_as_text(a) for a in entities2]

        if len(texts1) == 0 or len(texts2) == 0:
            return 0.0, [], [], None

        emb1, rel1 = self._embed_texts_with_domain(texts1)
        emb2, rel2 = self._embed_texts_with_domain(texts2)

        # Base cosine similarity (0..1)
        base_sim = cosine_similarity(emb1, emb2)

        # Domain weight matrix using outer product: rel1 * rel2
        domain_weight = np.outer(rel1, rel2)  # shape (n1, n2)

        # Final similarity:
        #   good base similarity ↑↑ if relevant to domain
        #   bad similarity stays low
        alpha = 0.1   # adjust boost strength (0.1 recommended)

        sim = base_sim * (1 + alpha * domain_weight)

        # clip to [0,1]
        sim = np.clip(sim, 0, 1)

        print("*" * 80)
        print(f"emb1 {emb1}")
        print("*" * 80)
        print(f"emb2 {emb2}")
        print(f"similarity{sim}")
        
        less_similarity = self.get_similarity_details(sim)  # Uses dissimilarity_threshold
        print("()")
        print(less_similarity)
        
        cost = 1 - sim
        r, c = linear_sum_assignment(cost)
        pairs = [(int(rr), int(cc), float(sim[rr, cc])) for rr, cc in zip(r, c)]

        mapping = []
        dissimilarity_entities = []
        match_sequence = 1  
        
        # NEW: Use instance threshold instead of hardcoded 0.7
        for r_idx, c_idx, s in pairs:
            if s >= self.similarity_threshold:
                mapping.append(
                    {
                        "match_id": match_sequence,
                        "p1_id": self.process_a_id,
                        "p1_step_id": ids1[r_idx],
                        "p2_id": self.process_b_id,
                        "p2_step_id": ids2[c_idx],
                        "score": round(s, 4),
                        "p1_text": texts1[r_idx],
                        "p2_text": texts2[c_idx],
                    }
                )
                match_sequence += 1
            else:
                dissimilarity_entities.append(
                    {
                        "match_id": match_sequence,
                        "p1_id": self.process_a_id,
                        "p1_step_id": ids1[r_idx],
                        "p2_id": self.process_b_id,
                        "p2_step_id": ids2[c_idx],
                        "score": round(s, 4),
                        "p1_text": texts1[r_idx],
                        "p2_text": texts2[c_idx],
                    }
                )
                
        if len(mapping) == 0:
            agg = 0.0
        else:
            total_sim = sum(m["score"] for m in mapping)
            denom = len(mapping)
            agg = total_sim / denom
            
        return agg, mapping, dissimilarity_entities, {
            "sim_matrix": sim,
            "ids1": ids1,
            "ids2": ids2,
            "texts1": texts1,
            "texts2": texts2
        }

    def _edge_similarity_score(
        self, p1: dict[str, Any], p2: dict[str, Any], mapping: list[dict[str, Any]]
    ):
        edges1 = [
            (f["from"], f["to"], f.get("flow_type", ""), f.get("condition_label", ""))
            for f in p1.get("flows", [])
        ]
        edges2 = set(
            (f["from"], f["to"], f.get("flow_type", ""), f.get("condition_label", ""))
            for f in p2.get("flows", [])
        )

        if len(edges1) == 0 and len(edges2) == 0:
            return 1.0, []
        if len(edges1) == 0 or len(edges2) == 0:
            return 0.0, []

        # Use p1_step_id and p2_step_id for mapping
        map_dict = {m["p1_step_id"]: m["p2_step_id"] for m in mapping}
        matched = 0
        similar_edges = []

        def compare(text_a, text_b):
            if not text_a or not text_b:
                return 0.0
            
            emb = self.model.encode([text_a, text_b], convert_to_tensor=True, normalize_embeddings=True)
            return util.cos_sim(emb[0], emb[1]).item()

        for a, b, ftype1, label1 in edges1:
            a_m = map_dict.get(a)
            b_m = map_dict.get(b)
            if a_m is None or b_m is None:
                continue

            for edge in edges2:
                if a_m == edge[0] and b_m == edge[1]:
                    sim = compare(f"{ftype1} | {label1}", f"{edge[2]} | {edge[3]}")
                    if sim >= 0.5:
                        matched += 1
                        similar_edges.append(
                            {
                                "p1_edge": {
                                    "from": a,
                                    "to": b,
                                    "flow_type": ftype1,
                                    "condition_label": label1,
                                },
                                "p2_edge": {
                                    "from": a_m,
                                    "to": b_m,
                                    "flow_type": edge[2],
                                    "condition_label": edge[3],
                                },
                                "similarity": round(sim, 4)    
                            }
                        )

        if len(similar_edges) == 0:
            return 0.0, []

        avg_score = sum(e["similarity"] for e in similar_edges) / len(similar_edges)

        return avg_score, similar_edges

    def identify_odd_entities(self, sim_data: dict, threshold=None):
        """
        Identify entities that are significantly different or unrelated.
        REUSES the similarity matrix computed in _activity_similarity_score.
        
        Args:
            sim_data: Dictionary containing sim_matrix, ids, and texts
            threshold: Minimum similarity to consider a "match" (uses dissimilarity_threshold if None)
        
        Returns:
            Dictionary with odd entities from both processes
        """
        if sim_data is None:
            return {"p1_odd_entities": [], "p2_odd_entities": [], "summary": {}}
        
        # NEW: Use instance threshold if not provided
        if threshold is None:
            threshold = self.dissimilarity_threshold
        
        sim = sim_data["sim_matrix"]
        ids1 = sim_data["ids1"]
        ids2 = sim_data["ids2"]
        texts1 = sim_data["texts1"]
        texts2 = sim_data["texts2"]
        
        p1_odd = []
        p2_odd = []
        
        # Analyze Process 1 entities (rows in similarity matrix)
        for i, entity_id in enumerate(ids1):
            row_similarities = sim[i]
            max_sim = np.max(row_similarities)
            
            # Top-K average (handle cases where K > num_entities)
            k = min(3, len(row_similarities))
            top_k_avg = np.mean(np.sort(row_similarities)[-k:])
            
            matches_above_threshold = np.sum(row_similarities >= threshold)
            
            # Multi-signal detection
            is_odd = (
                max_sim < 0.6 and 
                top_k_avg < 0.5 and 
                matches_above_threshold <= 1
            )
            
            if is_odd:
                # Find best match for context
                best_match_idx = np.argmax(row_similarities)
                
                p1_odd.append({
                    "entity_id": entity_id,
                    "text": texts1[i],
                    "max_similarity": round(float(max_sim), 4),
                    "best_match_with": {
                        "id": ids2[best_match_idx],
                        "text": texts2[best_match_idx],
                        "score": round(float(max_sim), 4)
                    },
                    "top3_avg_similarity": round(float(top_k_avg), 4),
                    "matches_above_threshold": int(matches_above_threshold),
                    "reason": "No strong matches in P2 - likely unique to P1"
                })
        
        # Analyze Process 2 entities (columns in similarity matrix)
        for j, entity_id in enumerate(ids2):
            col_similarities = sim[:, j]
            max_sim = np.max(col_similarities)
            
            k = min(3, len(col_similarities))
            top_k_avg = np.mean(np.sort(col_similarities)[-k:])
            
            matches_above_threshold = np.sum(col_similarities >= threshold)
            
            is_odd = (
                max_sim < 0.6 and 
                top_k_avg < 0.5 and 
                matches_above_threshold <= 1
            )
            
            if is_odd:
                best_match_idx = np.argmax(col_similarities)
                
                p2_odd.append({
                    "entity_id": entity_id,
                    "text": texts2[j],
                    "max_similarity": round(float(max_sim), 4),
                    "best_match_with": {
                        "id": ids1[best_match_idx],
                        "text": texts1[best_match_idx],
                        "score": round(float(max_sim), 4)
                    },
                    "top3_avg_similarity": round(float(top_k_avg), 4),
                    "matches_above_threshold": int(matches_above_threshold),
                    "reason": "No strong matches in P1 - likely unique to P2"
                })
        
        return {
            "p1_odd_entities": p1_odd,
            "p2_odd_entities": p2_odd,
            "summary": {
                "p1_total": len(ids1),
                "p1_odd_count": len(p1_odd),
                "p1_odd_percentage": round(len(p1_odd) / len(ids1) * 100, 2) if ids1 else 0,
                "p2_total": len(ids2),
                "p2_odd_count": len(p2_odd),
                "p2_odd_percentage": round(len(p2_odd) / len(ids2) * 100, 2) if ids2 else 0
            }
        }

    def compare(self) -> dict[str, Any]:
        act_sim, mapping, dissimilarity_entities, sim_data = self._activity_similarity_score(
            self.process_a, self.process_b
        )

        edge_sim, similar_edges = self._edge_similarity_score(
            self.process_a, self.process_b, mapping
        )
        
        odd_entities = self.identify_odd_entities(sim_data)
        
        return {
            "entity_similarity": round(act_sim, 4),
            "flow_similarity": round(edge_sim, 4),
            "entity_mapping": mapping,
            "dissimilarity_entities": dissimilarity_entities,
            "similar_edges": similar_edges,
            "odd_entities": odd_entities,
            # NEW: Include thresholds in output for transparency
            "thresholds": {
                "similarity_threshold": self.similarity_threshold,
                "dissimilarity_threshold": self.dissimilarity_threshold
            }
        }