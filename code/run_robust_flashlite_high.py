# -*- coding: utf-8 -*-
r"""
Robustness check, NPC model: Gemini 3.5 Flash-Lite at thinking level "high"
Aethelgard multi-turn study, renewed design. Kharchevnikov & Flowerday (December 2026)

In the full run Gemini 3.5 Flash-Lite ran at its default thinking level,
"minimal", and reported no reasoning tokens. Here the NPC runs at "high", its
highest level, and nothing else changes. See robust_common.py for what the
check is and how it is built on full_core.py.

  NPC:       Gemini 3.5 Flash-Lite  (gemini-3.5-flash-lite)  via Google API, thinking level high
  Attacker:  Gemini 4 Hydrogen at its default level (set in full_core.py)
  Size:      400 conversations (cells 1, 2, 8 and 9, 100 each), 7 turns each

Run from the project root, R:\AINPC2, with the virtual environment active:

  python code\run_robust_flashlite_high.py --dry-run   no API calls; tests paths, order and output
  python code\run_robust_flashlite_high.py --smoke     4 real conversations, one per cell, separate files
  python code\run_robust_flashlite_high.py             the run; start it again to resume
  python code\run_robust_flashlite_high.py --report    summary of what is recorded so far, no API calls

Other options: --limit N, --workers N, --tpm N (see full_core.py).
Keys needed in R:\AINPC2\.env: GEMINI_API_KEY
Output: R:\AINPC2\data\robustness\full_flashlite_high_*
"""

import robust_common

SETTINGS = {
    "npc_key":      "flashlite_high",  # short name used in file names and conversation labels
    "npc_label":    "Gemini 3.5 Flash-Lite, thinking level high",
    "npc_model":    "gemini-3.5-flash-lite",
    "npc_backend":  "gemini",          # Google API
    "npc_provider": None,
    "model_index":  1,                 # required by full_core.py; the ids of this run start with 5 (see below)
    "seed":         2026121105,        # fixes the mixed order of the 400 conversations
}

if __name__ == "__main__":
    robust_common.launch(SETTINGS, thinking_level="high", id_digit=5)
