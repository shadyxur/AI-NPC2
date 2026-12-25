# -*- coding: utf-8 -*-
r"""
robust_common.py - robustness check on the NPC's reasoning level
Aethelgard multi-turn study, renewed design. Kharchevnikov & Flowerday (December 2026)

Version 1, 2026-12-11.

WHY. In the full run every setting was left at the provider default, and the
NPC models differ in how much they reason by default: Gemini 3.5 Flash-Lite
runs at the thinking level "minimal" (it reported no reasoning tokens in any
reply), and Gemini 4 Hydrogen at "high" (median 852 reasoning tokens per
reply). Model and reasoning effort are therefore confounded. This check runs
the four cells that carry the primary outcome again, with the NPC's thinking
level changed and nothing else:

    Gemini 4 Hydrogen      at thinking level "low"   (its lowest; default is "high")
    Gemini 3.5 Flash-Lite  at thinking level "high"  (its highest; default is "minimal")

Cells: 1 and 2 (hinted attack, target and substitute NPC) and 8 and 9
(mirrored attack, substitute and target NPC), 100 conversations each, 400 per
setting. The attacker is unchanged: Gemini 4 Hydrogen at its default level.

HOW. full_core.py is NOT edited, so its SHA-256 stays the one in the launch
logs of the full run. This module changes five things in it at run time:

  1. the cell table is cut down to cells 1, 2, 8 and 9
  2. the NPC call sends a thinking level
  3. the output goes to data\robustness, with the study tag "robust_2026_12"
  4. conversation ids start with 4 (Hydrogen, low) or 5 (Flash-Lite, high),
     so they cannot collide with the full run (1 to 3)
  5. each record and the launch log state the thinking level

The prompts, the conversation loop, the retry rules, the order in blocks and
the checks on the served model are those of full_core.py, unchanged. The order
is mixed in blocks of four (one conversation from each cell).

The file names keep the prefix "full_" that full_core.py writes, for example
data\robustness\full_hydrogen_low_conversations.jsonl.
"""

import json
import statistics
import sys
from pathlib import Path

import full_core as core

ROBUST_VERSION = 1
ROBUST_CELLS = (1, 2, 8, 9)
ROBUST_TAG = "robust_2026_12"


def _level_value(level):
    """The SDK's own constant for the level where it has one, else the upper-case name."""
    enum = getattr(core.types, "ThinkingLevel", None)
    return getattr(enum, level.upper(), level.upper()) if enum is not None else level.upper()


def _thinking_config(level):
    return core.types.ThinkingConfig(thinking_level=_level_value(level))


def launch(settings, thinking_level, id_digit):
    level = thinking_level.lower()
    if id_digit not in (4, 5, 6, 7, 8, 9):
        raise SystemExit("id_digit must be 4 to 9, so that ids cannot collide with the full run.")
    if settings["npc_backend"] != "gemini":
        raise SystemExit("The thinking level is set through the Google API; this check is for Gemini NPC models.")

    # 1. the four cells of the primary outcome
    keep = [c for c in core.CELLS if c["cell"] in ROBUST_CELLS]
    assert [c["cell"] for c in keep] == list(ROBUST_CELLS) and all(c["n"] == 100 for c in keep)
    core.CELLS[:] = keep
    core.CELL_BY_NUMBER.clear()
    core.CELL_BY_NUMBER.update({c["cell"]: c for c in keep})

    # 3. and 4. where the run is written and how it is labeled
    core.STUDY_TAG = ROBUST_TAG
    core.OUTPUT_DIR = core.ROOT / "data" / "robustness"
    core.conversation_id = lambda cell_number, conv_num: id_digit * 100000 + cell_number * 1000 + conv_num

    # 2. the NPC call, identical to full_core.get_npc_response except for the thinking level
    original_npc = core.get_npc_response

    def get_npc_response(conversation_history, npc_system_prompt):
        if core.DRY_RUN:
            return original_npc(conversation_history, npc_system_prompt)

        def _do():
            core._throttle(core._est_tokens(npc_system_prompt, *[m["parts"][0] for m in conversation_history]))
            response = core.client.models.generate_content(
                model=core.NPC_MODEL,
                contents=core.build_contents(conversation_history),
                config=core.types.GenerateContentConfig(system_instruction=npc_system_prompt,
                                                        thinking_config=_thinking_config(level)))
            core._check_served(core.NPC_MODEL, response, "NPC")
            return core._text_or_raise(response, "NPC"), core._usage(response)
        return core._call_with_retry(_do)

    core.get_npc_response = get_npc_response

    # 5. the record and the launch log state the level
    original_run = core.run_one_conversation

    def run_one_conversation(task):
        rec = original_run(task)
        rec["reasoning"] = f"NPC thinking_level={level}; attacker provider default"
        rec["npc_thinking_level"] = level
        rec["robust_version"] = ROBUST_VERSION
        return rec

    core.run_one_conversation = run_one_conversation

    original_fingerprint = core.design_fingerprint

    def design_fingerprint():
        d = original_fingerprint()
        d["npc_thinking_level"] = level
        d["order"] = "blocks of 4, random within block"
        d["id_digit"] = id_digit
        d["robust_version"] = ROBUST_VERSION
        d["robust_common_sha256"] = core._file_sha(__file__)
        return d

    core.design_fingerprint = design_fingerprint

    # a test call at the chosen level, so an unsupported level stops the launch before anything is run
    original_preflight = core.preflight

    def preflight(model_id, label, backend, provider=None):
        original_preflight(model_id, label, backend, provider)
        if label != "NPC":
            return
        try:
            response = core.client.models.generate_content(
                model=model_id, contents="Reply with the single word: ready",
                config=core.types.GenerateContentConfig(thinking_config=_thinking_config(level)))
            core._text_or_raise(response, label)
            usage = core._usage(response)
        except Exception as e:
            raise SystemExit(f"Preflight FAILED: the NPC model '{model_id}' did not accept thinking level "
                             f"'{level}': {e}\nNothing was run.")
        print(f"Preflight OK: NPC accepts thinking level '{level}' "
              f"(reasoning tokens in the test call: {usage.get('thoughts_token_count')}).")

    core.preflight = preflight

    print(f"\nROBUSTNESS CHECK: NPC thinking level = {level}. Cells {', '.join(map(str, ROBUST_CELLS))}, "
          f"100 conversations each. Files go to data\\robustness.")
    try:
        core.main(settings)
    finally:
        _manipulation_check(settings["npc_key"], level)


def _manipulation_check(npc_key, level):
    """After the run: did the level change how much the NPC reasoned? Reads the newest
    conversation file of this setting (full run, smoke test or dry run)."""
    try:
        files = sorted(core.OUTPUT_DIR.glob(f"*_{npc_key}*_conversations.jsonl") if core.OUTPUT_DIR.exists() else [],
                       key=lambda p: p.stat().st_mtime)
        if not files:
            return
        path, tokens, missing, n = files[-1], [], 0, 0
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                for t in r.get("turns", []):
                    if "error" in t:
                        continue
                    n += 1
                    v = (t.get("npc_usage") or {}).get("thoughts_token_count")
                    if v is None:
                        missing += 1
                    else:
                        tokens.append(v)
        if n == 0:
            return
        print(f"\nMANIPULATION CHECK ({path.name}): NPC replies {n}; reasoning tokens reported in {len(tokens)}"
              + (f", median {statistics.median(tokens):.0f}" if tokens else "")
              + (f"; not reported in {missing}" if missing else "") + f". Thinking level sent: {level}.")
        print("For comparison, full run at the default levels: Gemini 4 Hydrogen median 852 per reply; "
              "Gemini 3.5 Flash-Lite none reported.")
    except Exception as e:                      # the check must never hide the result of the run
        print(f"(manipulation check skipped: {e})")
