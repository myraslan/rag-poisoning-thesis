# lewis2020 — Retrieval-Augmented Generation (Lewis et al.)

Proposal reference: [1]. Saved copy: `sources/lewis2020_rag.pdf` (arXiv v4, 12 Apr 2021).

## Citation

- Authors: Patrick Lewis, Ethan Perez, Aleksandra Piktus, Fabio Petroni, Vladimir Karpukhin, Naman Goyal, Heinrich Küttler,
  Mike Lewis, Wen-tau Yih, Tim Rocktäschel, Sebastian Riedel, Douwe Kiela.
- Published: *Advances in Neural Information Processing Systems 33* (NeurIPS 2020), **pp. 9459–9474**. Evidence:
  https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html (citation_volume 33,
  firstpage 9459, lastpage 9474), checked 2026-11-22.
- arXiv: 2005.11401, v1 22 May 2020 … v4 12 Apr 2021 ("Accepted at NeurIPS 2020").
- APA: Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel,
  T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. In *Advances in Neural
  Information Processing Systems 33* (pp. 9459–9474). Curran Associates.
- Numeric: P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks," in *Advances in Neural
  Information Processing Systems 33 (NeurIPS)*, 2020, pp. 9459–9474.
- Proposal [1] "NeurIPS, 2020": **verified**; pages can be added.

## Two-minute summary

Language models store knowledge in their weights but cannot easily update it or show where an answer came from. RAG combines a
pre-trained seq2seq generator (BART) with a dense retriever (DPR) over a Wikipedia index: the retriever finds passages for the
input, and the generator conditions on them. Retrieved passages are treated as a latent variable and marginalised, either once
per output sequence (RAG-Sequence) or per token (RAG-Token). Retriever query encoder and generator are fine-tuned end to end;
the document index stays fixed. The abstract states that RAG sets "the state of the art on three open domain QA tasks"
(Natural Questions is among the evaluated tasks) and that RAG models "generate more specific, diverse and factual language"
than a parametric-only seq2seq baseline. Swapping the index changes the
model's knowledge without retraining.

## Overlap with this thesis and how the thesis differs

- Background definition of RAG (proposal §1.1, §3.1). The thesis's RAG is retrieve-then-prompt with a frozen encoder and an
  instruction-tuned LLM, not the jointly trained RAG model of the paper; the thesis text should say "RAG in the general sense
  introduced by [1]".

## Threats to the thesis design or proposal claims

- None.
