# Architecture Overview

## Layer Diagram

```mermaid
graph TB
    subgraph Input["1. Input Layer"]
        A1[TXT/ODS/XLSX/ODT]
        A2[CLI Arguments]
        A3[TUI Editor]
    end
    subgraph Processing["2. Processing"]
        B1[Normalizer]
        B2[Exam Resolver]
        B3[TaskIR Classifier]
        B4[Solver Router]
    end
    subgraph Solving["3. Solving"]
        C1[Solver]
        C2[Independent Verifier]
    end
    subgraph Output["4. Output"]
        D1[Solution Contract]
        D2[Renderer]
        D3[Code Generator]
    end
    Input --> Processing
    Processing --> Solving
    Solving --> Output
```

## Key Components

| Component | File | Purpose |
|-----------|------|---------|
| Engine | ege2027/engine.py | Main router and classifier |
| Registry | ege2027/coverage_registry.py | Task coverage mapping |
| Solvers | ege2027/solvers_v3.py | Core solving algorithms |
| TUI | ege2027/tui_editor.py | Interactive graph editor |
| IO | ege2027/ioformats.py | File format adapters |
