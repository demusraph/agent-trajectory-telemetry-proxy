# AGENTS.md: Agent Trajectory Telemetry Proxy (ATTP)

## 1. Project Overview & Core Mission
The **Agent Trajectory Telemetry Proxy (ATTP)** is a high-throughput, asynchronous middleware designed to intercept, normalize, and route telemetry data from autonomous AI agents to observability backends (OpenTelemetry/Jaeger). 

**Mission:** Provide zero-latency, non-blocking telemetry ingestion for distributed agentic workflows. The system must maintain strict schema adherence (JSON-Schema/Pydantic) and ensure that proxy overhead remains < 2ms per payload.

## 2. Local PowerShell Commands
All operations must be executed from the project root.

*   **Setup:** `python -m venv .venv && .\.venv\Scripts\Activate.ps1 && pip install -r requirements.txt && pip install -e .`
*   **Test:** `pytest tests/ --cov=attp --cov-report=term-missing --durations=10`
*   **Run:** `python -m attp.server --config ./config/prod.yaml --port 8080`
*   **Lint:** `mypy attp/ && flake8 attp/ && black --check attp/`
*   **Clean:** `Get-ChildItem -Path . -Filter "__pycache__" -Recurse | Remove-Item -Recurse -Force`

## 3. Engineering Invariants
*   **Zero-Placeholder Mandate:** No `TODO`, `FIXME`, or `// Placeholder` comments allowed in production code. If a feature is incomplete, the code path must raise `NotImplementedError` with a tracking issue reference.
*   **Typing Strictness:** Every function, method, and class attribute must be annotated. Use `from __future__ import annotations`. Disallow `Any` unless explicitly justified in a comment block.
*   **Line Endings:** Repository enforces `LF` (Line Feed). Agents must configure their environment to prevent `CRLF` injection.
*   **Decoupling:** Business logic must be independent of the transport layer (HTTP/gRPC). Use dependency injection for all external service clients.
*   **Immutability:** Prefer `pydantic.BaseModel` with `frozen=True` for all data transfer objects (DTOs).

## 4. Self-Healing & Error Recovery Protocol
When a test fails or a runtime exception occurs, the agent must follow this recursive loop:

1.  **Traceback Analysis:** Extract the stack trace. Identify if the failure is a `ValidationError` (schema mismatch) or `ConnectionError` (infrastructure).
2.  **Telemetry Inspection:** Query the local `logs/debug.log` to identify the state of the `TelemetryBuffer` at the time of failure.
3.  **Isolation:** Create a minimal reproduction script in `tests/repro_issue_X.py`.
4.  **Correction:** 
    *   If `ValidationError`: Update the Pydantic model in `attp/schemas/`.
    *   If `LogicError`: Apply a fix, add a regression test, and verify with `pytest`.
5.  **Verification:** Run `mypy` and `pytest` sequentially. If `mypy` fails, the fix is rejected.

## 5. Definition of Done (DoD) Quality Gate
A task is considered "Done" only when the following criteria are met:

1.  **Type Safety:** `mypy --strict` returns 0 errors.
2.  **Coverage:** Unit test coverage is ≥ 95% for the modified module.
3.  **Performance:** Benchmark tests confirm the proxy overhead remains within the 2ms threshold under a load of 1000 req/s.
4.  **Documentation:** `ARCHITECTURE.md` is updated to reflect any changes in data flow or component interaction.
5.  **Cleanliness:** No `print()` statements remain in the codebase; all output must use the `logging` module with appropriate log levels (`DEBUG`, `INFO`, `ERROR`).
6.  **Peer Review:** The code must be formatted via `black` and pass all CI pipeline stages.