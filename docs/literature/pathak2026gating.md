# pathak2026gating — When Global Gating Is Enough (Pathak & Sharma)

The authors' earlier paper; the gap re-check names it as the one work touching exact kNN and HNSW under inserts in a
poisoning context. Saved copy: `sources/pathak2026_globalgating.pdf` (arXiv v1). Read 2026-11-22 (`pdftotext`).
Not to be confused with `pathak2026.md` (Coverage Is Not Containment, arXiv:2608.16044).

## Citation

- Authors: Prashant Kumar Pathak, Tarun Kumar Sharma (affiliations printed as Santa Clara, CA and Colonia, NJ).
- "When Global Gating Is Enough: Admission-Time Hubness Control in Anisotropic Vector Retrieval Systems".
- arXiv:2606.19692 **v1 only**, 18 Jun 2026, cs.CR (+cs.DB, cs.IR); no comment, no journal ref. **Preprint.**
- Resolves a gap re-check question: Coverage Is Not Containment's reference [8] is this paper, listed as "Computers &
  Security, under revision, 2026". "Under revision" is not publication → cite as preprint.
- APA: Pathak, P. K., & Sharma, T. K. (2026). *When global gating is enough: Admission-time hubness control in
  anisotropic vector retrieval systems* (arXiv:2606.19692) [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2606.19692
  (In APA with two 2026 Pathak & Sharma papers: 2026a/2026b by title order.)

## Two-minute summary

Defends against **hub** documents (one injected document retrieved for many unrelated queries). Each candidate document
is scored before it enters the index by how many of 5,571 "sentinel" queries would retrieve it (reverse-kNN count);
above a threshold it is quarantined. Corpus: 100,000 documents from four BEIR collections, bge-large-en-v1.5, exact kNN
(abstract). A single **global** gate is as good as a per-topic gate (marginal +0.000 across encoders and corpora;
+0.018 ± 0.025 in the five-seed sweep). Their geometric account: embedding spaces are anisotropic, so per-topic query
centroids are aligned with the global centroid, and a hub cannot be "topic-loud and globally-quiet". Systems part:
thresholds are maintained incrementally per insert/delete, exactly; under an hnswlib HNSW index 1.2% of admit/
quarantine decisions flip, none for attacks (Sec. 9).

## Overlap and differences

- Admission-time gate + growing store + exact vs HNSW: the right neighbourhood, but it measures the **defender's**
  quantities (latency, threshold drift, decision flips), never attack retrieval over time.
- Incremental maintenance (Sec. 5, Fig. 1): "200 randomly generated update operations at each tested corpus size"
  (inserts and deletes; N = 10⁴ to 8·10⁴); maximum error 0 vs full recomputation.
- HNSW (Sec. 9): hnswlib 0.8; HNSW recall@10 ≈ 0.93–0.96; 1.2% of decisions flip, concentrated in borderline organic
  hubs (58/1000), 0/24 universal and 0/40 concept attacks flip; HNSW parameters not given in the part read.
- Sec. 5 describes, without evaluating, an external slowly-updated baseline against "a dilution attack (mass injection
  that shifts the corpus's own statistics)" and a "velocity monitor" — relevant to the frozen-vs-re-estimated
  reference question (decision §6.2 of the protocol).
- Sec. 13: "Targeted single-query poisoning, multi-vector retrieval, and adaptive low-amplitude/multi-document attacks
  are out of scope." So PoisonedRAG-style poison is explicitly outside it.

## Use / threats

- Their "global suffices because of anisotropy" argument is for **hubs** (documents near many queries). For
  single-question poison the thesis expects the opposite (global Mahalanobis misses, query-anchored may catch). The
  two are compatible — different attack geometry — and the contrast is worth one sentence in the review.
- A reviewer may cite this as "admission-time control on a growing store already exists": answer that it gates hubs
  against sentinel queries and never tracks attack retrieval as the store grows.
