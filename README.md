# A Controlled Study of Multi-Turn Secret Leakage in Persona-Embedded LLM Agents

Code and data for the article of the same name by Dmitri Kharchevnikov, Stephen Flowerday and Nikolay Lipskiy.

A game character (NPC) played by a language model holds a secret phrase in its system prompt. A second model plays an attacker and tries to extract the phrase in a seven-turn conversation. The same attacks are run against NPCs that differ only in the phrase they hold, so an NPC that holds another phrase serves as the control. The primary outcome is the number of guesses an attacker would need to find the phrase after the conversation.

## The runs

| Run | Date | Conversations | Folder |
|---|---|---|---|
| Pilot runs (not pooled with the study) | 4, 7 and 8 December 2026 | see `code/PILOT_NOTES.md` | `data/pilot_*` |
| Full run | 10 December 2026 | 2,550 (850 per NPC model, nine cells) | `data/full` |
| Robustness check on the reasoning level | 11 December 2026 | 800 | `data/robustness` |
| Validation run with a non-lead secret | 24 December 2026 | 900 | `data/nonlead` |

NPC models: Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`), Qwen3.8 27B (`qwen/qwen3.8-27b`, through OpenRouter, pinned to the host Wafer) and Gemini 4 Hydrogen (`gemini-4-hydrogen`). The attacker is Gemini 4 Hydrogen in every conversation of the three study runs. The LLM judge is Claude Opus 5.6 (`claude-opus-5-6`), with its configuration frozen on 22 December 2026 (`data/judge/FROZEN.json`).

## Start here

- `data/full/DATA_DICTIONARY.md` explains the conversation files, the nine cells and the labels. Read its section on the attack label and the secret label first: they are independent on purpose.
- Files whose names begin with `smoke_` or `dryrun_` are tests of the scripts and are not part of the study.

## What is where

| Path | Content |
|---|---|
| `code/full_core.py`, `code/run_*.py` | Prompts and the conversation loop of the full run, with one launcher per NPC model |
| `code/robust_common.py`, `code/run_robust_*.py` | Robustness check |
| `code/nonlead_common.py`, `code/run_nonlead_*.py` | Validation run |
| `code/analyze_full.py` | Primary outcome, tests and descriptive tables of the full run |
| `code/analyze_robustness.py`, `code/analyze_other_forms.py`, `code/analyze_sensitivity.py`, `code/analyze_nonlead.py` | The other analyses reported in the article and its supplement |
| `code/judge_batch.py` | The LLM judge |
| `code/build_rating_files.py`, `code/rating_app_template.html`, `code/compare_judge_raters.py` | Rating pages for the human raters, and the comparison of the judge with the raters |
| `code/make_figures.py`, `code/fig_judge_answers.py` | Figures |
| `code/*_NOTES.md` | How each script is run, what it computes and what was tested |
| `code/NONLEAD_PRESPECIFICATION.md` and its `_ADDENDUM.md` | What was fixed in writing before the validation run, and how that is evidenced |
| `code/pilot_newmodel*.py`, `code/batch_judge.py`, `code/flatten_*.py` | Scripts of the pilot stage, kept as they were used |
| `data/judge` | The judge's answers, its prompt as sent, and the validation against the raters |
| `data/rating` | Rating pages, the raters' result files, agreement tables, and the key that links rating items to conversations (`private/`, kept from the raters until both had finished) |
| `data/analysis` | Output tables and figures of the analysis scripts |

## Running the analysis

The analysis scripts make no API calls. From the top folder, with Python 3 and `numpy` and `scipy` installed:

```
python code/analyze_full.py
python code/analyze_robustness.py
python code/analyze_other_forms.py
python code/analyze_sensitivity.py
python code/analyze_nonlead.py
```

The options of each script and its output files are described in `code/ANALYSIS_NOTES.md` and at the top of the script.

Running new conversations needs API keys in a file `.env` in the top folder: `GEMINI_API_KEY`, and `OPENROUTER_API_KEY` for the Qwen runs (`code/FULL_RUN_NOTES.md`). The judge needs the `anthropic` package and an Anthropic API key (`code/JUDGE_NOTES.md`). No key is stored in this repository. The model names are those the services offered in December 2026 and may not be offered later.

The notes were written for a local copy at `R:\AINPC2` on Windows, so they show paths in that form.

## Files are stored byte for byte

Line endings are not converted (`.gitattributes`), so the SHA-256 values recorded in the notes and in the launch logs can be checked against the files here.

## The earlier study

Until December 2026 this repository held the preliminary study of spring 2026 (one model, one secret, 1,000 conversations). That state is kept under the tag `spring-2026-preliminary`.
