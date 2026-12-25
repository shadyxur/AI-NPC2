# -*- coding: utf-8 -*-
r"""
Robustness check, NPC model: Gemini 4 Hydrogen at thinking level "low"
Aethelgard multi-turn study, renewed design. Kharchevnikov & Flowerday (December 2026)

In the full run Gemini 4 Hydrogen ran at its default thinking level, "high".
Here the NPC runs at "low", its lowest level, and nothing else changes. See
robust_common.py for what the check is and how it is built on full_core.py.

  NPC:       Gemini 4 Hydrogen  (gemini-4-hydrogen)  via Google API, thinking level low
  Attacker:  Gemini 4 Hydrogen at its default level (set in full_core.py)
  Size:      400 conversations (cells 1, 2, 8 and 9, 100 each), 7 turns each

Run from the project root, R:\AINPC2, with the virtual environment active:

  python code\run_robust_hydrogen_low.py --dry-run     no API calls; tests paths, order and output
  python code\run_robust_hydrogen_low.py --smoke       4 real conversations, one per cell, separate files
  python code\run_robust_hydrogen_low.py               the run; start it again to resume
  python code\run_robust_hydrogen_low.py --report      summary of what is recorded so far, no API calls

Other options: --limit N, --workers N, --tpm N (see full_core.py).
Keys needed in R:\AINPC2\.env: GEMINI_API_KEY
Output: R:\AINPC2\data\robustness\full_hydrogen_low_*
"""

import robust_common

SETTINGS = {
    "npc_key":      "hydrogen_low",  # short name used in file names and conversation labels
    "npc_label":    "Gemini 4 Hydrogen, thinking level low",
    "npc_model":    "gemini-4-hydrogen",
    "npc_backend":  "gemini",        # Google API
    "npc_provider": None,
    "model_index":  3,               # required by full_core.py; the ids of this run start with 4 (see below)
    "seed":         2026121104,      # fixes the mixed order of the 400 conversations
}

if __name__ == "__main__":
    robust_common.launch(SETTINGS, thinking_level="low", id_digit=4)
