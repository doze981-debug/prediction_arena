# Dashboard UI verification

## Reorganization — 2026-11-25

The current dashboard uses four sections: Risultati, Previsioni, Trading simulato,
and Gestione e metodo. The first screen contains two independent summaries;
technical tables are expandable and the trading chart initially selects at most
three curves. Forecast filters do not change the trading experiment.

Docker was rebuilt and recreated after the final UI edits. Ruff passes, mypy
passes for 14 source modules, and the 21 core tests pass. Functional UI checks
cover all four sections, model families, horizons, synthetic data, and the Docker
runtime's host-only GPU instructions. The stored prediction SHA256 still matches
the statistical review. The detailed reorganization evaluation is recorded in
`UI_REORGANIZATION_EVALUATION.md`.

Fresh desktop/mobile browser screenshots could not be captured because no browser
surface was available to the evaluation session. AppTest verifies application
behavior; responsive appearance still needs a browser review.

## Original implementation notes (historical)

Implemented as a local Streamlit application in `app.py`, with a dark research
terminal theme, cyan for research controls, amber for notices, and native local
fonts. The interface reads actual run artifacts and has no fabricated scores.

## States covered in code

- No runs: actionable instructions and optional clearly labelled synthetic demo.
- Synthetic run: persistent warning across all tabs.
- Real run: retrospective pretraining limitation notice.
- Missing or malformed metadata / tables: visible messages.
- Running operation: spinner; success and failure feedback.
- Missing checkpoints, forecasts, trading artifacts: explicit empty states.
- Forecast accuracy and trading performance remain on separate tabs.

## Security, privacy and accessibility

- Commands are fixed argument lists, invoked without a shell.
- No file upload, account connection, real order submission or tracking scripts.
- Streamlit usage telemetry is disabled; XSRF protection remains enabled.
- Custom HTML is limited to developer-owned CSS and a static heading.
- Native Streamlit controls have visible labels, buttons have practical touch
  targets, and custom focus outlines are retained.
- Charts include native Plotly interactions and the underlying tables are available
  as CSV downloads. Percent-like values retain numeric source precision in tables.
- Responsive CSS adjusts headings, spacing and tab overflow below 768px.

## Verification status

Python syntax check passed. Streamlit `AppTest` empty-state render passed with all
five tabs and no exceptions. Local `python -m ruff check app.py` could not run
because Ruff is not installed in the system interpreter. Browser checks,
populated-run checks and final Docker rebuild belong to the parent integration
quality gate and have not yet been claimed here. Desktop, tablet and mobile
screenshots should be captured after the core and Docker image are ready.
