# src/extractors/bian_neo4j_extractor.py

from neo4j import GraphDatabase
from typing import Optional

class BIANOntologyExtractor:
    """
    Extracts BIAN ontology graph into {"entities": [], "flows": []}
    
    Graph structure (confirmed):
      PROCESS LAYER:
        (proc)-[:HAS_ACTIVITY]-> (activity)
        (activity)-[:HAS_STEPTYPE]->(steptype)
        (activity)-[:IN_CAPABILITY]->(capability)
        activity.seq → ordering; no explicit edges between activities
        
      ONTOLOGY LAYER:
        (activity)-[:USES_ENTITY]->(concept)
        (concept)-[:RELATED_TO]->(concept)   ← domain knowledge
        (concept)-[:IS_A]->(concept)
        (concept)-[:rdfs__subClassOf]->(concept)
    """

    STEP_TYPE_MAP = {
        "capture instruction":    "user_task",
        "capture customer data":  "user_task",
        "capture":                "user_task",
        "perform kyc":            "risk_control",
        "perform aml":            "risk_control",
        "kyc":                    "risk_control",
        "aml":                    "risk_control",
        "compliance":             "risk_control",
        "risk":                   "risk_control",
        "validate":               "manual_check",
        "verify":                 "manual_check",
        "review":                 "manual_check",
        "check":                  "manual_check",
        "approve":                "user_task",
        "notify":                 "user_task",
        "send":                   "user_task",
        "execute":                "service_task",
        "process":                "service_task",
        "generate":               "service_task",
        "settle":                 "service_task",
        "reconcil":               "service_task",
        "audit":                  "audit_step",
        "archive":                "audit_step",
        "record":                 "audit_step",
        "start":                  "start_event",
        "initiat":                "start_event",
        "end":                    "end_event",
        "close":                  "end_event",
        "complet":                "end_event",
        "gateway":                "gateway",
        "decision":               "gateway",
    }

    BIAN_DOMAIN_TO_REGULATORY = {
        "FraudAMLResolution":     "AML",
        "CustomerManagement":     "KYC",
        "RiskManagement":         "Market Risk",
        "Compliance":             "Regulatory",
        "Settlements":            "Settlement Risk",
        "PaymentsProcessing":     "Operational Risk",
        "AssetManagement":        "Market Risk",
        "WealthManagement":       "KYC",
        "CreditManagement":       "Basel III",
    }

    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    # ──────────────────────────────────────────────────────────────────
    # Public helpers
    # ──────────────────────────────────────────────────────────────────

    def list_processes(self) -> list[dict]:
        with self.driver.session() as session:
            result = session.run("""
                MATCH (p)-[:HAS_ACTIVITY]->(a)
                WITH p, count(a) AS activity_count
                RETURN 
                    p.code   AS process_code,
                    p.name   AS process_name,
                    p.domain AS domain,
                    activity_count
                ORDER BY activity_count DESC
            """)
            return [dict(r) for r in result]

    def list_capabilities(self) -> list[dict]:
        with self.driver.session() as session:
            result = session.run("""
                MATCH (a)-[:IN_CAPABILITY]->(cap)
                RETURN 
                    cap.code  AS code,
                    cap.label AS label,
                    count(a)  AS activity_count
                ORDER BY activity_count DESC
            """)
            return [dict(r) for r in result]

    # ──────────────────────────────────────────────────────────────────
    # Main extraction
    # ──────────────────────────────────────────────────────────────────

    def extract_process(
        self,
        process_code: Optional[str] = None,
        capability_code: Optional[str] = None,
    ) -> dict:
        with self.driver.session() as session:
            entities = self._extract_entities(session, process_code, capability_code)
            flows    = self._extract_flows_from_seq(session, process_code, capability_code)
            meta     = self._get_process_meta(session, process_code)

        return {
            "process_id":           process_code or "BIAN_ALL",
            "process_name":         meta.get("name", process_code or "BIAN Ontology"),
            "industry_domain":      meta.get("domain", "Banking"),
            "regulatory_reference": ["BIAN", "FIBO", "AML", "KYC"],
            "entities":             entities,
            "flows":                flows
        }

    # ──────────────────────────────────────────────────────────────────
    # Entity extraction — enriched with USES_ENTITY concept names
    # ──────────────────────────────────────────────────────────────────

    def _extract_entities(self, session, process_code, capability_code) -> list:
        query = """
            MATCH (proc)-[:HAS_ACTIVITY]->(a)
            OPTIONAL MATCH (a)-[:HAS_STEPTYPE]->(st)
            OPTIONAL MATCH (a)-[:IN_CAPABILITY]->(cap)
            WHERE ($proc_code IS NULL OR proc.code = $proc_code)
              AND ($cap_code  IS NULL OR cap.code  = $cap_code)
            RETURN
                a.code                       AS id,
                a.name                       AS name,
                a.seq                        AS seq,
                a.bianDomain                 AS bian_domain,
                a.fiboConcepts               AS fibo_concepts,
                coalesce(st.label,  '')      AS step_label,
                coalesce(cap.label, '')      AS cap_label
            ORDER BY a.seq
        """
        rows = list(session.run(query, proc_code=process_code, cap_code=capability_code))

        # Fetch USES_ENTITY concepts per activity in one query
        concept_map = self._fetch_used_concepts(session, process_code)

        entities = []
        for rec in rows:
            seq = rec["seq"]
            if isinstance(seq, dict):
                seq = seq.get("low", 0)
            seq = seq or 0

            activity_id = rec["id"]
            name        = rec["name"] or activity_id or f"step_{seq}"
            step_label  = rec["step_label"] or ""
            bian_domain = rec["bian_domain"] or ""
            cap_label   = rec["cap_label"] or bian_domain or "Banking Ops"
            reg_tag     = self.BIAN_DOMAIN_TO_REGULATORY.get(bian_domain, bian_domain)

            # ── Key enrichment: used concepts improve embedding quality ──
            used_concepts = concept_map.get(activity_id, [])
            concepts_text = " | ".join(used_concepts) if used_concepts else ""

            # This feeds directly into _entity_as_text() in your comparator
            original_text = " | ".join(filter(None, [
                name,
                step_label,
                bian_domain,
                concepts_text,          # e.g. "INSTRUCTION | ORDER | PAYMENT"
            ]))

            entities.append({
                "id":             activity_id,
                "name":           name,
                "type":           self._map_step_type(step_label),
                "lane":           cap_label,
                "role_type":      self._infer_role_type(step_label, bian_domain),
                "original_text":  original_text,
                "regulatory_tag": reg_tag,
                "sequence":       seq,
                "requires_compliance_log": self._requires_compliance(step_label, bian_domain),
                # Extra metadata (comparator ignores unknown keys safely)
                "bian_domain":    bian_domain,
                "used_concepts":  used_concepts,
            })

        return entities

    def _fetch_used_concepts(self, session, process_code: str) -> dict:
        """
        Returns {activity_code: [concept_code, ...]} for all activities.
        Uses USES_ENTITY to enrich entity text with domain concept names.
        """
        query = """
            MATCH (proc)-[:HAS_ACTIVITY]->(a)-[:USES_ENTITY]->(concept)
            WHERE $proc_code IS NULL OR proc.code = $proc_code
            RETURN a.code AS activity_id, collect(concept.code) AS concepts
        """
        result = session.run(query, proc_code=process_code)
        return {r["activity_id"]: r["concepts"] for r in result}

    # ──────────────────────────────────────────────────────────────────
    # Flow extraction — seq ordering + domain-transition detection
    # ──────────────────────────────────────────────────────────────────

    def _extract_flows_from_seq(self, session, process_code, capability_code) -> list:
        """
        Builds flows from seq ordering.
        Domain transitions → conditional flows.
        Same domain → sequence flows.
        """
        query = """
            MATCH (proc)-[:HAS_ACTIVITY]->(a)
            OPTIONAL MATCH (a)-[:IN_CAPABILITY]->(cap)
            WHERE ($proc_code IS NULL OR proc.code = $proc_code)
              AND ($cap_code  IS NULL OR cap.code  = $cap_code)
            RETURN
                a.code       AS id,
                a.seq        AS seq,
                a.bianDomain AS domain,
                cap.label    AS cap_label
            ORDER BY a.seq
        """
        rows = list(session.run(query, proc_code=process_code, cap_code=capability_code))

        flows = []
        for i in range(len(rows) - 1):
            curr = rows[i]
            nxt  = rows[i + 1]

            curr_domain = curr["domain"] or ""
            nxt_domain  = nxt["domain"]  or ""
            is_boundary = curr_domain != nxt_domain

            flows.append({
                "from":            curr["id"],
                "to":              nxt["id"],
                "flow_type":       "conditional" if is_boundary else "sequence",
                "condition_label": (
                    f"{curr_domain} → {nxt_domain}"
                    if is_boundary else "Next Step"
                )
            })

        return flows

    # ──────────────────────────────────────────────────────────────────
    # Metadata
    # ──────────────────────────────────────────────────────────────────

    def _get_process_meta(self, session, process_code) -> dict:
        if not process_code:
            return {}
        result = session.run("""
            MATCH (p {code: $code})
            RETURN p.name AS name, p.domain AS domain
            LIMIT 1
        """, code=process_code).single()
        return dict(result) if result else {}

    # ──────────────────────────────────────────────────────────────────
    # Type helpers
    # ──────────────────────────────────────────────────────────────────

    def _map_step_type(self, step_label: str) -> str:
        label_lower = (step_label or "").lower()
        for keyword, bpmn_type in self.STEP_TYPE_MAP.items():
            if keyword in label_lower:
                return bpmn_type
        return "user_task"

    def _infer_role_type(self, step_label: str, bian_domain: str) -> str:
        label_lower = (step_label or "").lower()
        if any(k in label_lower for k in ["audit", "archive", "record"]):
            return "AuditCheckpoint"
        if any(k in label_lower for k in ["kyc", "aml", "compliance", "risk"]):
            return "RegulatoryControl"
        if bian_domain in {"FraudAMLResolution", "RiskManagement", "Compliance"}:
            return "RegulatoryControl"
        if any(k in label_lower for k in ["execute", "generate", "process", "settle"]):
            return "System"
        return "Human"

    def _requires_compliance(self, step_label: str, bian_domain: str) -> bool:
        compliance_domains = {
            "FraudAMLResolution", "RiskManagement", "Compliance"
        }
        label_lower = (step_label or "").lower()
        return (
            bian_domain in compliance_domains or
            any(k in label_lower for k in ["kyc", "aml", "compliance", "audit", "risk"])
        )