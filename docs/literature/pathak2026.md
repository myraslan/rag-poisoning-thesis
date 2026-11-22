# pathak2026 — Coverage Is Not Containment (Pathak & Sharma)

Proposal reference: [10]. Read for: Sections V and VII (plan); Section VIII is also needed (retrieval-time monitor).
Saved copy: `sources/pathak2026_coveragecontainment.pdf` (arXiv v1).

## Citation

- Authors: Prashant Kumar Pathak (Santa Clara, CA, USA), Tarun Kumar Sharma (Colonia, NJ, USA) — affiliations as printed (no
  institution given).
- Title: "Coverage Is Not Containment: A Fundamental Limit of Admission-Time Defenses Against Coordinated Poisoning of Vector
  Retrieval".
- Identifier: arXiv:2608.16044, **v1 only**, 17 Aug 2026, cs.CR (+cs.CL, cs.IR). Comments field: "10 pages, 9 figures.
  Preprint; under submission".
- Status: **preprint**. Caution: every page of the PDF carries the running head "IEEE TRANSACTIONS ON INFORMATION FORENSICS
  AND SECURITY". That is a journal template header, not evidence of publication; the arXiv comment says "under submission".
  Do **not** cite it as IEEE TIFS.
- APA: Pathak, P. K., & Sharma, T. K. (2026). *Coverage is not containment: A fundamental limit of admission-time defenses
  against coordinated poisoning of vector retrieval* (arXiv:2608.16044) [Preprint]. arXiv.
  https://doi.org/10.48550/arXiv.2608.16044
- Numeric: P. K. Pathak and T. K. Sharma, "Coverage Is Not Containment: A Fundamental Limit of Admission-Time Defenses Against
  Coordinated Poisoning of Vector Retrieval," preprint, arXiv:2608.16044, 2026.
- Proposal [10] metadata: matches.

## Two-minute summary

The paper attacks an earlier proposal by the same authors: an admission gate that rejects a new document if too many
"sentinel" queries would retrieve it (a hub). Their point is that a coordinated attacker does not need a hub. It injects m
quiet documents, each close to one target query and each individually admissible, which together take over that query's top-k
(m=10 takes 10/10 on BGE-large over a 100,000-document BEIR mix; 9.9/10 on a live HNSW index; 88% planted-answer rate end to
end with Qwen2.5-7B). Since each document passes alone, a defence must look at the batch. Section V builds two collective
statistics: a near-duplicate-burst score (mean cosine of a document to its top-C co-admitted documents) and a co-retrieval
score over sentinels. The burst score catches a tight cone of attack documents 100% of the time at 1% false positives, but an
adaptive attacker widens the cone until the burst score no longer fires while the documents still take the top-k; with both
statistics combined, 4.5/10 slots remain covertly poisoned. Section VI argues this is a hard limit: at ingestion, an attack
cone looks geometrically like a legitimate upload of related niche documents, and even a trained classifier cannot tell them
apart (AUC 0.46; 4.2% recall at 1% FPR). Section VII covers costs and sharding. Section VIII shows the escape: at retrieval
time, a monitor that sees query demand (recent documents retrieved by only one query) catches 100% at 1% FPR.

## Overlap with this thesis and how the thesis differs

- **Same idea of a within-batch similarity statistic.** The thesis's cohort filter is an adaptation of the Section V.A burst
  statistic (proposal §4.2). The thesis fixes C = 3 neighbours, cosine on normalised copies of Contriever vectors, batch = the
  arrival batch, threshold for 1% clean rejection on clean calibration batches of 250 and 1,000. The paper gives **no numeric
  value for C** and no batch size for calibration (see below), so C = 3 and the batch sizes are thesis choices.
- **Calibration confound differs.** Pathak & Sharma calibrate every collective statistic at 1% FPR **against bulk uploads of
  same-topic legitimate documents** (the hardest confound). The thesis calibrates on clean NQ batches and tests duplicate-rich
  and same-topic clean batches as a control outcome. These give different thresholds; the thesis's threshold will be looser
  against random clean batches and its false-positive rate on same-topic batches is an outcome, not a design constraint.
- **Attack.** Theirs: embedding-space cones (Algorithm 1) plus HotFlip and fluent text realisations, m = 10 per target, k = 10,
  BGE-large, BEIR FiQA/TREC-COVID/SciFact/NFCorpus mix of 100,000 documents, 5,570 sentinels. Thesis: released PoisonedRAG NQ
  passages, 5 per target, k = 5, Contriever, no sentinels, no adaptive attacker (Tier 3 only).
- **Static vs growing.** Their evaluation is a static snapshot (limitations), the thesis's is a growing corpus.

## Details the protocol needs

**System and gate (Section III).** "A vector store holds unit-normalised embeddings E(d) ∈ S^{D−1}" and retrieves by cosine.
Gate: reverse-kNN count against sentinels, θ calibrated to benign FPR 1% "on a disjoint 5,000-document benign set".

**Section V — the burst statistic (exact definition).**
- Quote (V.A): "For a document d in an admitted batch, let sim(d) be the mean cosine to its top-C co-admitted documents."
- Neighbours: top-C most similar co-admitted documents. **C is never given a numeric value** in the paper [not reported].
- Similarity: cosine; embeddings are unit-normalised by the system model (Section III), so cosine = inner product there.
- Scope: within the admitted batch ("co-admitted"). Section VII adds that a deployment "either buffers a short ingestion
  window (adding write latency) or evaluates asynchronously", so batch ≈ ingestion window. No explicit batch size for benign
  calibration batches (bulk upload of "M real same-topic documents"; M not given numerically) [not reported].
- Threshold rule. Quote (V): "We calibrate every collective statistic, as the gate is, at a 1% benign false-positive
  rate—against the hardest legitimate confound, a bulk upload of M real same-topic documents (a routine ingestion event)."
- Result. Quote (V.A): "A tight cone (δ=0.10, mutual cosine ≈ 0.99) scores far above a legitimate topic batch. Calibrated at
  1% FPR, this statistic catches the naive attack at 100% recall."
- Second statistic (V.C), co-retrieval: cor(d) = Σ_j M_{d,j}(A_j − M_{d,j}), M the batch membership matrix over sentinels, A
  its column sums. Needs sentinels; not part of the thesis.

**Adaptive evasion (V.B, Table I, Figure 3).**
- Quote: "Tight cones (δ ≤ 0.30) are caught; a middle band δ ≈ 0.4–0.7 evades both while each document keeps cosine ≈ 0.92 to
  q*—covertly seizing the entire top-k."
- Table I (one seed): covert slots 0.0 / 4.1 / 4.6 / 3.1 at δ = 0.05–0.40 / 0.55 / 0.70 / 1.00. Over five seeds: "the combined
  defense cuts the attack from 10/10 to a 4.5 ± 0.4/10 covert residual" (V.C).
- Figure 4 (VI.A): residual flat at every achievable benign FPR up to 10%; vanishes only at a threshold with 100% benign FPR.
- Five encoders (Table II, VI.F): combined-defense residual 7.6–9.3/10 after rebuilding operating points per encoder.

**False positives for legitimate related uploads (VI.B–D).**
- Proposition 1: for any ingestion-time test D, recall − FPR ≤ TV(attack batch law, benign same-topic batch law).
- Quote (VI.D): the classifier separates the attack "from location-matched admissible uploads at AUC 0.46: chance (Fig. 5).
  Calibrated to a 1% false-positive rate on a realistic legitimate stream that includes such uploads, it catches only 4.2% of
  attacks while flagging the legitimate uploads at 3.8%".
- Section III also notes the attacker can spread insertion: the m documents "can be introduced gradually, from distinct
  accounts or sources, defeating rate-limiting and burst heuristics".

**Systems (Section VII).**
- Cost: sim and cor cost "≈ 10% of the HNSW insert time (0.29 ms vs. 2.97 ms per document in our measurements)".
- Sharding: "once ≤ 1 attack document lands per shard, no shard sees a burst and the collective statistic is blind (Fig. 8)."
- Live HNSW index of the 100,000-document corpus is used (IV.D, VII); HNSW parameters are not reported [not reported].

**Query-aware / retrieval-time monitor (Section VIII).**
- Quote: "The detector combines two signals a document-and-sentinel test structurally lacks: recency (the fraction of a query's
  top-k ingested within a recent window) and demand concentration (how few distinct workload queries retrieve the same fresh
  cluster)."
- Result: 300 attack targets + 300 legitimate fresh uploads; "the detector achieves 100% recall at a 1% false-positive rate
  (Fig. 9)", leaving 714 benign queries unflagged. Known failure modes listed: popular targets, spreading payload across
  demanded queries, slow injection beyond the recency window, synthetic queries to fake demand.

**Limitations (Section IX).** "Our evaluation is a static snapshot of a store." and "how the limit interacts with corpus
dynamics is open."

## Threats to the thesis design or proposal claims

- Proposal characterisations — all **accurate**: "analyse coordinated poisoning and the limits of admission checks"; "Their
  burst statistic compares a passage with nearby documents arriving in the same batch"; "legitimate specialised uploads can
  share the same signal, and an adaptive attacker can evade the check"; the optional monitor "following the query aware
  direction discussed by Pathak and Sharma" (Section VIII); Table 1 row "Coordinated insertion | Collective admission | Burst
  similarity and evasion | Measured" (answers measured, Section IV.E).
- The thesis must not claim the paper fixes C (= 3 is the thesis's choice) or a batch size.
- Pathak's 100% recall is for a tight embedding-space cone with mutual cosine ≈ 0.99. PoisonedRAG's five passages per target
  are much less tight (the trial notes report within-target cosine 0.840, still to be re-verified from vectors per the
  proposal §4.3), so the 100% figure does not transfer. The thesis's injection batch (all poison, 250 passages) favours the
  cohort filter — the proposal already says so (§5.3).
- The paper is a direct argument that a positive cohort result in the thesis would not survive an adaptive attacker or
  gradual insertion; the thesis's split-cohort check (optional) and Tier 3 are the relevant controls.
- The limitations section ("how the limit interacts with corpus dynamics is open") supports the thesis's gap statement.
