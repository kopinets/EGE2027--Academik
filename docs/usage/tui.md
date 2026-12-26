# TUI Editor

## Task №1 — Graph Roads
Interactive terminal editor for graph matrix input.

### Launch

Команда: python EGE2027.py tui --task 1 --size 7

### Controls

| Key | Action |
|-----|--------|
| Arrows | Move cursor |
| Ctrl+T | Switch focus (matrix -> degrees -> question) |
| Enter | Edit cell |
| F9 / Ctrl+R | Solve |
| Ctrl+S | Save to ODS |
| Q | Quit |

### Features
- Auto-symmetry: entering П1-П2=13 auto-fills П2-П1=13.
- Diagonal lock: diagonal cells always '-'.
- Validation: degree sum parity, letter count = point count.
- Statuses: SOLVED / AMBIGUOUS / CONTRADICTION.
