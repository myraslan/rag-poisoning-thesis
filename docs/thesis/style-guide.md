# Style guide and pre-draft checklist

Prepared 22 Nov 2026 by the text agent (Claude Code, Opus 5.5), branch `text`. Sources: `docs/orchestrator-brief.md`
("Formatting", "Rules"), `docs/iliev-steps-to-follow.pdf`, `docs/thesis-plan.pdf` (AI-use rules, week 13),
`docs/decisions.md` (APA decided 22 Nov), `docs/literature/` (verified APA entries). The SRH Word template (eCampus,
not yet in `docs/`) overrides layout rules once the author adds it; the BST FAQ is not on disk either.

---

## 1. Formatting (brief and Iliev)

- Length: main text ≥ 20,000 words, ≈ 30,000 recommended, excluding contents, figures and appendices (brief); Iliev:
  "minimum of 20,000 words … roughly a minimum of 80 pages".
- Font Times New Roman 12 (Arial 11 or 12 allowed); line spacing 1.5; margins 2 cm; justified text.
- Table of contents, list of figures, list of tables (Word automatic fields). Recommended also: list of abbreviations
  (from `glossary.md` §A) and list of code snippets.
- No full page for a chapter title; no large white gaps; no bulky images; images keep their aspect ratio.
- Code only as short key snippets captioned "Code snippet N", never full pages of code (Iliev).
- At most one third of the figures from other works, and only with a citation (§5).
- Each abbreviation expanded once, at first use (Iliev: "ONLY the first time"); then the short form only.
- Similarity (plagiarism) ≤ 5% (brief; plan week 13 "self plagiarism check (limit: 5%)"). Text reused from the
  signed proposal may count as self-plagiarism: rewrite rather than paste, and ask Dr. Dag if unsure.
- Final deliverables: .docx (Prof. Iliev) and PDF.
- Heading depth: three levels (1, 1.1, 1.1.1) at most; numbered headings; no orphan subsections (a section with a
  single subsection).

## 2. Language conventions (author decides once, then applies everywhere)

Iliev: "Set a convention of your writing style and keep it consistent throughout your thesis."

| Choice | Options | Note |
|---|---|---|
| Spelling | British (protocol: "normalisation", "defence") or American (proposal mixes "defense") | Pick one; set Word's proofing language accordingly. Keep quoted titles as published (e.g. "Defenses") |
| Voice | "we", "I" or passive | Common in CS theses: "we" or passive; be consistent |
| Tense | Past for what was done and found; present for what a table/figure shows and for published knowledge | e.g. results: past; "Table N shows": present |
| Hedging | Gap claim always "to our knowledge, as of <date>" | protocol §1.3 |
| Preprints | Verbs "report", "find", "describe"; not "prove", "establish" | Brief: a preprint is called a preprint |
| Numbers | Proportions or percentages, one convention per measure; same decimals per measure | Suggest: rates in % with one decimal in text, proportions with 3 decimals in tables, or vice versa; decide once |
| Intervals | "0.12 [95% CI 0.04, 0.20]" at first use, then "0.12 [0.04, 0.20]" | Same format in text and tables |

Terms: use the preferred names in `glossary.md` §D; avoid protocol shorthands in prose ("global M", "ef 128").

## 3. APA 7 citations and references

Decided 22 Nov 2026: APA author–year (`docs/decisions.md`). The proposal used numeric [n]; the brief's numeric rule
("numbers increase in order of first mention") no longer applies.

### 3.1 In-text

- Parenthetical: (Zou et al., 2025). Narrative: Zou et al. (2025) report …
- Two authors: (Pathak & Sharma, 2026) in parentheses; "Pathak and Sharma (2026)" in running text.
- Three or more authors: first author + "et al." from the first citation (APA 7).
- Several works in one parenthesis: alphabetical, separated by semicolons: (Chen et al., 2026; Xian et al., 2025).
- Precise location for specific numbers and for every quotation: (Chen et al., 2026, Appendix D); (Xian et al., 2025,
  Section 5); quotations need a page or section number. The notes in `docs/literature/` record these locations.
- **Collisions to resolve** (once the pending works are cited):
  - Two Pathak & Sharma papers in 2026 (arXiv:2608.16044 and arXiv:2606.19692) → (Pathak & Sharma, 2026a, 2026b);
    letters by title order in the reference list.
  - "Chen et al. (2026)" would denote both Chen, Wang & Zhang (Poisoning the Neighborhood) and the "Divide and Doubt"
    paper → APA rule: write as many authors as needed to tell them apart, e.g. (Chen, Wang, & Zhang, 2026) if the
    other list starts differently; check the second author list first.
  - "Xu et al. (2026)": Bounded Provisional Visibility and the RAG security taxonomy (arXiv:2604.08304) → same rule.
  - Zou, W. (PoisonedRAG, 2025) and Zou, A. (GCG, 2023, cited in the old draft): if both are cited, APA requires
    initials in every in-text citation: (W. Zou et al., 2025).

### 3.2 Reference list

- Alphabetical by first author's surname; hanging indent; up to 20 authors written out.
- DOI as `https://doi.org/…`; arXiv DOI form `https://doi.org/10.48550/arXiv.<id>`.
- Cite the **published** version when it exists (venue verified on the publisher or proceedings page); otherwise the
  arXiv preprint with "[Preprint]". Never take a venue from a template header or an author's comment alone.
- Examples, copied from the verified notes (do not retype; copy from the note when building the list):

Preprint (no publisher page; `docs/literature/chen2026.md` → "Citation"):

> Chen, Y., Wang, Y., & Zhang, H. (2026). *Poisoning the neighborhood: A topology-aware topic-level attack on
> large-scale HNSW-based RAG systems* (arXiv:2610.21464) [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2610.21464

Preprint whose PDF carries a journal header but is not published (`pathak2026.md` → "Citation"; do not write IEEE
TIFS):

> Pathak, P. K., & Sharma, T. K. (2026). *Coverage is not containment: A fundamental limit of admission-time defenses
> against coordinated poisoning of vector retrieval* (arXiv:2608.16044) [Preprint]. arXiv.
> https://doi.org/10.48550/arXiv.2608.16044

Published conference paper that began as a preprint (`xian2025.md` → "Citation"; cite PMLR, not arXiv):

> Xian, X., Wang, G., Bi, X., Zhang, R., Srinivasa, J., Kundu, A., Fleming, C., Hong, M., & Ding, J. (2025). On the
> vulnerability of applying retrieval-augmented generation within knowledge-intensive application domains. In
> *Proceedings of the 42nd International Conference on Machine Learning* (Vol. 267, pp. 68292–68315). PMLR.
> https://proceedings.mlr.press/v267/xian25a.html

Journal article (`malkov2020.md` → "Citation"):

> Malkov, Y. A., & Yashunin, D. A. (2020). Efficient and robust approximate nearest neighbor search using hierarchical
> navigable small world graphs. *IEEE Transactions on Pattern Analysis and Machine Intelligence, 42*(4), 824–836.
> https://doi.org/10.1109/TPAMI.2018.2889473

Published journal version that replaces the proposal's preprint citation (`other-proposal-refs.md` → [3]):

> Douze, M., Guzhva, A., Deng, C., Johnson, J., Szilvasy, G., Mazaré, P.-E., Lomeli, M., Hosseini, L., & Jégou, H.
> (2026). The Faiss library. *IEEE Transactions on Big Data, 12*(2), 346–361. https://doi.org/10.1109/TBDATA.2025.3618474

- Preprints the brief singles out: Xu et al. (2026) is a preprint (no CBDCom); Kumar & Sahaym (2026), Nie et al.
  (2026), Chen et al. (2026), Pathak & Sharma (2026) are preprints. Published: Zou et al. (2025, USENIX Security),
  Xian et al. (2025, ICML/PMLR), Xiang et al. (2026, SaTML), Lee et al. (2018, NeurIPS), Lewis et al. (2020,
  NeurIPS), Izacard et al. (2022, TMLR), Douze et al. (2026, IEEE Trans. Big Data), Kwiatkowski et al. (2019, TACL,
  pp. 453–466), Thakur et al. (2021, NeurIPS Datasets and Benchmarks, "Heterogeneous").
- Web sources without DOI (OWASP, Hugging Face dataset and model cards, FAISS documentation and changelog): author or
  organisation, year (or n.d.), title, site, retrieval date where the content can change, URL; plus a saved copy in
  `sources/` (brief). Build these entries from the saved page, not from memory; the dataset type label is
  "[Data set]", software "[Computer software]" with the version (e.g. faiss-cpu 1.15.1).
- Unverified items stay out of the list or carry [UNVERIFIED] in drafts only; none in the submitted version.

## 4. Numbering and captions

- Author decision: **sequential** numbering (Figure 1, 2, …; Table 1, 2, …; Code snippet 1, 2, …), which matches
  Iliev's "Code snippet 1, 2, 3", or **chapter-based** (Figure 4.1). Pick one for all three kinds.
- Caption placement: APA 7 puts the number (bold) and the title (italic) **above** a table or figure and a "Note."
  below; the SRH template may say otherwise. Use Word's caption feature so the lists build automatically.
- Every figure, table and snippet is referred to in the text before it appears ("Table N shows …").
- Captions say what is plotted, which condition(s), which snapshot(s), what the lines and bands are, and n. Provisional
  captions are in `skeleton.md` and the outlines.
- Code snippets: "Code snippet N: <what it does>"; ≤ 15 lines; a note gives the source file and commit; only code that
  is pivotal to understanding (cohort score, threshold rule, index construction). No full functions with logging.

## 5. Figures

- At most one third of all figures from other works, each with a citation (Iliev; brief). Plan: zero or one (an HNSW
  schematic would be an own drawing "after Malkov & Yashunin, 2020"; an adapted figure counts as from another work).
- Own figures generated by script from `results/`; the script name and commit are recorded (e.g. in the figure note
  or Appendix C).
- Export as vector (PDF/EMF/SVG) or PNG ≥ 300 dpi at final size; never stretch (keep aspect ratio); font in figures
  ≥ 8 pt at printed size.
- One fixed colour and line style per condition across all figures (e.g. exact, incremental HNSW, rebuilt HNSW;
  none / global Mahalanobis / cohort); colour-blind-safe palette; readable in greyscale.
- x-axis for trajectories: snapshot s labelled "clean passages since injection (thousands)"; mark s = 0, 45, 90.
- Show per-order lines or bands when the protocol says trajectories are shown per order (protocol §8.2); say which in
  the caption.

## 6. Numbers come from scripts

- Brief: "every number in the text is taken from files in results/ by a script, never copied by hand."
- What counts: every measured or derived value in text, tables, figures and captions, including counts from
  `manifest/` (eligible targets, |G|, lengths), thresholds, rates, intervals, runtimes and software versions.
- Design constants of the frozen protocol (k = 5, M = 16, seeds, Δ = 0.10) may be written from the protocol; check
  them against the config files at the end (checklist item).
- Literature numbers come from the notes, with the paper location, never from memory or from the gap re-check alone.
- Proposed workflow (to be agreed with the experiments agent; not yet built):
  1. Analysis scripts write `results/<group>/summary/*.csv` and one keyed file of thesis numbers (key, value, rounding,
     source file, script, commit), e.g. key `rq1.paraphrase.hit_diff_s90`, value `<estimate> [<lower>, <upper>]` (format only; no value implied).
  2. Tables are produced as CSV/Word tables by script and inserted, not retyped.
  3. Before each draft goes out, a checker extracts every number from the exported .docx text and lists those not
     found in the keyed file (exceptions: section numbers, years, protocol constants on an allow list).
- Rounding happens in the script (one rule per measure), never by hand.
- Report negative and unexpected results as they are; nulls with their decision label (protocol §8.3).

## 7. Integrity rules for the text

- The author writes the first draft of every chapter (plan "AI-use rules"; brief "Directions" 3). AI tools give
  outlines, feedback and language edits only; every use logged in `docs/ai-usage-log.md`.
- No "first" claims beyond the dated gap statement; see the "Do not claim" list in `outline-literature-review.md`.
- Every cited source has a DOI or arXiv ID checked against the source, and a saved copy in `sources/`.
- Hygiene words: never describe a threshold as tuned on test data; say "calibrated on the separate clean calibration
  set" (protocol §6.1).

---

## 8. Checklist before each draft (run every time)

Content and claims
- [ ] Every RQ is quoted verbatim as in proposal §2.4 (no reworded RQs).
- [ ] The gap statement matches protocol §1.3 and carries its search date (re-dated after the W13 search).
- [ ] No item from the "Do not claim" list appears (search the draft for "first", "novel", "no prior", "for the first
      time", "CBDCom", "TIFS", "centroid", "about 90%").
- [ ] Every preprint is called a preprint; every published work cites its published version.
- [ ] Every primary result has its decision label; secondary results are labelled descriptive.
- [ ] Limitations and deviations since the last freeze are mentioned (`docs/deviations.md`).

Numbers
- [ ] Every number in text, tables and captions is in the keyed numbers file or on the allow list (checker run).
- [ ] Same decimals per measure; same CI format everywhere.
- [ ] Protocol constants in the text match the frozen protocol and the configs.

Terms and abbreviations
- [ ] Each abbreviation expanded exactly once, at its first use (search the draft for each entry of `glossary.md`
      §A; the abstract rule applied as decided).
- [ ] Preferred terms from `glossary.md` §D only; no protocol shorthands in prose; "trial" vs "pilot" correct; s, not t.
- [ ] One spelling convention (British or American), one voice, one tense rule.

Citations
- [ ] Every in-text citation has a reference-list entry and vice versa.
- [ ] Two-author "&" vs "and" correct; "et al." from first citation for three or more authors; collisions resolved
      (2026a/b; extra author names where "et al." forms coincide).
- [ ] Every quotation and specific number has a section or page.
- [ ] Every cited source is saved in `sources/`; web sources have URL and access date.

Figures, tables, code
- [ ] Every figure/table/snippet is cited in the text before it appears and has a caption in the chosen format.
- [ ] Figures from other works ≤ one third, each cited; no distorted or bulky images; no big white gaps.
- [ ] Code only as "Code snippet N", ≤ 15 lines, source file and commit noted.
- [ ] Lists of figures, tables (and snippets, abbreviations) regenerated.

Format
- [ ] Template / font / 1.5 spacing / 2 cm margins / justified; no full-page chapter titles.
- [ ] Word count of chapters 1–7 recorded against `skeleton.md` budgets.
- [ ] Similarity check ≤ 5% (W13 and before submission); proposal text not pasted.
- [ ] AI-use log updated for this draft.
