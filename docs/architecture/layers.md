# Architecture Layers

## 1. Input / File Layer
Reads and structures raw data:
- TXT: stream processing for large files (7MB+)
- ODS/XLSX: table extraction via odfpy
- ODT: document text via zipfile+XML
- CSV/TSV: delimited parsing

## 2. Normalizer + Exam Resolver
- Normalizes Russian text (encoding, spacing)
- Selects exam card: approved2027 / legacy2026 / perspective
- Task number alone is insufficient; card determines subtype

## 3. TaskIR / Subtype Classifier
Extracts: task number, subtype, parameters, required data, warnings.

## 4. Solver Router
Uses coverage_registry.py to map: exam_card + task_number + subtype -> solver + verifier.

## 5. Solver + Verifier
- Solver computes the answer with a specialized algorithm.
- Verifier independently checks it (brute force / alternative method).
- Both must agree for SOLVED.

## 6. Solution Contract
Statuses: SOLVED, NEEDS_INPUT, UNSUPPORTED, CONTRADICTION, AMBIGUOUS, ERROR.

## 7. Renderer / CLI / Auto
Formats output (answer, explanation, code), preserves plain-contract byte-for-byte.
