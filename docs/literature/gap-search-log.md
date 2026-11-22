# Gap-search log

Purpose: detect work that overlaps the narrowed gap (`docs/protocol.md` §1): (a) one fixed poison set tracked through
continued clean ingestion into one index, with retrieval- and answer-level success at each step; (b) a Mahalanobis
filter compared with a co-arrival/cohort filter on a growing corpus. Repeat before 31 Jan 2027 (gate 6) and update the
date in the gap statement.

## Run 1 — 2026-11-22 (literature agent, Claude Code, Opus 5.5; branch `lit`)

Window of interest: items first posted or published after the 16 Nov 2026 gap re-check. Items between 25 Oct and
16 Nov that the re-check did not list are recorded too.

### Channels and exact queries

1. **arXiv API** (`export.arxiv.org/api/query`, `sortBy=submittedDate`, descending, 60 results each); newest entry
   returned by any query: 17 Nov 2026 (API index lag is likely for 18–22 Nov).
   `abs:poisoning AND abs:retrieval` · `abs:poisoning AND abs:RAG` · `abs:HNSW AND abs:poisoning` ·
   `abs:Mahalanobis AND abs:retrieval` · `abs:"vector database" AND abs:poisoning` · `abs:ingestion AND abs:poisoning` ·
   `abs:"corpus growth"` · `abs:persistence AND abs:poisoning AND abs:retrieval` · `abs:"admission" AND abs:poisoning` ·
   `abs:"knowledge poisoning"` · `abs:"incremental" AND abs:HNSW` · `abs:"corpus poisoning"`.
2. **Semantic Scholar Graph API**, "cited by" (`/paper/arXiv:{id}/citations`):
   - Chen, Wang & Zhang, arXiv:2610.21464 → **0 citing papers**.
   - Xu et al., arXiv:2610.05826 → **0 citing papers**.
   - Pathak & Sharma, arXiv:2608.16044 → **2**: Kumar & Sahaym (2610.33849, 24 Oct) and Chen et al. (2610.21464,
     15 Oct) — both already in the notes.
   (A follow-up call to confirm the three papers are indexed hit HTTP 429 rate limits; the 2608.16044 result shows the
   index contains this cluster, but zero for the other two may also reflect indexing lag.)
3. **OpenReview API search** (`api2.openreview.net/notes/search`, `source=forum`; the website itself is behind a
   browser challenge): `poisoning HNSW` · `RAG poisoning corpus growth` · `poison persistence retrieval` ·
   `Mahalanobis RAG poisoning` · `admission filter poisoning vector` · `incremental index poisoning` ·
   `continuously updated RAG poisoning` · `dynamic corpus poisoning retrieval` · `streaming vector database poisoning` ·
   `poisoning approximate nearest neighbor index` · `cohort similarity filter poisoning` ·
   `temporal RAG poisoning ingestion` · `knowledge base update poisoning RAG`. Results filtered to creation date
   ≥ 1 Sep 2026 and read by title/abstract.
4. **Web search** (two queries) for the DRS paper; see task 2 below.
5. Not reachable / not done: Google Scholar (no API), OpenReview website and PDFs (HTTP 403 challenge), thesis
   repositories.

### Results after 16 Nov 2026

| ID | Date | Title | Verdict |
|---|---|---|---|
| arXiv:2611.22461 | 17 Nov | Surfacing Disagreement Beats Resolving It: provenance-weighted memory for multi-agent debate | No overlap (agent memory; poisoned items in a debate graph; no index growth) |
| arXiv:2611.22288 | 17 Nov | ConfGuard: physics-grounded reference monitor for predictive-maintenance LLM agents | No overlap (hit on "Mahalanobis"; industrial sensor agents) |

**No new work after 16 Nov 2026 tracks poison through continued clean ingestion into one index, and none compares
Mahalanobis with co-arrival filters on a growing corpus.**

### Items before 16 Nov that the gap re-check did not list (abstracts read)

| ID / forum | Date | Title | Verdict |
|---|---|---|---|
| **arXiv:2604.05480 v3** | 20 Oct 2026 (v3) | Black-Hole attack (Li et al.) | **Partial overlap, must be cited.** v3 adds Sec. 6.3.2: clean vectors added (0–50% of corpus, from other datasets) after injection, MO@10 reported. Retrieval only, query-agnostic hub poison, index history not stated. See `li2026.md`. The re-check had read v1. |
| arXiv:2610.40742 | 29 Oct | Prevented is Not Protected: What ASR Hides about RAG (Dahal & Xiong) | No overlap (evaluation protocol for defences, static) |
| arXiv:2610.35071 | 26 Oct | GuardRAG: post-retrieval defense (Jiao et al.) | No overlap (post-retrieval HAC clustering; cluster compactness signal, retrieval time) |
| arXiv:2610.34829 | 26 Oct | Logic Hijacking of RAG: single-document poisoning (Zhao et al.) | No overlap (attack) |
| arXiv:2610.30193 | 21 Oct | Protection Is Not One Event: survey of RAG protection by measured endpoint | No overlap (survey; may be cited for "evaluations use non-adaptive attacks") |
| arXiv:2611.03431 | 2 Nov | IAMRAGBENCH (AWS IAM policies under RAG poisoning) | No overlap |
| arXiv:2611.20045 | 15 Nov | Security of Deep Research Agents (survey + agenda-seeding attack) | No overlap |
| OpenReview Oar3NYlk7I | 12 Oct | Diagnosing Detectability: When Do RAG Corpus-Poisoning Defenses Work? (ACL ARR Oct 2026, anonymous) | No overlap with the gap; relevant to RQ3 framing (query-affinity margin limits affinity-based detectors). Under review; abstract only |
| OpenReview u4R504MyWl | 17 Sep | Poisoning by Dilution: answer-free documents (ICLR 2027, withdrawn) | No overlap; relevant to "competition for top-k slots" (topic-focused stream). Withdrawn submission |
| OpenReview UH3WPqYlrS | 16 Sep | Hardening GraphRAG Against Poisoning Across the Knowledge Lifecycle (SafeG; ICLR 2027 submission) | Near: filters each *incoming* document during KG evolution — an ingestion-time filter, but for GraphRAG knowledge graphs, not a vector index; no persistence tracking stated. Under review; abstract only |

### DRS paper (task 2)

Found: Xian, Wang, You & Qi, "Understanding Data Poisoning Attacks for RAG: Insights and Algorithms", OpenReview
2aL6gcFX7q, ICLR 2025 rejected submission. Route: Kumar & Sahaym ref. [13] → CamoDocs ref. list → OpenReview API search
(title query; reviews via the query "Directional Relative Shifts", `source=all`). arXiv API (author/title) and
Semantic Scholar title match: not found. See `xian2024drs.md`.

### Verdict for the gap statement

The narrowed statement in `docs/protocol.md` §1 still holds as worded on 22 Nov 2026. Required change to the
review text (not to the statement): cite Black-Hole v3 Sec. 6.3.2 as a retrieval-only growth-after-injection
experiment for a query-agnostic attack, and stop describing Black-Hole as a static snapshot.
