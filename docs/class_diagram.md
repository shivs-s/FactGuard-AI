# FactGuard-AI Class Diagram

```mermaid
classDiagram
    class App {
      +String systemMode
      +toggleMode()
    }
    class Dashboard {
      +render()
    }
    class AuthenticityGauge {
      +Number score
      +animateNeedle()
    }
    class LiveTranscript {
      +Array~String~ segments
    }
    class BackendMain {
      +websocket_endpoint()
      +health_check()
    }
    class STTService {
      +sliding_window_transcribe()
      +groq_fallback()
    }
    class VerifyEngine {
      +run_pipeline()
      +stage1_mirror_image()
      +stage2_api_veto()
      +stage3_consensus()
      +stage4_direction()
      +stage5_assembly()
    }
    class NLPService {
      +get_embeddings()
      +check_contradiction()
    }

    App "1" *-- "1" Dashboard
    Dashboard "1" *-- "1" AuthenticityGauge
    Dashboard "1" *-- "1" LiveTranscript
    BackendMain --> STTService
    BackendMain --> VerifyEngine
    VerifyEngine --> NLPService
```
