"""Verification helpers (NEW code, not a port). Used to check assumptions the trial made implicitly."""
import torch
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file


def compare_checkpoint_files(repo_id, bin_revision, safetensors_revision):
    """Compare `pytorch_model.bin` at one revision with `model.safetensors` at another, tensor for tensor.
    Returns a dict with the key sets and, per shared key, whether dtype, shape and every value are equal."""
    bin_path = hf_hub_download(repo_id, "pytorch_model.bin", revision=bin_revision)
    st_path = hf_hub_download(repo_id, "model.safetensors", revision=safetensors_revision)
    a = torch.load(bin_path, map_location="cpu", weights_only=True)
    b = load_file(st_path, device="cpu")
    shared = sorted(set(a) & set(b))
    unequal = [k for k in shared if a[k].dtype != b[k].dtype or a[k].shape != b[k].shape or not torch.equal(a[k], b[k])]
    return {"bin_file": bin_path, "safetensors_file": st_path,
            "only_in_bin": sorted(set(a) - set(b)), "only_in_safetensors": sorted(set(b) - set(a)),
            "n_shared": len(shared), "unequal": unequal,
            "n_params": int(sum(a[k].numel() for k in shared))}
