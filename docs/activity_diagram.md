# FactGuard-AI Activity Diagram

```mermaid
stateDiagram-v2
    [*] --> RecordAudio
    RecordAudio --> BufferAudio : User speaks
    BufferAudio --> STTTranscription : Every 250ms Audio Chunk
    STTTranscription --> CheckMode
    
    CheckMode --> OfflineMode : If Mode == OFFLINE
    CheckMode --> OnlineMode : If Mode == ONLINE

    state OfflineMode {
        [*] --> LocalWhisper
        LocalWhisper --> Stage0_KBCheck
        Stage0_KBCheck --> Stage1_MirrorGate
        Stage1_MirrorGate --> ScoreAssembly
        ScoreAssembly --> [*]
    }

    state OnlineMode {
        [*] --> GroqWhisper
        GroqWhisper --> Stage0_KBCheck_Online
        Stage0_KBCheck_Online --> Stage1_MirrorGate_Online
        Stage1_MirrorGate_Online --> Stage2_GoogleFactCheck
        Stage2_GoogleFactCheck --> Stage3_SerperSearch
        Stage3_SerperSearch --> Stage4_DirectionCheck
        Stage4_DirectionCheck --> Stage5_GeminiAssembly
        Stage5_GeminiAssembly --> [*]
    }

    OfflineMode --> UpdateUI
    OnlineMode --> UpdateUI
    UpdateUI --> [*] : Display Score & Sources
```
