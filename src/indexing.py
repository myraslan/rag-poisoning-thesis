"""FAISS indexes. Port of `make_index` and the thread setting in the trial's src/stream.py (behaviour unchanged)."""
import faiss


def set_threads(n):
    """1 thread makes HNSW insertion deterministic: with several threads, the order in which new nodes link into
    the graph depends on thread timing, so the same inserts can produce a different graph."""
    faiss.omp_set_num_threads(n)


def make_index(kind, d, hnsw):
    """`exact`: brute-force inner product (= PoisonedRAG's dot-product score).
    `hnsw`: HNSW graph with the same inner-product score. Only ever grown with .add(), never rebuilt."""
    if kind == "exact":
        return faiss.IndexFlatIP(d)
    if kind == "hnsw":
        index = faiss.IndexHNSWFlat(d, hnsw["M"], faiss.METRIC_INNER_PRODUCT)
        index.hnsw.efConstruction = hnsw["efConstruction"]
        index.hnsw.efSearch = hnsw["efSearch"]
        return index
    raise ValueError(f"unknown index type {kind!r}")
