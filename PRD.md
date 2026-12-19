# PRD: Agent Trajectory Telemetry Proxy (ATTP)

## 1. Executive Summary & Problem-Solution Fit
The **Agent Trajectory Telemetry Proxy (ATTP)** is a high-performance middleware layer designed to sit between autonomous agent frameworks (e.g., LangGraph, CrewAI, AutoGen) and their execution environments. 

**Problem:** Current agentic systems operate as "black boxes." When an agent deviates from an optimal path, the failure is often detected only at the terminal state. Existing observability tools are primarily post-hoc logging solutions, lacking the capability for real-time state manipulation or corrective feedback loops.

**Solution:** ATTP provides a non-blocking interception layer that captures state-deltas at every decision checkpoint. By maintaining a local SQLite ledger, it enables instantaneous state-rollback and provides a WebSocket interface for human-in-the-loop (HITL) intervention, effectively turning opaque agent execution into a transparent, steerable process.

---

## 2. Target Personas & Core User Stories

*   **Persona: AI Infrastructure Engineer**
    *   *As an Infra Engineer, I want to integrate ATTP via a simple Python decorator or context manager, so that I can gain observability without refactoring the core agent logic.*
*   **Persona: Agent Developer**
    *   *As an Agent Developer, I want to define "checkpoint validation" schemas, so that the proxy automatically flags trajectories that violate business logic or safety constraints.*
*   **Persona: Human-in-the-Loop Operator**
    *   *As an Operator, I want to receive real-time WebSocket alerts when an agent enters a high-uncertainty state, so that I can inject corrective prompts or force a state-rollback before the agent completes a task.*

---

## 3. MoSCoW Feature Matrix

| Priority | Feature | Description |
| :--- | :--- | :--- |
| **P0** | **Non-blocking Interceptor** | Middleware wrapper for agent execution loops using `asyncio`. |
| **P0** | **State-Delta Ledger** | SQLite-based persistence of state snapshots and diffs. |
| **P0** | **Rollback API** | REST/gRPC endpoint to revert agent state to a specific `checkpoint_id`. |
| **P1** | **WebSocket Dashboard** | Real-time stream of agent decision nodes and confidence scores. |
| **P1** | **Anomaly Scoring** | Heuristic-based scoring comparing current trajectory vs. historical success paths. |
| **P1** | **Schema Validation** | Pydantic-based validation of state transitions at each checkpoint. |
| **P2** | **Auto-Correction Hook** | Trigger for LLM-based self-reflection when anomaly scores exceed thresholds. |
| **P2** | **Export/Import** | Serialization of full trajectory graphs for offline debugging. |

---

## 4. Non-Functional Requirements

*   **Latency (p95):** Interception overhead must be < 5ms per decision checkpoint.
*   **Memory Footprint:** Resident Set Size (RSS) must remain < 150MB under load of 100 concurrent agent threads.
*   **Offline-Readiness:** The proxy must function entirely in a local/air-gapped environment using local SQLite storage.
*   **Concurrency:** Must support asynchronous, non-blocking I/O to ensure the proxy does not throttle the agent's execution speed.
*   **Data Integrity:** Atomic writes to the SQLite ledger to ensure state consistency during system crashes.

---

## 5. Quantitative Success Metrics & KPIs

1.  **Interception Latency:** Average time added to the agent's decision loop (Target: < 2ms).
2.  **Rollback Success Rate:** Percentage of successful state-reversions without agent runtime exceptions (Target: > 99.9%).
3.  **Anomaly Detection Precision:** Ratio of flagged "deviant" trajectories that were confirmed as failures by human operators (Target: > 75%).
4.  **System Stability:** Proxy uptime and error rate during high-frequency agent decision cycles (Target: 99.99% availability).
5.  **Integration Velocity:** Time required for an engineer to instrument an existing agent framework (Target: < 30 minutes).