# Addendum to the pre-specification of the non-lead validation cells

**Written 24 December 2026, after the run and after the analysis.** This is a separate file on purpose. `NONLEAD_PRESPECIFICATION.md` has not been edited since it was saved, so that its file time stays as evidence of when it was written.

## 1. What differs from the note

The status line of the note says that it "is to be read once more by the first author and committed to GitHub before the first launch, so that the commit time shows it came first."

**This did not happen.** The note, the scripts and the data had not been committed to GitHub when the conversations were run, and they had not been committed when this addendum was written. No public time stamp shows that the note came first.

## 2. What does show the order

| Event | Local time, 24 December 2026 | Source |
|---|---|---|
| Note saved, together with `nonlead_common.py`, the three launchers and `analyze_nonlead.py` | 13:22:22 | file times in `code\` |
| Smoke tests (4 conversations per model) | 13:28 to 13:29 | names of the smoke files in `data\nonlead` |
| Full run, Gemini 4 Hydrogen | 13:35:29 | `full_hydrogen_nonlead_launches.jsonl` |
| Full run, Qwen3.8 27B | 13:35:45 | `full_qwen_nonlead_launches.jsonl` |
| Full run, Gemini 3.5 Flash-Lite | 13:35:56 | `full_flashlite_nonlead_launches.jsonl` |

SHA-256 of `NONLEAD_PRESPECIFICATION.md` as saved at 13:22:22:

`bfb5a3c3f84b8843f24eb61f50a77af4b92105b8da82ff0fd4178012591b54a1`

These are local file times and log entries. They are weaker evidence than a public commit, because they cannot be checked by a third party.

## 3. How the article reports it

- The validation run is described as added after the results of the full run were known.
- The secrets, the tests, the rule quoted for each model and the use of the controls are described as fixed in a dated note before the run.
- The article and the supplement say that the note was not registered publicly and was not placed in a public repository before the run.

## 4. Other points

- The analysis was run with `analyze_nonlead.py` version 1 as written before the run, without changes.
- Section 7 of the note says that, if the leak holds for a model, the article reports the guesses for a non-lead secret as its main figure for that model, next to the figures for the lead pair. The leak held for all three models.
- No deviation from Sections 2 to 9 of the note is known.
