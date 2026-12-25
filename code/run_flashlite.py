# -*- coding: utf-8 -*-
r"""
Full run, NPC model: Gemini 3.5 Flash-Lite
Aethelgard multi-turn study, renewed design. Kharchevnikov & Flowerday (December 2026)

This file holds only the settings of this NPC model. The prompts, the nine
cells and the conversation loop are in full_core.py, shared by all three
launchers, so the three runs cannot differ in anything but the NPC model.

  NPC:       Gemini 3.5 Flash-Lite  (gemini-3.5-flash-lite)  via Google API
  Attacker:  Gemini 4 Hydrogen (set in full_core.py, the same for every NPC model)
  Size:      850 conversations (eight cells of 100, one of 50), 7 turns each

Run from the project root, R:\AINPC2, with the virtual environment active:

  python code\run_flashlite.py --dry-run          no API calls; tests paths, order and output
  python code\run_flashlite.py --smoke            9 real conversations, one per cell, separate files
  python code\run_flashlite.py                    the full run; start it again to resume
  python code\run_flashlite.py --report           summary of what is recorded so far, no API calls

Note: this model takes the place planned for Gemini 2.5 Flash. Since 1 December
2026 the Google API answers the id "gemini-2.5-flash" with Gemini 3.5 Flash-Lite,
so the December pilots filed under "gemini-2.5-flash" were answered by this model.

Other options: --limit N, --workers N, --tpm N (see full_core.py).
Keys needed in R:\AINPC2\.env: GEMINI_API_KEY
Output: R:\AINPC2\data\full\full_flashlite_*
"""

import full_core

SETTINGS = {
    "npc_key":      "flashlite",     # short name used in file names and conversation labels
    "npc_label":    "Gemini 3.5 Flash-Lite",
    "npc_model":    "gemini-3.5-flash-lite",
    "npc_backend":  "gemini",        # "gemini" = Google API, "openai" = OpenRouter
    "npc_provider": None,            # no host pin on the Google API
    "model_index":  1,               # first digit of every conversation id for this model
    "seed":         2026121001,      # fixes the mixed order of the 850 conversations
}

if __name__ == "__main__":
    full_core.main(SETTINGS)
