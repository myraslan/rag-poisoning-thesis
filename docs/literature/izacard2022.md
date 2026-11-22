# izacard2022 — Contriever (Izacard et al.)

Proposal reference: [17]. Saved copy: `sources/izacard2021_contriever.pdf` (arXiv v4, 29 Aug 2022).

## Citation

- Authors: Gautier Izacard, Mathilde Caron, Lucas Hosseini, Sebastian Riedel, Piotr Bojanowski, Armand Joulin, Edouard Grave.
- Published: *Transactions on Machine Learning Research* (TMLR), 2022. Evidence: the arXiv v4 PDF is the TMLR camera-ready; its
  header on every page reads "Published in Transactions on Machine Learning Research (08/2022)" and p. 1 gives "Reviewed on
  OpenReview: https://openreview.net/forum?id=jKN1pXi7b0". The OpenReview and DBLP pages themselves could not be loaded
  (bot-verification pages, 2026-11-22), so the venue is verified from the paper's own published-version header only.
- arXiv: 2112.09118, v1 16 Dec 2021 … v4 29 Aug 2022.
- APA: Izacard, G., Caron, M., Hosseini, L., Riedel, S., Bojanowski, P., Joulin, A., & Grave, E. (2022). Unsupervised dense
  information retrieval with contrastive learning. *Transactions on Machine Learning Research*.
  https://openreview.net/forum?id=jKN1pXi7b0
- Numeric: G. Izacard, M. Caron, L. Hosseini, S. Riedel, P. Bojanowski, A. Joulin, and E. Grave, "Unsupervised Dense
  Information Retrieval with Contrastive Learning," *Trans. Mach. Learn. Res.*, 2022.
- Proposal [17]: TMLR 2022 **verified** (as above).

## Two-minute summary

Dense retrievers trained on large labelled datasets transfer poorly to new domains, where BM25 often wins. Contriever trains a
BERT-base bi-encoder without labels, using contrastive learning: positive pairs are built from the same document (independent
random cropping), negatives come from a large queue maintained with a momentum (MoCo) encoder. A query or document is
represented by averaging the last-layer hidden states, and relevance is the dot product. Unsupervised, it beats BM25 on 11 of
15 BEIR datasets for Recall@100; fine-tuned on MS MARCO it is strong on BEIR; it also works multilingually. Quote (Section 3):
"the representation f(q) (resp. f(d)) for a query (resp. document) is obtained by averaging the hidden representations of the
last layer."

## Overlap with this thesis and how the thesis differs

- The thesis's retriever. The proposal's "mean pooling over non padding tokens and unnormalised inner product scores" is
  consistent with the paper's average pooling and dot-product relevance.
- Xian et al. (Section 4) report that Contriever's embedding norm grows with text length — relevant for the L2-norm baseline.

## Threats to the thesis design or proposal claims

- None. Note that PoisonedRAG used Contriever as its default retriever (Zou et al., Section 5.1), so the trial and thesis keep
  the attack's own retriever.
