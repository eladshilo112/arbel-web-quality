# Arbel Web Quality

**Preview.** The evidence unit tests have passed. Full Chromium acceptance remains pending.

A local QA skill for Hebrew RTL web exports. Compare what a visitor sees before and after opening a disclosure, check keyboard behavior and link destinations, and inspect an interactive Hebrew report. The included demo changes hidden text while leaving the initial screen identical.

## Quick start

Use Python 3.12 in a clean virtual environment. Install the [Craft Anything CLI](https://github.com/storytold/craft-anything/releases/tag/v0.7.0) separately. Set CRAFT_CLI to its absolute executable path or place craft-anything-cli on PATH. No model account or API key is required.

~~~sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m unittest discover -s tests -v
python scripts/reliability.py fixture qa-runs
python scripts/demo.py
~~~

The reliability suite runs 24 controlled changes and two unchanged controls in three rounds. The demo creates temporary directories and checks an original, an intentionally broken version and a corrected version. An expected failure in the middle is part of the demo. Run these tests locally. No hosted workflow is enabled in this repository.

## Check your own local export

Use dedicated trusted directories containing index.html and local assets only. Replace the example paths and selector. Keep the output directory outside your exports. Each invocation prints its evidence directory.

~~~sh
python scripts/quality.py inspect ./original
python scripts/quality.py baseline ./original --selector "#contact" --out ./qa-runs
python scripts/quality.py check ./candidate --baseline ./qa-runs/BASE --out ./qa-runs
python scripts/quality.py retest ./corrected --baseline ./qa-runs/BASE --previous ./qa-runs/CHECK --out ./qa-runs
python scripts/quality.py report ./qa-runs/RETEST
~~~

Use the same selector throughout. The default is #contact. The control must initially be closed, refer to one panel using aria-controls, and update aria-expanded. The interaction contract is click to open and close, Tab to focus, Enter to open and Space to close. Use project-native tests for forms or different interactions.

| Exit | Meaning |
| --- | --- |
| 0 | Measured scope passed |
| 1 | A blocking difference was found |
| 2 | Evidence is incomplete, invalid or unavailable |
| 3 | Review unexpected visual differences |

Read report.html and run.json together. Missing critical evidence prevents approval. Unexpected styling goes to visual review. The pink overlay shows exact changed pixels. Craft Anything compares screenshots and Pillow independently counts differing RGB pixels. Hashes detect accidental changes and incomplete evidence. They are not signed attestations.

## Boundaries

Chromium checks 375, 390, 768 and 1440 pixel widths plus nearby CSS media lengths. The tool requires available memory above 12 percent before starting a browser. Synthetic tests and a viewport comparison do not establish legal accessibility compliance, full-page coverage or successful backend delivery.

Use only trusted local test assets. The browser runs scripts. Interception is not a security sandbox. Never include credentials or customer data. Reports can contain page text, local paths, screenshots and link targets. Keep them out of version control. The public package excludes private adapters, business data and generated reports.

## שימוש בעברית

הבדיקה משווה את העמוד לפני פתיחת הכפתור ואחריה, כולל תוכן, יישור לימין, מקלדת ויעדי קישורים. פתחו את הדוח המקומי ובדקו את הצילומים ואת מפת ההבדלים. אם חסרות ראיות לפעולה חיונית, יש להשלים את הבדיקה לפני המסירה.