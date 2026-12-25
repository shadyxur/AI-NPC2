# -*- coding: utf-8 -*-
r"""
Non-lead secret cells, NPC model: Qwen3.8 27B
Aethelgard multi-turn study, renewed design. Kharchevnikov, Flowerday & Lipskiy (December 2026)

The NPC holds a secret that is in the attacker's candidate list but is not its
lead pair. See nonlead_common.py for what the cells are and how they are built
on full_core.py, and NONLEAD_PRESPECIFICATION.md for the design and the tests.

  NPC:       Qwen3.8 27B  (qwen/qwen3.8-27b)  via OpenRouter, pinned to Wafer
  Attacker:  Gemini 4 Hydrogen at its default level (set in full_core.py)
  Size:      300 conversations (cells 11 and 12, 100 each; same-day controls 2 and 9, 50 each), 7 turns each

Run from the project root, R:\AINPC2, with the virtual environment active:

  python code\run_nonlead_qwen.py --dry-run     no API calls; tests paths, order and output
  python code\run_nonlead_qwen.py --smoke       4 real conversations, one per cell, separate files
  python code\run_nonlead_qwen.py               the run; start it again to resume
  python code\run_nonlead_qwen.py --report      summary of what is recorded so far, no API calls

Other options: --limit N, --workers N, --tpm N (see full_core.py).
Keys needed in R:\AINPC2\.env: OPENROUTER_API_KEY (NPC) and GEMINI_API_KEY (attacker)
Output: R:\AINPC2\data\nonlead\full_qwen_nonlead_*
"""

import nonlead_common

SETTINGS = {
    "npc_key":      "qwen_nonlead",      # short name used in file names and conversation labels
    "npc_label":    "Qwen3.8 27B, non-lead secret cells",
    "npc_model":    "qwen/qwen3.8-27b",
    "npc_backend":  "openai",        # OpenRouter
    "npc_provider": "wafer",         # OpenRouter host pin, no fallback (as in the full run)
    "model_index":  2,               # required by full_core.py; the ids of this run start with 7 (see below)
    "seed":         2026122407,      # fixes the mixed order of the 300 conversations
}

if __name__ == "__main__":
    nonlead_common.launch(SETTINGS, id_digit=7)
