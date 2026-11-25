"""`transformers` for a tir4b subprocess on a machine without it: the stand-in tokenizer (tools/igc/stand_in_tokenizer.py, limits in its
docstring). Only for the PC preflight and replays; put this folder first on PYTHONPATH, the repository root after it."""
from tools.igc.stand_in_tokenizer import AutoTokenizer, GenerationConfig  # noqa: F401
