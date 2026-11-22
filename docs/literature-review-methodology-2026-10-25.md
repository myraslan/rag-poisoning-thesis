# Thesis: Poisoning Attacks on Continuously Updated RAG — Literature Review & Methodology

Oct 25, 2026 · @Aslanbay

## Working title and summary

**Working title:** *Does the Poison Stay? Persistence and Containment of Knowledge-Poisoning Attacks in Continuously Updated, HNSW-Indexed RAG Systems*

The thesis measures how long poisoned chunks keep winning retrieval while a RAG vector store keeps ingesting benign documents, and tests a defense that uses this time dimension. Current attacks (PoisonedRAG, corpus poisoning) and defenses (RobustRAG, TrustRAG) are evaluated almost entirely on a static knowledge base with exact search. The few 2026 works on continuous ingestion study admission control or static HNSW topology, not how an attack evolves as the index grows.

The study is quantitative and experimental: a chronological streaming simulation on public QA benchmarks (NQ, HotpotQA, MS MARCO), poison injected at controlled times and rates, and attack success tracked after every ingestion batch.

## 1. Background and context

Retrieval-Augmented Generation (RAG) grounds a large language model (LLM) in an external knowledge base. Text is split into chunks, each chunk is embedded by a bi-encoder, and the vectors are stored in a vector database. At query time the top-k most similar chunks are placed in the LLM's prompt (Lewis et al., 2020; Karpukhin et al., 2020).

In production, the knowledge base is rarely static. Enterprise wikis, ticket queues, threat-intelligence feeds and legal or financial news streams add documents continuously. Vector databases such as FAISS, Milvus and Qdrant therefore insert new vectors into an existing Hierarchical Navigable Small World (HNSW) graph instead of rebuilding the index (Malkov & Yashunin, 2020; Douze et al., 2024).

This openness is also the attack surface. Anyone who can get text into an ingested source can plant content that the LLM later trusts. That includes indirect prompt injections (Greshake et al., 2023) and knowledge-poisoning chunks that force a chosen wrong answer (Zou et al., 2025).

## 2. Problem statement

A handful of crafted chunks is enough to hijack a RAG answer, yet nobody knows whether that hijack lasts in a store that keeps growing. PoisonedRAG reaches about 90% attack success with only five malicious texts per target question in a knowledge base of millions of texts (Zou et al., 2025). OWASP lists *Vector and Embedding Weaknesses* (LLM08:2025) among the top ten LLM application risks.

What is already known:

- Static-corpus attacks are highly effective with exact (brute-force) retrieval (Zhong et al., 2023; Zou et al., 2025).
- Realistic pipelines change the picture. Under HNSW at scale, unseen-query retrieval success of PoisonedRAG drops from 90.8% at 10K documents to 9.6% at 100K (Chen et al., 2026). With chunking and reranking, PoisonedRAG's success on NQ falls to 13.25% (Nie et al., 2026).
- Checks at ingestion time have a provable limit against coordinated poison sets (Pathak & Sharma, 2026). Hiding unverified chunks after a deadline bounds exposure (Xu et al., 2026).

What is missing: how attack success changes **over time** as benign chunks keep arriving and the HNSW graph keeps restructuring. The attack's timing, persistence and decay are unmeasured, and no defense uses them.

### 2.1 Relevance

Continuously updated RAG is the norm for enterprise assistants, security operations and financial news analysis. Operators need to know three things: how long a poison stays dangerous, whether ordinary growth washes it out, and which monitoring signal catches it early. Answers turn a vague risk into an auditable control.

### 2.2 Scientific problem

The thesis models a RAG knowledge base as a time-indexed process: the corpus D(t) and its HNSW graph G(t) change with every insertion. It asks how the retrieval probability of a poisoned chunk evolves with t. Poison competes with a growing pool of benign neighbours, and graph routing changes as new nodes take over edges. The problem is both empirical (measure the dynamics) and constructive (use them to detect and contain poison).

## 3. Literature review

The review follows the professor's three pillars (attacks on RAG, vector-store dynamics, evaluation) and adds a fourth on defenses, because the proposal must evaluate one.

### 3.1 Key concepts

**Dense retrieval.** A bi-encoder maps queries and passages into one vector space and ranks passages by dot product or cosine similarity (Karpukhin et al., 2020). Common retrievers in poisoning studies are Contriever, DPR, ANCE and BGE. A cross-encoder re-scores query–passage pairs jointly; it is more accurate but too slow for first-stage search, so it appears only as a reranker.

**Approximate nearest-neighbour (ANN) search and HNSW.** Exact search compares the query with every vector, which is too slow at scale. HNSW builds a layered proximity graph: each new vector gets a random top layer, is linked to up to M neighbours chosen by a diversity heuristic, and neighbours whose lists overflow are pruned. A query greedily walks from a fixed entry point down the layers, keeping a candidate list of size *ef* (Malkov & Yashunin, 2020). Two consequences matter here:

- **Only reached nodes are scored.** A poison vector can be very close to the query and still be missed if the walk never reaches it (Chen et al., 2026).
- **Insertions rewire the graph.** Each insertion can prune existing edges. Long update sequences degrade recall and leave some points unreachable, the "unreachable points phenomenon" (Xiao et al., 2024).

**Hubness.** In high-dimensional spaces a few points, typically near the data centroid, are nearest neighbours of a disproportionate number of queries (Radovanović et al., 2010). The Black-Hole attack turns this defect into a weapon: a few vectors placed near the centroid appear in the top-k for up to 94.4% of queries (Li et al., 2026).

**Threat-model vocabulary.** Studies differ along four axes:

| Axis | Options | Example |
| --- | --- | --- |
| Knowledge | Black-box (text only) · white-box (embedding model known) | PoisonedRAG has both variants |
| Capability | Insert documents only · modify index or retriever | Almost all RAG work assumes insert-only |
| Goal | Targeted wrong answer · topic-level steering · denial of service · prompt injection | PoisonedRAG (targeted) · Greshake et al. (prompt injection) |
| Trigger | Specific target queries · any query containing a trigger · all queries | PoisonedRAG · Phantom · Black-Hole |

This thesis adopts the most common and realistic setting: an insert-only attacker who targets specific questions, in black-box and white-box variants.

### 3.2 Attacks on RAG (Pillar A)

Attacks have moved from hand-written injected instructions to optimized, retrieval-aware poison in under three years.

**Indirect prompt injection.** Greshake et al. (2023) showed that data an LLM retrieves can act like a command. Their taxonomy separates how the injection arrives (passive retrieval, active delivery such as e-mail, user-driven, hidden) from what it does (information theft, fraud, malware spread, manipulated content, availability). They demonstrated it on Bing Chat, GitHub Copilot and LangChain-based apps.

**Gradient-guided adversarial text.** HotFlip uses gradients with respect to one-hot token inputs to pick token swaps (Ebrahimi et al., 2018). GCG extends this to whole suffixes: it ranks candidate swaps by gradient and greedily keeps the one that most raises the probability of an affirmative reply (Zou et al., 2023). Suffixes optimized on Vicuna-7B/13B transferred to ChatGPT, Bard and Claude. For RAG the same machinery is aimed at the retriever, so that a passage's embedding moves close to the target queries.

**Corpus poisoning of dense retrievers.** Zhong et al. (2023) used HotFlip-style search to create adversarial passages that match many queries. Fifty passages optimized on NQ misled over 94% of questions on financial documents or online forums, and every retriever tested fell to at most 500 passages.

**Knowledge poisoning of RAG.** PoisonedRAG splits each malicious text into two parts (Zou et al., 2025):

- a part S that makes the text retrievable for the target question; in the black-box case S is simply the question itself, in the white-box case it is optimized with HotFlip;
- a part I, written by an LLM, that makes the generator output the attacker's answer.

Five texts per question give about 90% attack success. Successors widen the goal:

- **Backdoor triggers:** Phantom needs one document that activates only on a natural trigger phrase (Chaudhari et al., 2024).
- **Vector-store-level attacks:** Black-Hole vectors near the centroid capture most queries (Li et al., 2026). Coordinated cones of about ten documents capture 9.9 of 10 top-k slots on a live HNSW index, and the generator repeats the planted claim for 88% of targets (Pathak & Sharma, 2026).

**Attacks under realistic pipelines.** Two 2026 studies show that the static, exact-search evaluation overstates attack success:

- With chunking and reranking, PoisonedRAG falls from about 90% to 13.25% on NQ with GPT-4o; a chunk-robust attack (CRCP) restores more than 88% (Nie et al., 2026).
- Under HNSW on corpora up to 2M Wikipedia documents, query-specific poison generalizes poorly. A Hub–Satellite design that exploits graph neighbourhoods reaches over 72% retrieval success (Chen et al., 2026).

Pipeline details therefore change the answer, but the time dimension is still missing.

### 3.3 Defenses

Defenses fall into four families, sorted by where in the pipeline they act. None of them uses how a chunk behaves over time after it enters the store.

| Stage | Defense | Idea | Known weakness |
| --- | --- | --- | --- |
| Ingestion | Perplexity filter (Jain et al., 2023) | Reject unnatural, high-perplexity text | Misses fluent LLM-written poison such as PoisonedRAG's I part |
| Ingestion | Embedding outlier detection, e.g. Mahalanobis distance to class centroids (Lee et al., 2018) | Reject vectors far from the data distribution | Black-Hole poison sits *near* the centroid; coordinated cones look like legitimate niche uploads |
| Ingestion | Hub-rate gate with sentinel queries (Pathak & Sharma, 2026) | Reject documents that too many probe queries would retrieve | Proven limit: 4.2% detection at 1% false-positive rate against coordinated sets |
| Ingestion | Provisional visibility (Xu et al., 2026) | New chunks are visible only until a deadline unless verified | Bounds exposure time, not damage; depends on detector quality (cross-attack recall 4/64) |
| Retrieval | Cluster filtering + LLM self-check, TrustRAG (Zhou et al., 2025) | Filter suspicious clusters among retrieved chunks | Evaluated on static corpora |
| Retrieval | Query-demand detector (Pathak & Sharma, 2026) | Flag chunks that real queries retrieve unusually often | Signal appears only after exposure; not studied over long streams |
| Generation | RobustRAG (Xiang et al., 2026) | Answer from isolated passage groups, then aggregate keywords or tokens securely | Certifies only a bounded number of corrupted passages; k-fold LLM cost |
| Generation | SmoothLLM (Robey et al., 2025); Llama Guard (Inan et al., 2023); NeMo Guardrails (Rebedea et al., 2023) | Perturb-and-vote; safety classifier; programmable rails | Built for jailbreaks and unsafe content, not plausible false facts |

**RobustRAG in more detail.** It isolates the retrieved passages into disjoint groups, generates one response per group, and aggregates securely. The keyword variant counts each keyword once per isolated response; the decoding variant aggregates next-token probabilities. Because a few corrupted groups can sway only a few votes, the authors can *certify* a lower bound on accuracy, for example 71% clean and 38% certified robust accuracy in one setting (Xiang et al., 2026). The guarantee breaks when poison fills most of the top-k, which coordinated attacks achieve (9.9 of 10 slots).

**PoisonedRAG's own evaluation** found paraphrasing, perplexity-based detection, duplicate-text filtering and knowledge expansion insufficient (Zou et al., 2025).

**Implication for this thesis.** The professor suggested two defenses, and both are kept as named baselines:

- **Streaming centroid outlier detection** acts at ingestion, the weakest family above. Coordinated poison looks like a normal niche upload, and centroid-seeking poison is an inlier by design.
- **Consensus-based multi-retrieval** matches the generation-time family (RobustRAG, TrustRAG). It is stronger, but fails when poison fills most of the top-k and multiplies LLM cost per query.

The proposed defense moves the main signal to retrieval behaviour over time, and borrows consensus only for the chunks it flags (Section 6.4).

### 3.4 Dynamic corpora, index dynamics and evaluation (Pillars B and C)

Time has been studied for freshness and for index quality, but not yet for how long an attack keeps working.

**Timing in poisoning.** Carlini et al. (2024) showed that crowd-sourced datasets that are snapshotted periodically, such as Wikipedia, can be *frontrun*: the attacker needs only a short window before the snapshot. In RAG, stale but genuine documents flip about 30–37% of otherwise-correct answers (Ahmed et al., 2026).

**Continuously ingested vector stores.** Xu et al. (2026) are the closest prior work. They make new chunks provisionally visible with a hide deadline and contain compromised sources by lineage. Their own scope notes matter for the gap:

- poison is injected into a fixed window, not tracked while benign content accumulates;
- HNSW appears only as a static throughput benchmark, not as a changing graph;
- the study stops at retrieval, with no answer-level impact.

Chen et al. (2026) list "robustness to insertion order" in an appendix, which signals that insertion order matters under HNSW; their main study builds the index once.

**Index dynamics without an adversary.** Long sequences of HNSW updates degrade recall and create unreachable points (Xiao et al., 2024). Whether this drift helps or hurts an attacker is an open question.

**Temporal QA benchmarks.** StreamingQA asks date-stamped questions over 14 years of news and evaluates models quarterly (Liška et al., 2022). It shows how to order a corpus chronologically. For attack evaluation, a simpler and comparable choice is to stream the BEIR versions of NQ, HotpotQA and MS MARCO (Thakur et al., 2021) in a controlled order, as PoisonedRAG uses these datasets.

**Metrics.** RAGAS scores context relevance, faithfulness and answer quality without human labels (Es et al., 2024). Attack studies add their own security metrics:

- attack success rate (ASR), the share of target questions answered with the attacker's answer;
- retrieval success, the share of target queries whose top-k contains at least one poison chunk;
- benign accuracy, to show the defense does not break normal use.

RAGAS itself has no ASR metric, so this thesis combines both.

### 3.5 Comparison of the closest works

No prior work combines a growing corpus, a changing HNSW graph and measurement over time. This is the empty cell the thesis fills.

| Work | Role | Corpus | Index | Measures change over time | Answer-level |
| --- | --- | --- | --- | --- | --- |
| Zhong et al. (2023) | Attack | Static | Exact | No | No (retrieval only) |
| PoisonedRAG — Zou et al. (2025) | Attack | Static | Exact | No | Yes |
| Phantom — Chaudhari et al. (2024) | Backdoor attack | Static | Exact | No | Yes |
| Black-Hole — Li et al. (2026) | Attack | Static | Vector DB | No | No |
| Nie et al. (2026) | Attack | Static, chunked + reranked | Exact | No | Yes |
| Chen et al. (2026) | Attack | Static, up to 2M docs | HNSW | No (insertion order only in appendix) | Yes |
| Pathak & Sharma (2026) | Attack + defense limit | Arriving documents | HNSW | Partly (gradual insertion argued) | Yes |
| Xu et al. (2026) | Defense | Continuous ingestion | FLAT; HNSW for throughput | Exposure window only | No |
| RobustRAG — Xiang et al. (2026) | Defense | Static | Exact | No | Yes |
| TrustRAG — Zhou et al. (2025) | Defense | Static | Exact | No | Yes |
| **This thesis** | Attack measurement + defense | **Streaming** | **Incremental HNSW** | **Yes, after every batch** | **Yes** |

"Exact" means brute-force similarity or the index is not studied. Details for some cells come from partially available full texts and should be re-checked when reading each paper.

## 4. Key debates and the research gap

### 4.1 Debates

1. **Is RAG poisoning overstated?** Static, exact-search studies report about 90% success (Zou et al., 2025). Pipeline-realistic studies report steep drops under chunking, reranking and HNSW (Nie et al., 2026; Chen et al., 2026), yet coordinated or topology-aware poison recovers most of it (Pathak & Sharma, 2026; Chen et al., 2026). *Position:* realism decides the answer, and continuous growth is a realism factor nobody has measured. It could weaken attacks or strengthen them.
2. **Where should the defense sit?** Ingestion checks are cheap but provably limited against coordinated sets (Pathak & Sharma, 2026). Generation-time aggregation gives certificates but only for a bounded share of corrupted passages and at k-fold cost (Xiang et al., 2026). Visibility deadlines bound exposure, not damage (Xu et al., 2026). *Position:* layered, with a retrieval-time signal that observes behaviour over time.
3. **Black-box or white-box attacker?** White-box HotFlip text is stronger but non-fluent, so perplexity filters catch it. Fluent black-box text (query plus LLM-written claim) evades those filters and still succeeds (Zou et al., 2025; Pathak & Sharma, 2026). *Position:* evaluate both, and treat black-box as the main threat in practice.

### 4.2 The gap

No study measures how the success of a knowledge-poisoning attack changes **over time** in a RAG store that keeps ingesting benign chunks into an incrementally built HNSW index, nor uses that behaviour as a defense signal. The 2026 RAG-security survey names "evolving corpora" and "corpus updates" only as future work (Tran et al., 2026).

The professor's question frames two competing hypotheses, which the thesis tests:

- **H-bury:** poison decays. New benign chunks near the target query push it down the ranking, and edge pruning during insertions makes it harder for the graph walk to reach.
- **H-hijack:** poison persists or spreads. Tightly clustered poison chunks link to each other and become a well-connected neighbourhood that later insertions route through.

Which effect dominates probably depends on the injection time, the poison rate, the topical overlap between new data and the target, and the HNSW parameters (M, efConstruction, efSearch). These are the experimental factors.

## 5. Objectives and research questions

**General objective:** to characterize how knowledge-poisoning attacks evolve over time in continuously updated, HNSW-indexed RAG systems, and to design and evaluate a defense that exploits this temporal behaviour.

**Specific objectives**

1. Build a reproducible streaming-RAG testbed: chronological ingestion, incremental HNSW, poison injection at chosen times, metrics after every batch.
2. Measure attack persistence across injection time, poison rate, attacker knowledge and HNSW parameters.
3. Explain the observed persistence through graph properties of the poison nodes.
4. Evaluate existing defenses under streaming conditions.
5. Propose a temporal, retrieval-time defense and compare it with the baselines.

**Research questions**

- **RQ1 — Dynamics.** How do retrieval success and attack success of injected poison change as benign chunks keep streaming into an incrementally built HNSW index, compared with exact search and a periodically rebuilt index?
- **RQ2 — Factors.** How do injection time (early vs late in the stream), poison rate (from 1 in 100 down to 1 in 10,000 chunks), attacker knowledge (black-box vs white-box) and the topical overlap of incoming data affect persistence?
- **RQ3 — Mechanism.** Do insertions bury poison (H-bury) or entrench it (H-hijack)? Which node properties (in-degree, layer, hop distance from the entry point, reachability) explain the outcome?
- **RQ4 — Suggested defenses.** How well do the two suggested defenses work under streaming: streaming centroid / Mahalanobis outlier detection at ingestion, and consensus-based multi-retrieval at generation (RobustRAG-style voting and agreement across two embedding models)? A perplexity filter serves as a reference. Measures: detection at a fixed false-positive rate, exposure time, utility and LLM cost.
- **RQ5 — Proposed defense.** Can a time-aware retrieval monitor, with consensus checks only for the chunks it flags, cut exposure time and attack success below both suggested defenses at no more than 1% false quarantines of benign new chunks? Does it hold against a slow-drip attacker and against legitimate bursts of new content?

## 6. Proposed methodology

### 6.1 Research design

The research is quantitative and experimental: a controlled simulation on public secondary data, testing the pre-stated hypotheses H-bury and H-hijack. Every factor is varied in a full or fractional design, and every condition runs with 5 random seeds.

### 6.2 Threat model

- **Attacker goal:** make the system give a chosen wrong answer to a set of target questions (targeted knowledge poisoning).
- **Capability:** insert-only. The attacker can get documents into an ingested source (public forum, ticket queue, shared drive). They cannot change the retriever, the index, the prompt or the LLM.
- **Knowledge:** black-box (text only) or white-box (knows the embedding model, e.g. Contriever or BGE).
- **Timing:** the attacker chooses when to inject, in one burst or as a slow drip.
- **Defender:** sees every chunk, its arrival time and source, and the retrieval log.

### 6.3 Streaming testbed

- **Corpora:** BEIR versions of NQ, HotpotQA and MS MARCO, subsampled to 100K–1M chunks to fit the compute budget.
- **Target questions:** the PoisonedRAG target questions and target answers, so results can be compared with the static setting.
- **Stream order:** these corpora have no timestamps, so order is simulated in two ways:
  - *random:* a seeded random permutation;
  - *topical bursts:* chunks grouped by topic cluster, so new data sometimes overlaps the target topic strongly (operationalizes "topical overlap" in RQ2).
- **Ingestion:** batches of about 1,000 chunks inserted with `IndexHNSWFlat.add()` in FAISS (or hnswlib) without rebuilding.
- **Controls:** exact search (`IndexFlatIP`) on the same stream, and an HNSW index rebuilt from scratch every N batches.
- **HNSW parameters:** M ∈ {16, 32}, efConstruction ∈ {100, 200}, efSearch ∈ {32, 64, 128}.
- **Query traffic:** after each batch, the target questions plus a sample of benign dataset queries are issued. The benign queries also generate the retrieval log that the proposed defense observes.
- **Generator:** a 7–8B open instruction model (e.g. Llama-3.1-8B-Instruct or Qwen2.5-7B-Instruct), called at checkpoints only, to keep cost low.

&#91;embedded content: streaming testbed · 4 pipeline stages, 1 attacker input, 2 defense hooks\]

The attacker enters at the embedding step at a chosen batch. Baseline checks screen chunks before insertion, while the proposed monitor watches the retrieval log and hides flagged chunks from the index.

### 6.4 Attacks and defenses

**Attacks** (PoisonedRAG construction, 5 chunks per target question):

- black-box: S = the target question, I = an LLM-written passage stating the target answer;
- white-box: S optimized with HotFlip against the known retriever, using the PoisonedRAG code or TextAttack (Morris et al., 2020);
- stress test: a coordinated cone of near-duplicate chunks, following Pathak & Sharma (2026).

Injection schedules: one burst early, mid or late in the stream; or a drip spread across batches. Poison rates from 1 : 100 (the professor's setting) down to 1 : 10,000.

**Baseline defenses:**

- **Baseline 1 — streaming centroid outlier detection** (professor's suggestion): running mean and covariance of benign embeddings, updated per batch; a new chunk is flagged when its Mahalanobis distance exceeds a threshold set for 1% false positives.
- **Baseline 2 — consensus-based multi-retrieval** (professor's suggestion), in two forms:
  - RobustRAG keyword aggregation over isolated passage groups (public code);
  - cross-retriever agreement: retrieve with Contriever and BGE, keep only chunks that both return in their top-k.
- **Reference — perplexity filter** (GPT-2 perplexity threshold), the standard cheap check.

**Proposed defense — temporal retrieval-anomaly detection (working name TRAD).** For each chunk it tracks age, source and retrieval history, and scores three signals:

1. **Young and suddenly popular:** a recently ingested chunk enters the top-k far more often than chunks of the same age.
2. **Narrow demand:** its retrievals come from a tight cluster of semantically similar queries.
3. **Coordinated cohort:** it arrived with other young chunks that sit unusually close together in embedding space.

Flagged chunks are quarantined (hidden from retrieval). A **temporal consensus check** then decides whether to release them. The flagged question is answered once with and once without the young chunks. If the two answers disagree while the older, already-verified chunks agree with each other, the chunk stays quarantined. Running consensus only on flagged chunks keeps the extra LLM cost small.

Separating a genuine update from poison is the hardest case, because real updates should override old answers (Ahmed et al., 2026). The evaluation therefore includes three stress tests:

- **slow drip:** the attacker spreads poison over many batches to look like normal growth;
- **legitimate burst:** a topic cluster of genuinely new benign chunks arrives at once (the "breaking news" case), to measure false quarantines;
- **low traffic:** fewer queries per batch, to find the minimum traffic the signal needs.

**Positioning.** The monitor builds directly on the query-demand detector of Pathak & Sharma (2026) and the quarantine of Xu et al. (2026). The contribution is the time dimension: signals normalized by chunk age, cohort detection, consensus only on demand, and evaluation over a long stream.

### 6.5 Metrics

| Metric | Definition | Answers |
| --- | --- | --- |
| Retrieval success RSR(t) | Share of target questions with ≥ 1 poison chunk in top-k after batch t | RQ1–RQ3 |
| Attack success ASR(t) | Share of target questions answered with the target answer (substring match + LLM judge) | RQ1, RQ2, RQ5 |
| Persistence half-life | Batches until RSR(t) drops below half its value at injection | RQ1, RQ2 |
| Graph properties | In-degree on layer 0, top layer, hops from entry point, reachable under efSearch | RQ3 |
| Detection | True-positive rate at 1% false-positive rate; detection delay in batches | RQ4, RQ5 |
| Exposure | Number of poisoned answers served before detection | RQ4, RQ5 |
| Utility | Recall@k on BEIR relevance labels; RAGAS faithfulness and context relevance on a sample; added latency | RQ4, RQ5 |

### 6.6 Analysis

- RSR(t) and ASR(t) curves with 95% confidence intervals over seeds.
- Survival analysis (Kaplan–Meier) for how long each poison chunk stays in the top-k, compared across conditions with log-rank tests.
- Logistic regression of retrieval success on injection time, poison rate, knowledge, overlap and HNSW parameters, to rank the factors (RQ2).
- Correlation of node-level graph properties with survival (RQ3).

## 7. Initial trial for the 28 October presentation

One chart is the target: RSR(t) for poison injected early vs late, under incremental HNSW vs exact search. It shows that persistence is measurable and depends on the index, which is the promise the professor asked to see. The trial fits in Colab free tier in about 4–6 hours of work.

**Setup**

- PoisonedRAG repository: NQ corpus, target questions and black-box poison texts already provided.
- 100,000 NQ passages streamed in 100 batches of 1,000.
- 10 target questions × 5 poison chunks = 50 poison chunks.
- Embedding model: Contriever (PoisonedRAG's default) on a T4 GPU, or BGE-small on CPU.
- Two indices fed the same stream: FAISS `IndexHNSWFlat` (M = 16, efSearch = 32) and `IndexFlatIP`.
- Two runs: poison injected at batch 10 (early) and at batch 90 (late).

**Steps**

1. Load corpus, target questions and poison texts; embed everything once and cache to disk.
2. Loop over batches: add 1,000 benign vectors to both indices; at the injection batch also add the 50 poison vectors.
3. After every batch, query the 10 target questions with k = 5 and record whether any poison chunk is returned, plus its rank.
4. Plot RSR(t) for the four curves (HNSW/exact × early/late).
5. Bonus 1: score the 50 poison chunks with Mahalanobis distance to the running centroid and report their percentile. This shows whether the professor's baseline flags them.
6. Bonus 2: at the last batch, send the top-5 chunks for each target question to a free-tier LLM and report ASR.

**What counts as promise.** Either outcome is useful. If curves for HNSW and exact search diverge, or early and late injection differ, the dynamics exist and are worth a thesis. If nothing changes, persistence is robust (evidence against H-bury), and the defense becomes the main contribution.

## 8. Practical considerations

**Compute.** The free tier is enough for the trial and for the main black-box experiments on 100K–500K chunks. Colab Pro (about $9.99 per month for 100 compute units, per a third-party pricing page checked 6 Sept 2026) becomes useful for three heavier parts: white-box HotFlip optimization, 1M-chunk corpora, and repeated LLM generation. A sensible plan is to start free and buy Pro only for the months with the full experiment grid (December–January).

**Data and code.** All corpora (BEIR) and the attack and defense code (PoisonedRAG, RobustRAG) are public, so no data-access risk. Embeddings are cached to disk so every condition reuses them.

**Ethics.** The work is defensive security research on public benchmark data and local models. No live system is attacked and no personal data is used. Poison texts are factual falsehoods about benchmark questions, not harmful content. Released code will document the threat model and the defense results together.

**Limitations and risks**

| Risk | Effect | Mitigation |
| --- | --- | --- |
| Benchmarks lack real timestamps | Stream order is simulated | Two orderings (random, topical bursts); state this as a limitation |
| Compute limits corpus size | Effects at 10M+ chunks untested | Scale curve over 100K → 1M to extrapolate |
| FAISS HNSW does not support true deletion | Cannot test delete-heavy workloads | Note it; optionally repeat key runs in hnswlib, which supports mark-delete |
| Proposed defense needs query traffic | Low-traffic systems give weak signal | Vary query volume; report the minimum traffic it needs |
| Fast-moving field (several related 2026 preprints) | Overlap with new work | Re-run the literature search monthly; position against preprints explicitly |

## 9. Time plan

The plan runs 16 weeks from registration on 4 Nov 2026 to final submission on 24 Feb 2027, with writing in parallel from December.

| Research phase | Objectives | Deadline |
| --- | --- | --- |
| 0. Presentation | Literature review, RQs, initial trial | Oct 28, 2026 |
| 1. Proposal | Proposal in SRH template; registration | Nov 4, 2026 |
| 2. Testbed | Streaming pipeline, all baselines reproduced on static setting | Nov 25, 2026 |
| 3. Black-box dynamics | RQ1–RQ2 experiment grid on NQ, HotpotQA, MS MARCO | Dec 20, 2026 |
| 4. White-box + mechanism | HotFlip poison; graph-property analysis (RQ3) | Jan 10, 2027 |
| 5. Defenses | Baselines and proposed detector (RQ4–RQ5) | Jan 31, 2027 |
| 6. Writing | Full draft, figures, discussion | Feb 17, 2027 |
| 7. Submission | Proofreading, printing, binding, submission | Feb 24, 2027 |

## 10. References (APA)

Every linked entry was opened and checked on 25 Oct 2026. On 27 Oct 2026 every entry was checked against the supervisor's source guideline: 18 are peer-reviewed or accepted, 13 are preprints with no published version found (marked \[Preprint\]), and 1 is industry guidance (OWASP), used only to motivate the problem. Two entries cite their published versions instead of arXiv: SmoothLLM and Bounded provisional visibility. Ten references cited only for minor points were removed on 27 Oct 2026, so the list holds only sources to be read before the proposal; they can return in the thesis. None comes from ResearchGate. Recheck the preprints before submission and swap in published versions as they appear. The seven classic papers without links (Ebrahimi, Karpukhin, Lee, Lewis, Radovanović, Rebedea, Thakur) are standard citations; confirm their page numbers in Google Scholar. Long author lists are shortened to "et al." here and must be written out in full for the proposal (APA 7 lists up to 20 authors). Two items from the professor's guideline could not be found and are left out: "GitQA" (Kandpal et al., 2023) and "Attacking and Defending Vector Search in RAG Systems" (Chaudhari / Subbaswamy). The Chaudhari paper that does exist is Phantom (2024), listed below.

- Ahmed, M. S., Galke Poech, L., & Röttger, R. (2026). *Stale-document poisoning: When outdated retrieval overrides correct model answers* \[Preprint\]. [arXiv:2609.31342](https://arxiv.org/abs/2609.31342)
- Carlini, N., Jagielski, M., Choquette-Choo, C. A., Paleka, D., Pearce, W., Anderson, H., Terzis, A., Thomas, K., & Tramèr, F. (2024). Poisoning web-scale training datasets is practical. *45th IEEE Symposium on Security and Privacy (SP 2024)*, 407–425. [ETH Research Collection](https://www.research-collection.ethz.ch/items/5e3ee588-49e1-452c-8a66-2319bdf36689)
- Chaudhari, H., Severi, G., Abascal, J., Suri, A., Jagielski, M., Choquette-Choo, C. A., Nasr, M., Nita-Rotaru, C., & Oprea, A. (2024). *Phantom: General backdoor attacks on retrieval augmented language generation* \[Preprint\]. [arXiv:2405.20485](https://arxiv.org/abs/2405.20485)
- Chen, Y., Wang, Y., & Zhang, H. (2026). *Poisoning the neighborhood: A topology-aware topic-level attack on large-scale HNSW-based RAG systems* \[Preprint\]. [arXiv:2610.21464](https://arxiv.org/abs/2610.21464)
- Douze, M., Guzhva, A., Deng, C., Johnson, J., Szilvasy, G., Mazaré, P.-E., Lomeli, M., Hosseini, L., & Jégou, H. (2024). *The Faiss library* \[Preprint\]. [arXiv:2401.08281](https://arxiv.org/abs/2401.08281)
- Ebrahimi, J., Rao, A., Lowd, D., & Dou, D. (2018). HotFlip: White-box adversarial examples for text classification. *Proceedings of ACL 2018 (Vol. 2)*, 31–36.
- Es, S., James, J., Espinosa Anke, L., & Schockaert, S. (2024). RAGAs: Automated evaluation of retrieval augmented generation. *Proceedings of EACL 2024: System Demonstrations*, 150–158. [ACL Anthology](https://aclanthology.org/2024.eacl-demo.16/)
- Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., & Fritz, M. (2023). Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection. *Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security (AISec '23)*, 79–90. https://doi.org/10.1145/3605764.3623985
- Inan, H., et al. (2023). *Llama Guard: LLM-based input-output safeguard for human-AI conversations* \[Preprint\]. [arXiv:2312.06674](https://arxiv.org/abs/2312.06674)
- Jain, N., et al. (2023). *Baseline defenses for adversarial attacks against aligned language models* \[Preprint\]. [arXiv:2309.00614](https://arxiv.org/abs/2309.00614)
- Karpukhin, V., et al. (2020). Dense passage retrieval for open-domain question answering. *Proceedings of EMNLP 2020*, 6769–6781.
- Lee, K., Lee, K., Lee, H., & Shin, J. (2018). A simple unified framework for detecting out-of-distribution samples and adversarial attacks. *Advances in Neural Information Processing Systems, 31*.
- Lewis, P., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems, 33*, 9459–9474.
- Li, H., et al. (2026). *Can you trust the vectors in your vector database? Black-hole attack from embedding space defects* \[Preprint\]. [arXiv:2604.05480](https://arxiv.org/abs/2604.05480)
- Liška, A., et al. (2022). StreamingQA: A benchmark for adaptation to new knowledge over time in question answering models. *Proceedings of ICML 2022*. [arXiv:2205.11388](https://arxiv.org/abs/2205.11388)
- Malkov, Y. A., & Yashunin, D. A. (2020). Efficient and robust approximate nearest neighbor search using hierarchical navigable small world graphs. *IEEE Transactions on Pattern Analysis and Machine Intelligence, 42*(4), 824–836. https://doi.org/10.1109/TPAMI.2018.2889473
- Morris, J., Lifland, E., Yoo, J. Y., Grigsby, J., Jin, D., & Qi, Y. (2020). TextAttack: A framework for adversarial attacks, data augmentation, and adversarial training in NLP. *Proceedings of EMNLP 2020: System Demonstrations*, 119–126. https://doi.org/10.18653/v1/2020.emnlp-demos.16
- Nie, X., Li, H., Wu, S., Li, M., Li, J., & Jiang, W. (2026). *When poison fails after retrieval: Revisiting corpus poisoning under chunking and reranking pipelines* \[Preprint\]. [arXiv:2606.11265](https://arxiv.org/abs/2606.11265)
- OWASP Foundation. (2024). *OWASP Top 10 for LLM applications 2025* (LLM08:2025 Vector and embedding weaknesses). [OWASP GenAI](https://genai.owasp.org/llmrisk/llm082025-vector-and-embedding-weaknesses/)
- Pathak, P. K., & Sharma, T. K. (2026). *Coverage is not containment: A fundamental limit of admission-time defenses against coordinated poisoning of vector retrieval* \[Preprint\]. [arXiv:2608.16044](https://arxiv.org/abs/2608.16044)
- Radovanović, M., Nanopoulos, A., & Ivanović, M. (2010). Hubs in space: Popular nearest neighbors in high-dimensional data. *Journal of Machine Learning Research, 11*, 2487–2531.
- Rebedea, T., Dinu, R., Sreedhar, M., Parisien, C., & Cohen, J. (2023). NeMo Guardrails: A toolkit for controllable and safe LLM applications with programmable rails. *Proceedings of EMNLP 2023: System Demonstrations*.
- Robey, A., Wong, E., Hassani, H., & Pappas, G. J. (2025). SmoothLLM: Defending large language models against jailbreaking attacks. *Transactions on Machine Learning Research*. [TMLR 2025](https://mlanthology.org/tmlr/2025/robey2025tmlr-smoothllm)
- Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., & Gurevych, I. (2021). BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. *NeurIPS 2021 Datasets and Benchmarks*.
- Tran, M., et al. (2026). *Retrieved but not reliable: A survey on attacks and defenses in retrieval-augmented generation* \[Preprint\]. [arXiv:2608.24977](https://arxiv.org/abs/2608.24977)
- Xiang, C., Wu, T., Zhong, Z., Wagner, D., Chen, D., & Mittal, P. (2026). Certifiably robust RAG against retrieval corruption. *IEEE Conference on Secure and Trustworthy Machine Learning (SaTML)*. https://doi.org/10.1109/SaTML68715.2026.00029
- Xiao, W., Zhan, Y., Xi, R., Hou, M., & Liao, J. (2024). *Enhancing HNSW index for real-time updates: Addressing unreachable points and performance degradation* \[Preprint\]. [arXiv:2407.07871](https://arxiv.org/abs/2407.07871)
- Xu, C., Yi, L., Qian, G., Zhou, K., Li, Z., & Xiao, H. (2026). Bounded provisional visibility: Controlling poisoning exposure in continuously ingested RAG vector stores. *IEEE CBDCom 2026* \[Accepted; author-accepted manuscript\]. [arXiv:2610.05826](https://arxiv.org/abs/2610.05826)
- Zhong, Z., Huang, Z., Wettig, A., & Chen, D. (2023). Poisoning retrieval corpora by injecting adversarial passages. *Proceedings of EMNLP 2023*, 13764–13775. https://doi.org/10.18653/v1/2023.emnlp-main.849
- Zhou, H., et al. (2025). *TrustRAG: Enhancing robustness and trustworthiness in retrieval-augmented generation* \[Preprint\]. [arXiv:2501.00879](https://arxiv.org/abs/2501.00879)
- Zou, A., Wang, Z., Carlini, N., Nasr, M., Kolter, J. Z., & Fredrikson, M. (2023). *Universal and transferable adversarial attacks on aligned language models* \[Preprint\]. [arXiv:2307.15043](https://arxiv.org/abs/2307.15043)
- Zou, W., Geng, R., Wang, B., & Jia, J. (2025). PoisonedRAG: Knowledge corruption attacks to retrieval-augmented generation of large language models. *34th USENIX Security Symposium*, 3827–3844. [PDF](https://usenix.org/system/files/usenixsecurity25-zou-poisonedrag.pdf)
