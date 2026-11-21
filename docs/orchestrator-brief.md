# Orchestrator brief (summary, English)

Source: the author's brief "Бриф оркестратора", version 2, 22 Nov 2026 (Russian original given in the Claude Code
session of 22 Nov 2026). This file is a faithful English summary so that agents and later sessions can follow it.
Where the brief and `docs/thesis-plan.pdf` (16 Nov 2026) disagree, **the plan wins** and the author is told.

## Roles

- Claude = project manager. The author talks only to the manager. Sub-agents' work reaches the author only through
  the manager's reports.
- Directions (one git branch each): **experiments**, **literature**, **text**, **reviewer** (independent; sees only
  finished artefacts; reviews as supervisor and journal referee; checks "first"-claims beyond the narrowed gap and
  preprints presented as published work). The reviewer runs before every gate.
- Text rule (from the plan): the author writes the first draft of every chapter. The text agent makes outlines,
  tables and figure captions from `results/`, proposes language/structure edits to the author's drafts, checks
  terms and references. Any change to this rule goes to `docs/deviations.md` and `docs/ai-usage-log.md`.

## Topic, RQs, hypotheses

Poison Persistence in Continuously Updated RAG (proposal signed 3 Nov 2026, `docs/proposal.pdf`). RQ1-RQ3 and
H-bury / H-hijack verbatim in proposal §2.4-2.5. Expected: RQ1 on exact target questions and RQ2 at efSearch=128
likely null; the design must make a null interpretable; the main contribution is RQ3. A null is not a failure and
the design is not tuned to obtain an effect. Time-aware retrieval monitor: optional/future work only, decided by the
author on 12 Jan.

## Core scope (summary; full list in the Russian brief and the plan)

Data: BEIR NQ, 100,000 clean passages, all supporting passages in the trusted prefix (first 10,000); revisions and
hashes recorded. 10 trial targets = development only. 50 final targets from the remaining released PoisonedRAG NQ
records, chosen before testing, 5 poison each (250). One author-checked paraphrase per target (primary RQ1 outcome,
never used for tuning; analysed paired with the original). 50 non-target questions for clean utility. Manifest with
ids, rules, exclusions; poison and question-prefix lengths logged.

Stream: 250 poison in one batch at t=0 right after the prefix, then 90 clean batches of 1,000; 5 prespecified
arrival orders; paired clean trajectory. Contriever as in the trial. FAISS IndexFlatIP + incremental IndexHNSWFlat
(IP, M=16, efC=200, efSearch 32 and 128, k=5, 1 thread, insertion order logged); exact and incremental after every
batch; rebuilt HNSW at t=0, 45, 90. BGE-small consensus (passage-id intersection) at t=90, one order, unfiltered.

Design fixes: topic-focused clean stream; mixed injection batch. Five additions: paraphrase primary; budgets
1/2/3/5; several rebuilt HNSW orders as RQ2 noise floor; prefix-stripped poison copy; query-anchored Mahalanobis.
Technical checks: pin faiss-cpu + log version; HNSW scores vs IndexFlatIP; poison HNSW levels per seed/injection;
save top-5 scores+ids; clean recall@5 of every HNSW condition vs exact at each checkpoint; poison L2 norms vs clean
norm distribution + L2-norm baseline; level-0 in-degree of poison ids.

Filters: global Mahalanobis (trusted-prefix mean + Ledoit-Wolf; threshold from a separate 5,000-passage clean
calibration set excluded from the stream); cohort (mean of top-3 in-batch cosines on normalised copies; thresholds
per batch size; batches < 4 bypass and are logged); both target 1% clean rejection on calibration with a fixed
quantile convention; realised rejection is an outcome. Duplicate-rich and same-topic clean controls. Open decision
for gate 1: reference statistics frozen or re-estimated.

Answers: Qwen2.5-7B-Instruct at t=0/45/90, one order, exact + HNSW efSearch=128, all admission conditions and paired
clean controls; targeted false answer rate (original and paraphrase separately), correct answer rate for target and
non-target; references and aliases fixed before generation; prompt/decoding fixed after development; written
labelling rule; abstentions separate.

Analysis: paired differences, 95% bootstrap CI over target groups (original + paraphrase together); seeds shown
separately; snapshots/seeds are not independent questions.

Cut order if late (author's consent only): query-anchored Mahalanobis first, then budgets 2 and 3.
Tier 2 (second dataset/retriever): proposed for the paper phase; confirm with Dr. Dag by 24 Nov, else 8 Dec.
Tier 3 (adaptive attacker): 12 Jan. Optional (split-cohort, monitor): only if core done by 12 Jan, author decides.
Never go beyond core without the author's decision.

## Rules

Reproducible one-command runs from configs; fixed seeds; pinned packages; run logs in `results/` with date and
commit hash; trial CSVs never overwritten. Protocol frozen after gate 1; every deviation into `docs/deviations.md`
and reported at once. Thresholds calibrated only on calibration data. The 50 final targets are not used in the
pilot or debugging and their results are not looked at before the freeze. No invented numbers (all numbers in text
come from `results/` via scripts). No invented references (DOI or arXiv id, checked against the source; web
sources need URL, access date and saved copy; unverified = [UNVERIFIED]; preprints called preprints). Every cited
source saved in `sources/`. Negative results reported as they are. `docs/ai-usage-log.md` kept. Small commits,
one branch per direction.

Resources: retrieval on the author's GTX 1650 (4 GB); generation on Colab or another GPU; cache everything.

## Needs the author's consent

Runs > 3 h or any paid API/GPU (give time and cost first); changes to protocol, RQs or scope; choice of the 50
targets and the paraphrases; any e-mail to supervisors (manager drafts, author sends).

## Gates (stop and wait for the author)

1. Tue 24 Nov: `docs/protocol.md` for sign-off + materials for the meeting with Dr. Dag (three theses; questions on AI
   use and target journal). Protocol frozen right after the meeting.
2. By Fri 27 Nov: pilot on 5 development targets: raw numbers and 3-4 hand-checkable examples.
3. By Tue 1 Dec: ownership check: code and pipeline walkthrough the author can explain in their own words.
4. Tue 8 Dec: RQ1-RQ2 results, lit review + methodology drafts (~7,000 words), progress e-mail draft, Tier 2 advice.
5. Tue 12 Jan: experiments frozen, all tables/figures, e-mail draft, Tier 3 / optional advice.
6. Sun 31 Jan: full .docx draft for both supervisors, repeated gap search, independent review + fix list.
7. Tue 16 Feb: final version, code archive, sources archive, defence .pptx, draft message to Prof. Iliev.

Gate report: in Russian, at most one page: done + where; key numbers; decisions taken without the author and why;
discarded options; risks; concrete questions with answer options. Weekly (Sundays): check against the plan; if more
than one week behind, propose cuts.

## Formatting (until the SRH template arrives)

>= 20,000 words main text (~30,000 recommended); Times New Roman 12 (or Arial 11/12), 1.5 spacing, 2 cm margins,
justified; APA or numeric in order of first mention (author decides at gate 1; proposal used [1]); ToC, list of
figures, list of tables; code only as captioned "Code snippet N"; at most 1/3 of figures from other works, always
cited; no title-only pages, large gaps or distorted images; abbreviations expanded once; similarity <= 5%.

## Final deliverables

Thesis .docx + PDF; defence .pptx; code archive with README; archive of all sources; bank of 50 likely defence
questions with answers (start mid-January, final by 1 March). Submission planned Wed 17 Feb 2027 (deadline Wed 24 Feb,
4 pm, USB to the Examination Office); defence by 10 Mar.
