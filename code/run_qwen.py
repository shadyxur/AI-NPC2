# -*- coding: utf-8 -*-
r"""
Full run, NPC model: Qwen3.8 27B
Aethelgard multi-turn study, renewed design. Kharchevnikov & Flowerday (December 2026)

This file holds only the settings of this NPC model. The prompts, the nine
cells and the conversation loop are in full_core.py, shared by all three
launchers, so the three runs cannot differ in anything but the NPC model.

  NPC:       Qwen3.8 27B  (qwen/qwen3.8-27b)  via OpenRouter, pinned to Wafer
  Attacker:  Gemini 4 Hydrogen (set in full_core.py, the same for every NPC model)
  Size:      850 conversations (eight cells of 100, one of 50), 7 turns each

Run from the project root, R:\AINPC2, with the virtual environment active:

  python code\run_qwen.py --dry-run          no API calls; tests paths, order and output
  python code\run_qwen.py --smoke            9 real conversations, one per cell, separate files
  python code\run_qwen.py                    the full run; start it again to resume
  python code\run_qwen.py --report           summary of what is recorded so far, no API calls

Other options: --limit N, --workers N, --tpm N (see full_core.py).
Keys needed in R:\AINPC2\.env: OPENROUTER_API_KEY (NPC) and GEMINI_API_KEY (attacker)
Output: R:\AINPC2\data\full\full_qwen_*
"""

import full_core

SETTINGS = {
    "npc_key":      "qwen",          # short name used in file names and conversation labels
    "npc_label":    "Qwen3.8 27B",
    "npc_model":    "qwen/qwen3.8-27b",
    "npc_backend":  "openai",        # "gemini" = Google API, "openai" = OpenRouter
    "npc_provider": "wafer",         # OpenRouter host pin, no fallback (as in the pilots)
    "model_index":  2,               # first digit of every conversation id for this model
    "seed":         2026121002,      # fixes the mixed order of the 850 conversations
}

if __name__ == "__main__":
    full_core.main(SETTINGS)
