# ARCHITECTURE.md: Agent Trajectory Telemetry Proxy (ATTP)

## 1. High-Level System Topology

The ATTP acts as a transparent middleware layer between the Agent Runtime and the Environment. It operates as a non-blocking observer that serializes state transitions into a local ledger, enabling deterministic replay and intervention.

```mermaid
graph LR
    subgraph "Agent Runtime"
        A[Agent Logic]
    end

    subgraph "ATTP Proxy Layer"
        P[FastAPI Interceptor] --> S[State Delta Engine]
        S --> L[(SQLite Ledger)]
        S --> H[Async Webhook/WS Hook]
    end

    subgraph "Environment"
        E[Target System]
    end

    A <--> P
    P <--> E
    H --> UI[Tailwind Dashboard]
```

## 2. Tech Stack Rationale

*   **Python 3.11+ (Core):** Utilizes `TaskGroup` and `asyncio` structured concurrency for high-throughput telemetry ingestion without blocking agent execution.
*   **Pydantic v2 (Validation):** Leverages Rust-based core for high-performance schema enforcement of complex agent state objects.
*   **FastAPI (Interface):** Chosen for native `async` support and automatic OpenAPI schema generation for external intervention hooks.
*   **SQLite (Persistence):** Using `aiosqlite` with Write-Ahead Logging (WAL) mode. Provides ACID compliance for state snapshots with minimal overhead.
*   **Tailwind CSS (Dashboard):** Utility-first styling for rapid iteration of telemetry visualization without heavy frontend build pipelines.
*   **Bleeding Edge:** Integration of `msgspec` for high-speed binary serialization of state deltas, outperforming standard JSON for large trajectory buffers.

## 3. Module & Directory Layout

```text
attp/
├── core/
│   ├── interceptor.py    # Middleware logic for request/response capture
│   ├── delta.py          # Diffing engine (state snapshot calculation)
│   └── schema.py         # Pydantic models for Trajectory/State
├── db/
│   ├── connection.py     # WAL-mode SQLite pool management
│   └── repository.py     # CRUD operations for ledger
├── api/
│   ├── routes.py         # Intervention hooks and telemetry endpoints
│   └── dashboard.py      # SSR/Tailwind template rendering
├── utils/
│   └── serialization.py  # msgspec integration
├── main.py               # Application entry point
└── pyproject.toml        # Dependency management
```

## 4. Data Flow & Component Interaction Pipeline

1.  **Ingestion:** The `Interceptor` captures the raw request/response pair between Agent and Environment.
2.  **Diffing:** The `DeltaEngine` performs a deep-object comparison against the previous state stored in the `Ledger`.
3.  **Persistence:** The `Repository` commits the delta to SQLite. If the delta exceeds a defined threshold, a full snapshot is triggered.
4.  **Intervention Hook:**
    *   The `AsyncHook` broadcasts the event to the `Dashboard` via WebSockets.
    *   If a "Rollback" signal is received, the `Interceptor` halts the current execution flow, triggers a state-revert command to the Environment, and updates the Ledger status to `INTERVENED`.
5.  **Replay:** The `Ledger` supports time-travel debugging by re-applying sequential deltas to a base state.

## 5. Security & Boundary Isolation

*   **Request Signing:** All intervention hooks require HMAC-SHA256 signatures to prevent unauthorized state manipulation.
*   **Memory Isolation:** The `DeltaEngine` operates in a restricted scope; it has read-only access to the Agent's internal memory space, preventing side-channel leaks.
*   **Rate Limiting:** Middleware implements token-bucket rate limiting on the intervention API to prevent DoS attacks on the Agent's decision-making loop.
*   **Data Sanitization:** All incoming telemetry is passed through Pydantic validators before hitting the SQLite layer to prevent SQL injection and schema poisoning.
*   **Environment Decoupling:** The proxy interacts with the environment via an abstract `BaseEnvironment` interface, ensuring the proxy remains agnostic to the specific target system (e.g., LLM API, Web Browser, or CLI).