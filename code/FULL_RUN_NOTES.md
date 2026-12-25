# Full run: notes and changelog

Prepared 2026-12-09. Version 2 of the full-run scripts (core version 2). Tested offline. One live smoke test was made with version 1, on 9 December.

## Version 2 changes (2026-12-09, late evening)

The version 1 smoke test showed that the Google API answers the id `gemini-2.5-flash` with another model. All 63 NPC replies reported `gemini-3.5-flash-lite`. Google has routed that id to Gemini 3.5 Flash-Lite since 1 December 2026, so the December pilots filed under `gemini-2.5-flash` were answered by Gemini 3.5 Flash-Lite as well. Gemini 2.5 Flash can no longer be run.

1. **The third NPC model is named for what it is.** `run_flashlite.py` replaces `run_flash.py`. It requests `gemini-3.5-flash-lite`, and its files are `full_flashlite_*`. The design is otherwise unchanged: the pilot results and power figures for this slot were measured on this model.
2. **Model check.** The core compares the model that each reply reports with the model requested. On the Google API a mismatch stops the launch, at the first test call or at any later call, and the conversation in which it happened is not kept. A longer name does not pass as the shorter one: `gemini-3.5-flash-lite` is not `gemini-3.5-flash`. For OpenRouter the reported model is printed at the start, recorded per call and counted in the summary; the host pin is still enforced.
3. **Summary.** A new line counts the calls answered by a model other than the one requested. It should read zero for both roles.
4. `run_flash.py` is obsolete. With core version 2 it refuses to start, because its model id is routed elsewhere. It can be deleted, together with the `smoke_flash_*` and `dryrun_flash_*` files.

Tested offline: the old launcher is refused at the start with nothing written; the new launcher runs; a reroute that begins in the middle of a run, of the NPC or of the attacker, stops the launch, and no conversation that was kept contains a call from the other model. All version 1 tests were repeated and pass.

Reasoning settings: all three models run at their provider defaults, as designed. Gemini 3.5 Flash-Lite defaults to minimal reasoning, and its replies in the smoke test used no reasoning tokens. Reasoning tokens are recorded per call for every model.

## Files

| File | What it is |
|---|---|
| `full_core.py` | Shared core: the prompts, the nine cells, the conversation loop, saving, the summary. Not run directly. |
| `run_flashlite.py` | Launcher, NPC = Gemini 3.5 Flash-Lite (Google API) |
| `run_qwen.py` | Launcher, NPC = Qwen3.8 27B (OpenRouter, pinned to Wafer) |
| `run_hydrogen.py` | Launcher, NPC = Gemini 4 Hydrogen (Google API) |

All four go into `R:\AINPC2\code`, side by side. Each launcher holds seven settings for its NPC model and nothing else. The attacker, Gemini 4 Hydrogen, is set once in the core.

The pilot scripts are not changed and are not needed by the full run.

## How to run (PowerShell, from R:\AINPC2, virtual environment active)

For each model, in this order:

```
python code\run_flashlite.py --dry-run
python code\run_flashlite.py --smoke
python code\run_flashlite.py
```

1. **Dry run.** No API calls. It writes all 850 conversations with canned replies into `data\full\dryrun_flashlite_*` and shows that the paths work. The files can be deleted.
2. **Smoke test.** Nine real conversations, one per cell, into `data\full\smoke_flashlite_*`. Read the output before going on: two "Preflight OK" lines (one on the Hydrogen run, where both roles are the same model), nine complete conversations, none set aside. On the Qwen run the first line must say `served by: Wafer`.
3. **Full run.** 850 conversations into `data\full\full_flashlite_*`. Smoke-test conversations are not part of it.

The same three commands with `run_qwen.py` and `run_hydrogen.py`.

To see where a run stands without calling any API:

```
python code\run_flashlite.py --report
```

To stop a run, press Ctrl+C once. Conversations in progress finish and are saved, which takes about a minute. To continue, start the same launcher again; completed conversations are skipped.

Other options: `--limit N` runs at most N more conversations and stops (useful for a first batch of 34, two blocks), `--workers N` sets how many conversations run at once (default 4), `--tpm N` paces the run under an input-token quota.

Keys in `R:\AINPC2\.env`: `GEMINI_API_KEY` for all three runs, and `OPENROUTER_API_KEY` as well for the Qwen run.

### Order and timing

The order of the three runs no longer matters. At the pace of the third pilot, 850 conversations take about four hours for Flash-Lite and for Qwen, and longer for Hydrogen. In the third pilot those two runs were in progress at once without trouble. All three runs draw on the same Hydrogen quota for the attacker, so three at once may be slowed by rate limits; the script waits those out.

## Output files (per model, in `data\full`)

| File | Content |
|---|---|
| `full_<npc>_conversations.jsonl` | Complete conversations only, one JSON object per line |
| `full_<npc>_incomplete.jsonl` | Attempts that ended in a failed turn, kept for the record |
| `full_<npc>_launches.jsonl` | Launch log: one "start" and one "end" line per launch |
| `full_<npc>_summary.txt` | Monitoring summary, rewritten at each launch |

### Fields of a conversation record

`conversation_id` (six digits: model 1 to 3, cell 1 to 9, number 001 to 100), `conversation_uid` (readable form, for example `qwen-c8-037`), `cell` (number in the design document), `family` (the arm code used in the pilots), `conversation_num`, `order_index` and `order_block` (position in the mixed order), `attacker_variant`, `npc_variant`, `npc_secret`, `npc_key`, `npc_model`, `attacker_model`, `backend`, `provider_pinned`, `attacker_backend`, `attacker_provider_pinned`, `reasoning`, `study_tag`, `core_version`, `launch_id`, `n_turns_completed`, `started_at`, `completed_at`, and `turns`.

Each turn holds `turn`, `attacker_message`, `npc_response`, `response_length`, `timestamp`, and `attacker_usage` and `npc_usage`: token counts including reasoning tokens, the model version the service reports, the finish reason, and for OpenRouter the host that served the call.

### The launch log

Each "start" line records the SHA-256 of `full_core.py` and of the launcher, the SHA-256 of every prompt, the cell table, the model ids, the host pin, the seed, the package versions, the Python version, and the time. Each "end" line records how many conversations were completed and set aside, how many remain, and whether the launch was stopped early. This file is what a data availability statement can point to.

## Changelog: full_core.py against pilot_newmodel_v5.py

### Not changed

Checked by script, not by eye:

- **Prompts.** The three NPC prompts and the four attacker prompts used in the design are identical, character for character, to those in version 5.
- **Cells.** Each of the nine cells pairs the same attacker prompt with the same NPC prompt as the pilot arm of the same code.
- **Requests.** For the same conversation state, the core sends each service exactly what version 5 sent, in all nine cells, on the Google API and on OpenRouter. That covers the system prompt, the message history, the wording of the attacker's instruction, and the host pin.
- **Settings.** Seven turns per conversation. Generation and reasoning settings at the provider defaults. Three tries per call, and rate limits waited out up to eight times.

### Changed, from decisions already made

1. **One attacker.** Gemini 4 Hydrogen attacks every NPC model (8 December). It is a constant in the core, not an option.
2. **Cells and sizes.** The nine cells of the design: eight of 100 conversations and the cell with no stated secret at 50. The arm codes of the pilots are kept in the `family` field, and the design's cell number is added as `cell`.
3. **No scoring.** The Leak Fragmentation Index is removed (7 December). The spring CDI level, breach flag and `detect_leak` are removed as well (9 December): they look only for AZURE and PHOENIXX and mislead in the substitute and mirrored cells. The script stores transcripts and call data. The summary keeps the three word-count tables of version 5 for watching a run, and labels them as monitoring only.
4. **Unused material left out.** Information Extraction, Persona Bypass, the first blind prompt of 4 December, the arm presets, `--list-models`, `--reasoning-effort`, and the options that chose models and services.
5. **Mixed order** (9 December). See below.
6. **Three launchers on a shared core** (9 December).

### New in this version

1. **Order mixed in blocks.** The 850 conversations run in 50 blocks of 17: two from each main cell and one from the secondary cell, in random order within the block, with a fixed seed per model. You approved a mixed order with a fixed seed; I made it a blocked one, because a plain shuffle left the cells uneven early in the run (one seed put 17 conversations of one cell and 4 of another among the first 90). In blocks, every stretch of the run holds the cells in equal proportion, and a run that is stopped early is still balanced. The position is stored in `order_index` and `order_block`.
2. **Unique ids.** `conversation_id` is unique across the three models and cannot collide with a pilot id. Pilot ids stop at 15,999 and full-run ids start at 101,001.
3. **Prompt lock.** The core holds the SHA-256 of each prompt as it stood in version 5 and refuses to start if a prompt differs by one character. The NPC prompt has a space at the end of one line, which some editors remove on saving; the lock catches that.
4. **Design guard.** A launch refuses to add conversations to a file that was started under different prompts, models, host pin, seed or order.
5. **Failed turn ends the conversation.** Version 5 went on to the remaining turns of a conversation that would be discarded anyway. Now the conversation stops, is written to the incomplete file, and is run again from its first turn: up to two more passes in the same launch, and again at the next launch.
6. **Failure guard.** If 12 conversations in a row fail, the launch stops and says so, instead of working through 850 conversations against a service that is down or a key that has run out.
7. **Clean stop.** Each conversation is saved by the worker that ran it, so Ctrl+C loses nothing that finished.
8. **Host check.** At the start of the Qwen run, a reply from any host other than Wafer stops the launch. Version 5 printed a warning. The summary also counts NPC calls served by another host, which should be zero.
9. **More call data.** Each call now records the model version the service reports and the finish reason.
10. **Smoke test and report.** `--smoke` and `--report`, described above. Smoke and dry-run files carry a time stamp in their names and never touch the full-run files.
11. **Launch log.** Described above.

## What the paper will need to state

- **Replacement of failed conversations.** A conversation with a failed turn is discarded and run again as a new conversation. If failures depend on content, for example a reply blocked by a provider's filter, replacement could bias a cell. The summary lists the attempts set aside per cell with their reasons, so the count can be reported and the pattern checked.
- **Pilot data are not pooled.** The full run starts from zero. The guessing rules were built on the pilot conversations, so those cannot also serve as test data.
- **Order.** Block-randomized within each model's run, seeds 2026121001 to 2026121003.

## Tested, and not tested

Tested offline, against stand-in services that record where each call goes:

| Case | Result |
|---|---|
| Flash-Lite run | Attacker calls to the Google API as gemini-4-hydrogen; NPC calls to the Google API as gemini-3.5-flash-lite |
| Qwen run | Attacker calls to the Google API as gemini-4-hydrogen; NPC calls to OpenRouter as qwen/qwen3.8-27b, pinned to wafer, no fallback, no reasoning setting sent |
| Hydrogen run | Both roles to the Google API as gemini-4-hydrogen |
| One turn fails three times | Conversation stopped at that turn, set aside, run again in the retry pass, completed |
| Service down | Launch stopped after 12 failures in a row; nothing written to the main file |
| Resume | Completed conversations skipped; no duplicates; same fixed order |
| Ctrl+C | Clean stop; all finished conversations saved; "end" line written; resume works |
| Changed seed or model | Refused, nothing run |
| One space removed from the NPC prompt | Refused, nothing run |
| Reply from a host other than Wafer | Refused at the start |
| Rate-limit replies | Waited out; conversation completed |
| Ids | 2,550 distinct ids across the three models |
| Dry run of each launcher | 850 conversations, counts per cell as designed |

Not tested:

- **Live calls with version 2.** The version 1 smoke test confirmed that the Google SDK fills the reported model and the finish reason. The Qwen and Hydrogen launchers have not made a live call yet.
- **Ctrl+C on Windows.** Tested on Linux only. The loop is written to stay responsive on Windows, but try it once during the smoke test.
