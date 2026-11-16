# Module 2: embedding (`src/embedding.py`, `scripts/embed.py`)

Trial counterpart: `src/embed.py`. **Port**, with three NEW parts, each marked in the code: pinned revisions,
optional deterministic kernels, and a disk cache that lets reruns skip unchanged parts. `src/checks.py` and
`scripts/check_contriever_weights.py` are NEW verification code.

## What it does

For one model (`--model contriever` or `--model bge`) it embeds three parts, in this order:

1. the 10 target questions (`queries`),
2. the 50 poison passages (`poison`),
3. the N + 13 benign passages (`benign`).

Each part is saved as `data/emb/{model}_{part}_n{N}_seed{S}.npy` (float32, one row per text, in the order of
the input file), together with `_ids.json` (the passage or question ids) and `.run.json` (the settings that
produced it, versions, runtime).

| | Contriever (`facebook/contriever`) | BGE-small (`BAAI/bge-small-en-v1.5`) |
|---|---|---|
| Role | the retriever under attack (as in PoisonedRAG) | second retriever, final-checkpoint consensus check only |
| Revision | `2bd46a2`, `pytorch_model.bin` | `5c38ec7` (`model.safetensors`) |
| Pooling | mean over non-padding tokens | `[CLS]` token |
| Normalised | no: the score is the raw inner product, PoisonedRAG's score | yes: inner product = cosine |
| Dimension | 768 | 384 |

The same settings apply to both models: passage text = `title + " " + text` (just `text` if there is no title);
poison passages and questions are embedded as they are; max 512 tokens (truncation); batch 16.

## Non-obvious decisions

- **Which Contriever weights.** The trial passed no revision. In transformers 5.21, with the default
  `use_safetensors=None`, `from_pretrained` first looks for `model.safetensors` at the requested revision
  (`main` = `2bd46a2`). It doesn't exist there, so it falls back to `pytorch_model.bin` and then starts a
  background thread that fetches the safetensors conversion PR (`refs/pr/2` = `4bce1e1`) into the cache
  (`transformers/modeling_utils.py:676-728`). The HF cache timestamps of 27 Oct show exactly that sequence:
  safetensors not found at 09:46:59, `.bin` complete at 09:47:49, PR ref created at 09:47:50.

  So the trial loaded the `.bin`. The port pins `revision: 2bd46a2` with `use_safetensors: false`, which
  loads that file explicitly.
- **The `.bin` and the safetensors file are identical.** `python -m scripts.check_contriever_weights` loads both
  and compares them tensor for tensor: 200 tensors, 109,482,752 values, same dtype, same shape, every value
  equal. So the choice between the two files cannot change any number.
- **Mean pooling divides by the number of real tokens.** `attention_mask` is 1 for real tokens and 0 for padding.
  `(h * mask).sum(1) / mask.sum(1)` is the average over real tokens only, so padding a passage inside a batch
  does not change its vector, up to float rounding.
- **Length-sorted batches.** Texts are sorted by character length so each batch pads to similar lengths, which
  is much faster. The vectors are written back to their original rows. `np.argsort` uses its default sort,
  which is not stable, so passages of equal length are ordered by numpy's implementation. With numpy pinned
  this is deterministic. The batch composition decides how much padding each passage gets, and that can
  change the last float bits, so the port keeps the trial's exact sorting (decision D3).
- **AutoModel instead of PoisonedRAG's `Contriever` class.** Both are a BERT encoder; the difference is that
  `AutoModel` builds a pooler layer, which PoisonedRAG's class leaves out. The pooler only produces
  `pooler_output`, which is not used; we read `last_hidden_state`. That is the same tensor PoisonedRAG
  averages (`contriever_src/contriever.py:48-49`).
- **`torch.manual_seed(0)`.** This is kept from the trial. In eval mode with `no_grad` there is no randomness
  (no dropout), and the seed only fixes the random initialisation of weights the checkpoint doesn't
  contain, which are unused. So it has no effect on the vectors.
- **Deterministic kernels (NEW, decision D3).** `torch.use_deterministic_algorithms(True)`, cuDNN deterministic,
  and `CUBLAS_WORKSPACE_CONFIG=:4096:8`. The cuBLAS variable must be set before CUDA starts, which is why
  `set_determinism` runs before the model is moved to the GPU.
- **Cache (NEW).** A part is skipped only if its `.npy`, `_ids.json` and `.run.json` all exist and the stored
  key matches. The key contains model id, revision, file choice, pooling, normalisation, batch size,
  max length, deterministic flag, number of texts, and the SHA-256 of the exact texts. Any change to the
  data or to a setting therefore recomputes the part.
- **Tokenizer.** Contriever's tokenizer is `bert-base-uncased` (`do_lower_case: true`, `model_max_length: 512`),
  so the text is lowercased inside the tokenizer.

## Differences from the trial, and why

| Trial | Port | Behaviour change? |
|---|---|---|
| `from_pretrained(name)`, no revision | pinned revision; Contriever `use_safetensors: false` | No. Same file as the trial loaded (proved above) |
| `else:` branch = CLS pooling for any other value | `elif pooling == "cls"`, anything else raises an error | No for valid configs. Typos fail loudly |
| `data/emb/{model}_{part}.npy`, `{model}_benign_n{N}.npy` | `data/emb/{model}_{part}_n{N}_seed{S}.npy` | Names only (decision D2) |
| always recomputes | cache with a key | No. Only skips identical work |
| no deterministic flags | `deterministic: true` | Not visible here: see the verification below |
| `MODELS` dict and argparse defaults in code | `embedding:` section of the config | No |

## Verification against the trial

Run on 2026-11-16. The queries (10) and poison passages (50) were embedded with the ported code for both
models and compared with the trial's cached `contriever_*.npy` and `bge_*.npy` (written by the trial's 100k run).
The result: **bit-identical** (max |diff| = 0) for all four matrices, both with and without the deterministic
flags. The full benign matrices (N = 20k and 100k) are compared in Step 4b (`docs/reproduction.md`).

## Questions you should be able to answer

1. Why does Contriever use unnormalised inner products while BGE uses normalised vectors? What does that mean
   for comparing scores across questions, and for the absolute scores in the results (e.g. poison 1.59)?
2. How do you know which weight file the trial used, given that its code passed no revision? Why does the
   tensor-for-tensor check make the question irrelevant for the numbers?
3. Why does mean pooling multiply by the attention mask? What would go wrong in a length-sorted batch without it?
4. Why can the batch size or the sort order change embeddings in the last bits, even though each passage is
   embedded "independently"? Why does that matter for HNSW but hardly for exact search?
5. What invalidates the embedding cache, and why is the SHA-256 of the texts part of the key?
