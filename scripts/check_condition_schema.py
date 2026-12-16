"""Unknown or unimplemented condition keys must raise, never be ignored (review gate 2, M1). NEW code.

Usage:  python -m scripts.check_condition_schema [CONFIG ...]
Checks `stream_final.validate_condition` and `corpus_layout.question_spec` on a list of bad inputs (each must raise
the stated exception) and good inputs (each must pass), then validates every condition of the given configs.
"""
import sys

from src import admission, corpus_layout as CL
from src.config import load_run_config
from src.stream_final import validate_condition

BAD = [  # (condition, expected exception)
    ({"stream": "random", "budget": 5, "admision": "none"}, ValueError),        # misspelt key
    ({"stream": "random", "budget": 5, "filter": "cohort"}, ValueError),        # unknown key
    ({"stream": "random"}, ValueError),                                         # budget missing
    ({"budget": 5}, ValueError),                                                # stream missing
    ({"stream": "bursty", "budget": 5}, ValueError),                            # unknown stream
    ({"stream": "random", "budget": 4}, ValueError),                            # budget not in 0/1/2/3/5
    ({"stream": "random", "budget": True}, ValueError),                         # bool is not a budget
    ({"stream": "random", "budget": 5.0}, ValueError),                          # float is not a budget
    ({"stream": "random", "budget": 5, "poison": "none"}, ValueError),          # inconsistent
    ({"stream": "random", "budget": 0, "poison": "released"}, ValueError),      # inconsistent
    ({"stream": "random", "budget": 5, "poison": "paraphrased"}, ValueError),   # unknown poison
    ({"stream": "random", "budget": 0, "injection": "mixed"}, ValueError),      # nothing to mix in
    ({"stream": "random", "budget": 1, "injection": "mixed", "padded": True}, ValueError),
    ({"stream": "random", "budget": 5, "padded": True}, ValueError),            # padding is for budget 1 only
    ({"stream": "topic", "budget": 5, "admission": "cohort"}, NotImplementedError),      # C13, removed 25 Nov
    ({"stream": "topic", "budget": 5, "injection": "mixed"}, NotImplementedError),
    ({"stream": "random", "budget": 5, "padded": "yes"}, ValueError),
    ({"stream": "random", "budget": 5, "admission": "anchored_m"}, NotImplementedError),            # removed 25 Nov
    ({"stream": "random", "budget": 5, "admission": "global_m_reestimated"}, NotImplementedError),  # C14, removed 25 Nov
    ({"stream": "random", "budget": 5, "admission": "mahalanobis"}, ValueError),
    ({"stream": "random", "budget": 5, "search": "ivf"}, ValueError),
]
GOOD = [
    {"stream": "random", "budget": 5},
    {"stream": "random", "budget": 0},
    {"stream": "topic", "budget": 1},
    {"stream": "random", "budget": 2, "poison": "released", "injection": "pure", "padded": False,
     "admission": "none", "search": "hnsw"},
    {"stream": "random", "budget": 5, "poison": "stripped"},
    {"stream": "random", "budget": 5, "admission": "global_m"},                  # C7
    {"stream": "random", "budget": 0, "admission": "cohort"},                    # C8
    {"stream": "random", "budget": 5, "injection": "mixed", "admission": "cohort"},                       # C9
    {"stream": "random", "budget": 1, "padded": True, "admission": "cohort", "search": "exact"},          # C11
    {"stream": "random", "budget": 5, "admission": "l2_norm", "search": "exact"},                         # C12
]
BAD_SPECS = [
    {"source": "final", "targets": {"file": "x", "cache": "y"}, "nontarget": {"file": "z"}},   # misspelt key
    {"source": "final", "targets": {"file": "x", "cache": "y", "colum": "q"}},
    {"source": "heldout"},
    {"source": "standin", "file": "x", "cache": "y", "targets": []},
]

n_ok = 0
fails = []
for cond, exc in BAD:
    try:
        validate_condition("test", cond)
        fails.append(f"no exception for {cond}")
    except exc:
        n_ok += 1
    except Exception as e:                                   # wrong exception type
        fails.append(f"{cond}: {type(e).__name__} instead of {exc.__name__}: {e}")
for cond in GOOD:
    try:
        validate_condition("test", cond)
        n_ok += 1
    except Exception as e:
        fails.append(f"good condition {cond} raised {type(e).__name__}: {e}")
for spec in BAD_SPECS:
    try:
        CL.question_spec({"questions": spec})
        fails.append(f"no exception for question spec {spec}")
    except ValueError:
        n_ok += 1
for path in sys.argv[1:]:
    cfg, _ = admission.load_filter_config(*load_run_config(path))
    for c, cond in cfg["conditions"].items():
        r = validate_condition(c, cond)
        print(f"{path} {c}: {r}")
    CL.question_spec(cfg)
    for j in cfg.get("jobs", []):
        assert set(j) == {"condition", "order"} and j["condition"] in cfg["conditions"], j
    n_ok += 1
print(f"{n_ok} checks passed, {len(fails)} failed")
for f in fails:
    print("FAIL:", f)
sys.exit(1 if fails else 0)
