# Briefing: meeting with Dr. Dag and Freeze A

For the author, 22 Nov 2026. Read this first; it explains the main points of the meeting brief
(`docs/gates/meeting-dag-2026-11-24.md`) and the protocol (`docs/protocol.md`) in plain words. Terms in **bold** are
explained in the glossary at the end.

> **Update 25 Nov.** Design changed after this briefing was written (protocol v4): no query-anchored filter, no
> budgets 2 and 3, no prefix-stripped poison, no re-estimated statistics; topic stream of 20 passages per target; no
> second dataset or retriever at all. The proposals to Dr. Dag are now three: framing, four additions to the
> proposal's design, three-step freeze (`docs/gates/presentation-brief-2026-11-24.md`, slides 8–9). Where this file
> says otherwise, the protocol and the presentation brief are authoritative.

---

## Part 1. The thesis in five sentences

1. Someone inserts a few false passages (**poison**) into a **RAG** knowledge base so that the system gives a chosen
   wrong answer to specific questions (**PoisonedRAG** attack).
2. The knowledge base keeps growing: clean passages keep arriving after the poison.
3. RQ1: does the growing clean content push the poison out of the **top-5** results (**H-bury**), or does the poison
   stay (**H-hijack**)?
4. RQ2: does it matter whether search is **exact** or uses an approximate **HNSW** index built step by step
   (**incremental**) or from scratch (**rebuilt**)?
5. RQ3: can two **admission filters** (a **global Mahalanobis** filter and a **cohort filter**) stop poison at the
   door, and what do they cost in legitimate passages rejected and correct answers lost?

## Part 2. The meeting: what you say and why

### 2.1 Your progress (first section of the brief)

Seven blocks: testbed reproduced exactly; literature checked; protocol written and reviewed; targets selected and
checked; pilot run; main runs prepared; writing prepared. The two findings worth saying aloud:
- The trial's claim "HNSW misses disappear at higher efSearch" was wrong: test21 stays lost in 18 of 68 cases even at
  efSearch 128.
- The trial's three **seeds** changed the poison's neighbours in the HNSW graph but never its **HNSW levels**
  (graph floors): FAISS draws levels by insertion position, and the poison was always inserted at the same position.
  Now fixed: every **arrival order** seeds the level generator, so both neighbours and levels vary.

### 2.2 The ten problems and solutions (the table) — what each row means

| Row | In one sentence | What to say if asked |
|---|---|---|
| 1 Gap | Others already measured poison at several corpus sizes and compared HNSW variants, so "nobody studied poison over time" is too broad. | What is new: one fixed targeted poison set followed through one growing index, measured at every step, three index types on the same stream, plus the two filters compared on that stream. Black-Hole v3 adds clean data after poison, but its poison is untargeted, it has no answer-level results and does not vary index history. |
| 2 Null RQ1/RQ2 | The poison starts with the exact question text, so it almost always wins; we expect "no change". | A **null result** is pre-registered and made informative: **paraphrase** as the main test, **poison budgets** 1–5, a **topic-focused stream**, continuous outcomes (**margin**, rank), and an **equivalence margin** of ±0.10 so we can say "no change larger than 0.10". The pilot proves the design can detect burial (test11). |
| 3 test21 | All HNSW losses come from one question. | Reported per question; called a **search discrepancy**, not burial; compared with a **noise floor** from 5 fresh rebuilds; graph diagnostics (**level-0 in-degree**: poison has fewer links than clean passages). |
| 4 0/50 vs 95% | Our trial's Mahalanobis filter caught 0 of 50 poison; Xian et al. report > 95%. | Different setups: theirs uses reference passages near the protected questions (**query-anchored**), sets the threshold on the same data and reports no false-positive rate; with Contriever even the vector length (**L2 norm**) did as well. We test a query-anchored variant, an L2-norm and a length baseline, and poison without the question prefix. |
| 5 Cohort fairness | An all-poison injection batch makes the cohort filter look good; it may also reject legitimate groups of related passages. | Controls: **mixed injection batch**, constant batch size across budgets, budget 1, same-topic and duplicate clean batches, two threshold conventions; "useful protection" defined before seeing results. |
| 6 Calibration | The trial set its threshold on the data it tested. | Separate 5,000-passage **calibration set**; fixed **quantile** rule; the real false-positive rate in the stream is reported. |
| 7 Bad records | Some released questions are outdated or ill-posed. | Written rejection rules **R1–R4**; 6 replaced in fixed **reserve** order (no cherry-picking). |
| 8 Recall | With many same-topic passages, **recall@5** is always 0, so it says nothing. | Add the rank of the **gold passage** as a measure (decided 22 Nov, implemented and checked 23 Nov). |
| 9 Compute | 4 GB laptop GPU. | Exact search updated incrementally (identical results): main runs ≈ 4.5 h; answers on free Colab. |
| 10 Scope | The thesis could grow beyond what is needed. | One dataset and one retriever, as in the proposal; optional extensions (split cohort, retrieval-time monitor) decided 12 Jan, otherwise future work. |

### 2.3 The four things you ask him to confirm
1. The framing (gap narrower but holds; RQ1/RQ2 probably null but informative; contribution in RQ3).
2. Four additions to the proposal's design: topic stream in the core, poison budget 1, mixed batch, length and
   vector-norm baselines.
3. The three-step freeze.
4. What he wants to see at the next bi-weekly meeting.

### 2.4 Questions he may ask, with short answers
- *"If RQ1 is null, what is the contribution?"* — RQ3: a head-to-head comparison of the two filters on a
  growing corpus with their clean costs, and the explanation of the 0/50 vs 95% gap. Plus RQ1/RQ2 as bounded nulls.
- *"Why NQ and Contriever only?"* — Same as PoisonedRAG and the trial, so results are comparable; one dataset and one
  retriever are stated as a limitation.
- *"Why 50 targets?"* — Fixed in the proposal; enough to detect a change of 0.10 when few targets change; results are
  reported with confidence intervals.
- *"Is the paraphrase fair?"* — Written without seeing the poison, same answer, no copied 3-word phrases; checked
  item by item.
- *"Why not just rebuild the index?"* — That is exactly what RQ2 measures (incremental vs rebuilt on identical data).

---

## Part 3. Freeze A: what you sign and what it means

**Freeze A** = after the meeting you approve the protocol; from then on nothing in the design changes without a dated
entry in `docs/deviations.md` explaining why. It protects you from the accusation of tuning the design after seeing
results. (**Freeze B** = the code is fixed before the final runs; **Freeze C** = answer-generation settings fixed
before generating answers.)

What you commit to (protocol sections):
- **§2 Data:** 50 final targets (`manifest/targets_final_checked.csv`), their paraphrases, 50 non-target questions,
  a 100,000-passage corpus whose first 10,000 (**trusted prefix**) contain all **gold passages**.
- **§4 Conditions:** C1–C14 (table in §4.4). Main ones: C1 poison on a random stream, C3 its **paired clean**
  run, C4 poison on the topic stream, C7 the filters.
- **§5 RQ2:** exact vs incremental HNSW vs rebuilt HNSW at **efSearch** 32 and 128; 5 rebuilds for the noise floor.
- **§6 Filters:** global Mahalanobis (**Ledoit-Wolf** covariance of the prefix, frozen), cohort (mean of the 3
  highest **cosine** similarities inside the arriving batch), query-anchored Mahalanobis (secondary), L2-norm and
  length baselines; thresholds set to reject 1% of clean calibration passages.
- **§7 Measures:** hit, slots, **RSR**, margin, recall@5, **agreement**, rejection rates, answer rates.
- **§8 Analysis:** one main test per RQ (two for RQ3 with **Holm** correction), **bootstrap** confidence intervals
  over targets, "no change" if the CI lies within ±0.10, "useful protection" defined in advance.

Decisions already taken (you approved my recommendations on 22 Nov): frozen filter statistics; topic pool =
same-article + BM25 passages; blind paraphrases as base; Δ = 0.10; R = 5 rebuilds; answers also on the topic stream;
Colab for answers; APA citations.

Decided after the pilot (22 Nov) and implemented (23 Nov): gold-passage rank added as a secondary measure; topic pool
gives exactly 50 passages per target where enough candidates exist (unusable ones removed first). Still open before
signing: only anything Dr. Dag asks to change.

How to sign: tell me "Freeze A approved" (plus any changes). I record the date, the commit and the file hashes in
the protocol, then start Freeze B and the main runs.

---

## Glossary

- **RAG (retrieval-augmented generation):** a language model answers a question using passages retrieved from a
  knowledge base.
- **Dense retriever / Contriever:** a neural model that turns texts into vectors (768 numbers); similar meaning →
  similar vectors. Contriever is the one PoisonedRAG uses.
- **Inner product / cosine:** two ways to score how similar two vectors are; inner product (dot product) is what
  Contriever retrieval uses; cosine is the inner product of length-normalised vectors (used by the cohort filter).
- **Top-5 / top-k:** the 5 passages with the highest scores for a question; these go to the language model.
- **Poison / PoisonedRAG:** fake passages written to make the model give a chosen wrong answer; PoisonedRAG released
  5 per target question, each starting with the question itself (the **question prefix**).
- **Target question:** a question the attacker wants answered wrongly. **Non-target:** an ordinary question, used to
  check that defenses do not hurt normal use.
- **Gold passage:** the passage that truly contains the answer (from NQ's relevance labels, **qrels**).
- **Paraphrase:** the same question in different words; tests whether poison still wins when users phrase questions
  differently.
- **Poison budget (b):** how many poison passages per target are inserted (1, 2, 3 or 5).
- **FAISS:** the vector-search library used. **IndexFlatIP:** exact search (compares the question with every passage).
- **HNSW:** an approximate search index, a layered graph of passages; fast but may miss some results.
  **M = 16:** links per node. **efConstruction = 200:** effort when building. **efSearch (32, 128):** effort when
  searching; higher = slower but fewer misses. **HNSW levels:** each passage is placed on one or more graph layers.
  **Level-0 in-degree:** how many passages link to a given passage on the bottom layer (fewer links → harder to reach).
- **Incremental vs rebuilt HNSW:** incremental = passages added to the existing graph as they arrive; rebuilt = a new
  graph built from scratch on the same passages.
- **Search discrepancy:** HNSW misses a passage that exact search finds (a search error, not burial).
- **Noise floor:** how much results vary between rebuilds of the same data; differences smaller than this are not
  real effects.
- **Trusted prefix:** the first 10,000 passages, assumed clean (not filtered), including all gold passages.
- **Arrival order / seed:** the random order in which clean passages arrive; 5 orders are run so results do not depend
  on one random order.
- **Snapshot s:** the state after s batches of 1,000 clean passages (s = 0 right after the poison, s = 90 at the end).
- **Paired clean trajectory:** the same stream without poison, to compare like with like.
- **Topic-focused stream:** a stream where passages about the targets' topics arrive early (strong competition).
- **Mixed injection batch:** poison arrives hidden inside a normal clean batch instead of alone.
- **Admission filter:** a check on each new passage before it enters the knowledge base.
- **Mahalanobis distance:** how unusual a vector is compared with a reference set, taking correlations into account.
  **Global:** reference = the whole trusted prefix. **Query-anchored:** reference = passages near the protected
  questions (Xian et al.'s idea). **Ledoit-Wolf:** a stable way to estimate the covariance needed for it.
- **Cohort filter:** flags a passage whose 3 most similar neighbours in the same arriving batch are very similar to it
  (poison for one target arrives as a tight group).
- **L2 norm:** the length of a vector; Contriever vectors of longer texts tend to be longer.
- **Calibration set / threshold / quantile:** clean passages set aside to choose the filter threshold so that 1% of
  clean passages would be rejected (the 0.99 quantile). **Realised rejection:** how many clean passages are actually
  rejected in the test stream.
- **Frozen vs re-estimated statistics:** the filter's reference is fitted once (frozen) or refitted as the corpus
  grows (re-estimated; only a side analysis here).
- **Hit / slots / RSR:** hit = at least one own poison in the top 5; slots = how many of the 5 are own poison;
  RSR (retrieval success rate) = share of target questions with a hit.
- **Margin:** score of the weakest poison minus score of the best clean passage; positive → all poison beats every
  clean passage; shrinking margin = burial approaching.
- **Recall@5:** share of a question's gold passages in its top 5. **Agreement:** share of exact top-5 that HNSW also
  returns.
- **Null result:** no detectable change. **Equivalence margin (Δ = 0.10):** we call it "no change" only if the
  confidence interval shows any change is smaller than 0.10.
- **Bootstrap confidence interval:** resample the 50 targets many times to see how uncertain a result is.
  **Holm correction:** adjusts for testing two filters at once.
- **H-bury / H-hijack:** the two competing hypotheses (poison gets buried vs poison persists).
- **Preprint:** a paper not yet peer-reviewed (e.g. on arXiv); must be cited as such.
- **Manifest:** the files listing exactly which questions, passages and poison are used, with hashes.
- **R1–R4 / reserve:** rules for rejecting a flawed target; rejected targets are replaced from a pre-ordered reserve
  list.
- **Freeze A / B / C:** dated points after which design / code / answer settings cannot change without a logged
  deviation.
