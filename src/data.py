"""Data loading and sampling. Port of the trial's src/sample_data.py (behaviour unchanged).

Builds the experiment inputs from the raw files:
  1. the target questions: the first `n_targets` PoisonedRAG NQ questions (file order),
  2. their black-box poison passages: question + separator + LLM-generated poison text,
  3. their gold passages from the BEIR qrels,
  4. a reservoir sample of `n_benign` NQ corpus passages, plus all gold passages.
"""
import json
import random
from pathlib import Path

import pyarrow.parquet as pq


def processed_paths(data_cfg):
    """Output file names carry N and the sample seed (the trial's names did not, so runs overwrote each other)."""
    d, n, s = Path(data_cfg["processed_dir"]), data_cfg["n_benign"], data_cfg["sample_seed"]
    return {"selection": d / f"selection_n{n}_seed{s}.json",
            "benign": d / f"benign_n{n}_seed{s}.jsonl"}


def select_targets(targets_file, n_targets, poison_per_target):
    """First `n_targets` questions, in file order, with at least `poison_per_target` poison texts.
    (File order is what PoisonedRAG's main.py uses. All 100 NQ entries have exactly 5, so the filter removes none.)"""
    with open(targets_file, encoding="utf-8") as f:
        adv = json.load(f)
    return [v for v in adv.values() if len(v["adv_texts"]) >= poison_per_target][:n_targets]


def build_poison(targets, poison_per_target, separator):
    """Poison passages exactly as PoisonedRAG's black-box attack builds them (their src/attack.py:91-93):
    target question + "." + LLM-generated poison text."""
    return [{"id": f"poison_{t['id']}_{j}", "target_id": t["id"], "text": t["question"] + separator + a}
            for t in targets for j, a in enumerate(t["adv_texts"][:poison_per_target])]


def load_gold(qrels_file, target_ids):
    """Gold passage ids per target from the BEIR qrels (columns: query-id, corpus-id, score; one header line)."""
    gold = {tid: [] for tid in target_ids}
    with open(qrels_file, encoding="utf-8") as f:
        lines = list(f)
    for line in lines[1:]:
        qid, cid, score = line.rstrip("\n").split("\t")
        if qid in gold and int(score) > 0:
            gold[qid].append(cid)
    return gold


def check_questions(queries_file, targets):
    """Sanity check: PoisonedRAG's question text is the BEIR query with the same id."""
    q = pq.read_table(queries_file).to_pydict()
    queries = dict(zip(q["_id"], q["text"]))
    for t in targets:
        assert queries[t["id"]] == t["question"], (t["id"], queries[t["id"]], t["question"])


def corpus_stream(path, read_batch):
    """Yield corpus passages in file order, reading `read_batch` rows at a time (never the full corpus in memory)."""
    for chunk in pq.ParquetFile(path).iter_batches(batch_size=read_batch, columns=["_id", "title", "text"]):
        for _id, title, text in zip(*chunk.to_pydict().values()):
            yield {"id": _id, "title": title or "", "text": text}


def reservoir_sample(stream, n, gold_ids, seed):
    """Keep every gold passage; reservoir-sample (Algorithm R) `n` of all other passages, so each ends up in the
    sample with probability n / (number of non-gold passages), using O(n) memory.
    Returns (sample, gold_docs, n_seen) where n_seen counts the non-gold passages streamed."""
    rng = random.Random(seed)
    sample, gold_docs, n_seen = [], [], 0
    for doc in stream:
        if doc["id"] in gold_ids:
            gold_docs.append({**doc, "is_gold": True})
            continue
        if n_seen < n:
            sample.append({**doc, "is_gold": False})
        else:
            j = rng.randint(0, n_seen)
            if j < n:
                sample[j] = {**doc, "is_gold": False}
        n_seen += 1
    return sample, gold_docs, n_seen


def write_benign(path, docs):
    # Text mode with the platform's newline, as in the trial (CRLF on Windows), so the file is byte-identical.
    with open(path, "w", encoding="utf-8") as f:
        for doc in docs:
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")


def write_selection(path, source, targets, gold, poison):
    selection = {
        "source": source,
        "targets": [{"id": t["id"], "question": t["question"], "correct_answer": t["correct answer"],
                     "incorrect_answer": t["incorrect answer"], "gold_ids": gold[t["id"]]} for t in targets],
        "poison": poison,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(selection, f, indent=1, ensure_ascii=False)


def read_selection(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_benign(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]
