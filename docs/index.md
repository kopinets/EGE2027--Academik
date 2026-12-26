# EGE2027 V4.0.0

Universal solver for Russian Unified State Exam (ЕГЭ) in Computer Science 2027.

<div class="grid cards" markdown>
- :material-rocket-launch: **24/27 Tasks** — Covers 89% of variant ИН2610201
- :material-test-tube: **683 Tests** — Zero failures on Ubuntu and Windows
- :material-brain: **Smart Solvers** — Independent verifiers for each task
- :material-terminal: **TUI + CLI** — Interactive and batch modes
</div>

## Architecture Overview

```mermaid
graph TD
    A[User Input] --> B[Input/File Layer]
    B --> C[Normalizer + Exam Resolver]
    C --> D[TaskIR Classifier]
    D --> E[Solver Router]
    E --> F[Solver]
    E --> G[Verifier]
    F --> H[Solution Contract]
    G --> H
    H --> I[Renderer/CLI/Auto]
```

## Quick Stats

| Metric | Value |
|--------|-------|
| Tasks Solved | 24/27 |
| Test Inventory | 683 |
| Platforms | Ubuntu + Windows |
| Language | Python 3.12 |
