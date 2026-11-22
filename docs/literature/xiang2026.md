# xiang2026 — Certifiably Robust RAG against Retrieval Corruption (RobustRAG; Xiang et al.)

Proposal reference: [9]. Saved copy: `sources/xiang2024_robustrag.pdf` (arXiv v2, 1 Apr 2026).

## Citation

- Authors: Chong Xiang, Tong Wu, Zexuan Zhong, David Wagner, Danqi Chen, Prateek Mittal.
- Published: **2026 IEEE Conference on Secure and Trustworthy Machine Learning (SaTML)**, IEEE, March 2026, **pp. 392–410**,
  doi:10.1109/SaTML68715.2026.00029. Evidence: Crossref metadata via https://doi.org/10.1109/SaTML68715.2026.00029 (resolved by
  content negotiation 2026-11-22: title, six authors, container "2026 IEEE Conference on Secure and Trustworthy Machine
  Learning (SaTML)", pages 392-410). **The DOI resolves to this paper.**
- arXiv: 2405.15556, v1 24 May 2024, v2 1 Apr 2026 (no comments field).
- APA: Xiang, C., Wu, T., Zhong, Z., Wagner, D., Chen, D., & Mittal, P. (2026). Certifiably robust RAG against retrieval
  corruption. In *2026 IEEE Conference on Secure and Trustworthy Machine Learning (SaTML)* (pp. 392–410). IEEE.
  https://doi.org/10.1109/SaTML68715.2026.00029
- Numeric: C. Xiang, T. Wu, Z. Zhong, D. Wagner, D. Chen, and P. Mittal, "Certifiably Robust RAG against Retrieval
  Corruption," in *Proc. IEEE Conf. Secure and Trustworthy Machine Learning (SaTML)*, 2026, pp. 392–410,
  doi:10.1109/SaTML68715.2026.00029.
- Proposal [9]: authors, title, venue, DOI **verified**; the proposal omits pages (392–410).
- Note: Nie et al. cite an earlier version as "ICML 2024 Next Generation of AI Safety Workshop"; cite the SaTML version.

## Two-minute summary

RobustRAG defends the generation step, not the corpus. Given the top-k retrieved passages, some of which may be malicious, it
splits them into disjoint groups, asks the LLM for an answer from each group separately, and then combines these answers with
a secure aggregation rule (keyword-based or decoding-based). Because a bounded number of malicious passages can only influence
a bounded number of isolated responses, the authors can prove, for some queries, a lower bound on answer quality that holds
even against an adaptive attacker who knows the defence and can inject a limited number of passages. Evaluated on open-domain
QA and long-form generation over three datasets and three LLMs. The guarantee assumes the attacker controls only a minority of
the retrieved passages.

## Overlap with this thesis and how the thesis differs

- Post-retrieval defence vs the thesis's admission-time filters; no persistence/time dimension. Kept as a literature
  comparator only (proposal §3.1).
- Quote (abstract): "we isolate passages into disjoint groups, generate LLM responses based on the concatenated passages from
  each isolated group, and then securely aggregate these responses for a robust output."

## Threats to the thesis design or proposal claims

- Proposal: "an isolate then aggregate defense that generates responses from separated passage groups and combines them [9].
  Its certificates apply to certain queries under bounded corruption assumptions." — **accurate** for the v2/SaTML version.
- Relevant contrast: in the trial, exact search places five poison passages in all five top-5 slots, which violates a minority
  corruption assumption; Pathak & Sharma make the same point about RobustRAG (Section II). This is an argument the thesis can
  use for why RobustRAG is a comparator, not a solution, in its setting.
