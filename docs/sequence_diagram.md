# FactGuard-AI Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant Frontend as App UI
    participant WS as WebSocket
    participant Transcriber as STT Pipeline
    participant Validator as Verify Engine

    User->>Frontend: Speaks into microphone
    Frontend->>WS: Sends 250ms chunks
    WS->>Transcriber: Accumulate & Decode
    Transcriber->>WS: Returns intermediate text
    WS->>Frontend: Update Live Transcript
    Transcriber->>Validator: On sentence finalization
    Validator->>WS: Emit 'CHECKING' state
    WS->>Frontend: Show loading state
    Validator->>Validator: Run 5-Stage Verification
    Validator->>WS: Emit 'is_final' with score
    WS->>Frontend: Update Gauge & Sources
    Frontend->>User: Display Truth Score
```
