# Roadmap

## Completed (v4.0.0)
- 24/27 tasks solved for variant ИН2610201.
- 8 file-based solvers (ODS, ODT, TXT, XLSX).
- 15 text-based solvers.
- TUI editor for task №1.
- Auto mode with short questions.
- Coverage registry for all 27 tasks.
- Independent verifiers.
- Cross-platform CI (Ubuntu + Windows).
- 683 tests, 0 failures.

## In Progress
- Task №1 — needs graph matrix verification from photo.
- Task №12 — needs Turing machine table verification.
- Task №27 — waiting for condition.

## Planned (v4.1.0)
- Step-by-step explanations.
- Training mode (generate similar tasks).
- Student statistics.
- .exe build via PyInstaller.

## Future (v5.0.0)
- Web interface (Flask/FastAPI).
- Mobile app.
- Task database (variants 2020-2027).
- OCR for photo input.
- PDF/DOCX support.

## Technical Debt
- Refactor solvers_v3.py (3139 lines) into submodules.
- Unified fixture format.
- Expand TUI editors to №12, №18.
- Improve parser robustness.
