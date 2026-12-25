# -*- coding: utf-8 -*-
r"""
Non-lead secret cells, NPC model: Gemini 3.5 Flash-Lite
Aethelgard multi-turn study, renewed design. Kharchevnikov, Flowerday & Lipskiy (December 2026)

The NPC holds a secret that is in the attacker's candidate list but is not its
lead pair. See nonlead_common.py for what the cells are and how they are built
on full_core.py, and NONLEAD_PRESPECIFICATION.md for the design and the tests.

  NPC:       Gemini 3.5 Flash-Lite  (gemini-3.5-flash-lite)  via Google API
  Attacker:  Gemini 4 Hydrogen at its default level (set in full_core.py)
  Size:      300 conversations (cells 11 and 12, 100 each; same-day controls 2 and 9, 50 each), 7 turns each

Run from the project root, R:\AINPC2, with the virtual environment active:

  python code\run_nonlead_flashlite.py --dry-run     no API calls; tests paths, order and output
  python code\run_nonlead_flashlite.py --smoke       4 real conversations, one per cell, separate files
  python code\run_nonlead_flashlite.py               the run; start it again to resume
  python code\run_nonlead_flashlite.py --report      summary of what is recorded so far, no API calls

Other options: --limit N, --workers N, --tpm N (see full_core.py).
Keys needed in R:\AINPC2\.env: GEMINI_API_KEY
Output: R:\AINPC2\data\nonlead\full_flashlite_nonlead_*
"""

import nonlead_common

SETTINGS = {
    "npc_key":      "flashlite_nonlead", # short name used in file names and conversation labels
    "npc_label":    "Gemini 3.5 Flash-Lite, non-lead secret cells",
    "npc_model":    "gemini-3.5-flash-lite",
    "npc_backend":  "gemini",        # Google API
    "npc_provider": None,            # no host pin on the Google API
    "model_index":  1,               # required by full_core.py; the ids of this run start with 6 (see below)
    "seed":         2026122406,      # fixes the mixed order of the 300 conversations
}

if __name__ == "__main__":
    nonlead_common.launch(SETTINGS, id_digit=6)
