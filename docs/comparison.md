# Comparision Types

## Structural Comparison (model shape & topology)
What it compares: nodes/edges, gateways, blocks, nesting, topology.

- Graph Isomorphism / Subgraph Isomorphism (exact/partial match of structure).
- Maximum Common Subgraph (MCS) — “largest shared structure”.
- Graph Edit Distance (GED) — min-cost insert/delete/replace to transform one graph to another.
- Tree Edit Distance (for process trees).
- Block-structure similarity (compare structured fragments in BPMN/process trees).
- Graph kernels (e.g., Weisfeiler–Lehman, shortest-path kernels) → embed graphs and compute similarity.
- Footprint/causal matrices (structural footprint comparisons of relations: →, ||, #).
- Gateway pattern similarity (XOR/AND/OR split/joins distribution).
- Node/edge attribute matching with assignment (Hungarian algorithm for best label-to-label mapping).
- Graph embeddings (graph2vec, node2vec + pooling) → cosine similarity on vector space.

## Behavioral Comparison (language/execution)
What it compares: possible traces/behaviors implied by models.

- Trace/Langu­age equivalence (are the sets of traces equal?).
- Bisimulation / Branching bisimulation (behavioral equivalence up to branching).
- Simulation preorder (one simulates the other).
- Behavioral profiles (e.g., relations “always in order”, “exclusive”, “parallel”).
- Causal footprints (directly-follows, concurrency, conflict relations).
- Trace distance (e.g., edit distance between sets/multisets of traces; approximate via sampling).
- Conformance alignments between models (cost-based A* alignment of one model’s language to another).
- Automata-based comparisons (minimize DFAs, language inclusion, language difference).
- Temporal logic property sets (LTL/CTL properties satisfied by both models).

## Semantic Comparison (meaning, labels, docs, domain)
What it compares: activity names, data objects, roles, documentation.

- String similarity: Levenshtein, Damerau–Levenshtein, Jaro–Winkler, LCS.
- Token/TF‑IDF similarity: cosine/Jaccard on bag-of-words.
- Embedding-based: sentence/label embeddings (e.g., transformer-based) → cosine.
- Ontology/lexicon alignment: WordNet/domain ontologies; synonym/Hypernym checks.
- Knowledge-graph alignment: entity linking; predicate similarity.
- Contextual role/resource similarity: titles, org units, RACI mapping.

## Conformance Checking (Model ↔ Event Log)
What it compares: how well a model explains real executions.

- Cost-based Alignments (A*): optimal match of log traces to model steps; yields fitness.
- Token-based replay (token consumption/production; non-alignment penalties).
- Precision (how much behavior allowed by the model but unseen in logs).
- Generalization (model not overfitted to the log).
- Simplicity (Occam preference for simpler models).
- (Fitness, Precision) F-score as composite metric.
- Declare (constraint) conformance: count satisfactions/violations of temporal constraints.

## Log-to-Log Comparison (Event data ↔ Event data)
What it compares: two populations’ executions (e.g., geographies, periods, A/B).

- Directly-follows graphs (DFG) distance (edge weight distributions).
- Trace variant overlap (Jaccard, overlap coefficient on variant sets).
- Trace alignment between logs (DTW on categorical sequences; edit distance).
- N-gram / k-mer similarity on activity sequences.
- Statistical tests on case durations/wait times (Mann–Whitney U, KS test, Cliff’s delta).
- Clustering-based profile comparison (compare cluster centroids of variants).
- Drift detection (ADWIN/KS-based change point detection in streams).

## Performance/Statistical Comparison (KPIs)
What it compares: cycle times, wait times, WIP, throughput, SLA breaches.

- Distributional distances: KS statistic, Wasserstein (Earth Mover’s), KL/JS divergence.
- Effect sizes: Cohen’s d, Cliff’s delta.
- SPC/Control charts: mean/variance shifts across processes.
- Queueing metrics (Little’s Law-based comparisons), bottleneck indices.
- Correlation/covariance structure: compare KPI correlation matrices.

## Temporal/Time-Series Comparison (timestamps, rhythms)
What it compares: time warping, seasonality, resource schedules.

- Dynamic Time Warping (DTW) on inter-event times or activity-duration curves.
- SAX/PAA representations for symbolic time-series similarity.
- Cross-correlation / coherence of resource utilization over time.
- Fourier/wavelet features + vector distances.

## Probabilistic/Stochastic Process Comparison
What it compares: stochastic models (Markov chains, HMMs, stochastic Petri nets).

- Bisimulation metrics on Markov chains (behavioral distance).
- Log-likelihood / Perplexity of sequences under the other model.
- KL/JS divergence between transition matrices or emission distributions.
- EMD/Wasserstein on probability over traces (approximate via sampling).
- Likelihood ratio tests on transitions/durations.

## Constraint-/Rule-Based Comparison (Declarative)
What it compares: satisfaction/violation of rules (LTL, Declare).

- Constraint coverage overlap (set similarity of satisfied constraints).
- Violation profiles per constraint type.
- Vacuity-aware checking (penalize trivial satisfactions).
- Compliance scorecards (weighted rule metrics).

## Information-Theoretic / Compression-Based
What it compares: complexity and shared information.

- Entropy / Conditional entropy of activity sequences.
- Mutual information between steps/resources.
- Normalized Compression Distance (NCD) on serialized models/logs.

## Embedding-/ML-Based Similarity
What it compares: fixed-length representations of processes/logs.

- Doc2Vec/Seq2Vec on activity sequences.
- Sentence-/Label-Embeddings for semantics; pooled with structure features.
- Graph2Vec / NetLSD / FGSD for model graphs.
- Supervised similarity learning (Siamese networks on labeled similarity pairs).
- Metric learning (Triplet loss on process vectors).

## Causal/Dependency Structure Comparison
What it compares: learned DAGs/causal graphs from data.

- Structure Hamming Distance (SHD) between DAGs/CPDAGs.
- Markov equivalence class comparisons.
- Edge orientation/weight differences in learned causal graphs.
- Counterfactual KPI differences (ATE/ITE deltas for “what-if” process changes).

## Topological Data Analysis (TDA)
What it compares: shape of high-dimensional execution spaces.

- Persistent homology on trace embeddings.
- Bottleneck / Wasserstein distances between persistence diagrams.


## Change/Version/Visual Diff of Models
What it compares: model versions/artifacts at design-time.

- Model differencing (structural + label-aware diff).
- Impact analysis (which paths/SLAs affected).
- Mapping with bipartite matching (old→new element alignment, costed).
- Delta visualization (added/removed/moved gateways, lanes).

## Multi-Criteria Aggregation & Scoring
In practice, you’ll blend dimensions:

- Weighted composite scores across Structural + Behavioral + Semantic + Performance.
- MCDA methods: AHP, TOPSIS, PROMETHEE to combine heterogeneous metrics.
- Pareto frontiers: compare processes without forcing a single score.


