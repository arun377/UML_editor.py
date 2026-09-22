# Quick Decision Guide

- Same meaning, different labels? → Semantic + String/Embedding + Ontology alignment.
- Same labels, different behavior? → Behavioral (alignments, bisimulation, trace distance).
- Are real runs compliant with the design? → Conformance (fitness/precision/alignments).
- Are two populations performing differently? → Log-to-log + Performance stats (KS/Wasserstein).
- Comparing versions of a BPMN? → Structural diff + Impact + Visual delta.
- Across countries/LOBs in BFSI (KYC/AML)? → Semantic (vocab), Constraint conformance, KPI distributions, Drift detection.
- Need a single score? → Multi-criteria aggregate with stakeholder weights.

# Tooling Pointers (practical)

- Process Mining: PM4Py (Python), ProM (Java), Apromore, Celonis (commercial), Disco.
- Graphs: NetworkX, igraph; GED libraries; graph kernels; graph2vec/node2vec.
- NLP/Semantics: sentence-transformers, spaCy; WordNet/ontology toolkits.
- Stats: SciPy (KS, Wasserstein), scikit-learn; ruptures for change points.
- Causal: causal-learn, DoWhy/EconML.
- TDA: giotto-tda, GUDHI.

# BFSI-flavored examples

- KYC across regions: Semantic alignment (labels), constraint conformance (must-have checks), KPI comparison (turnaround), drift detection post-policy updates.
- AML alert handling vs. design: Model–log fitness/precision; violation hotspots; workload balance per role (resource similarity).
- Loan origination vendor switch: Structural diff of BPMNs, behavioral equivalence (critical paths), SLA distribution shift (Wasserstein), and MCDA to sign-off.

