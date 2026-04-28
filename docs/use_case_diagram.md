# FactGuard-AI Use Case Diagram

```mermaid
usecaseDiagram
actor User
actor "Groq API" as GroqAPI
actor "Serper API" as SerperAPI
actor "Google Check API" as GoogleAPI
actor "Gemini API" as GeminiAPI

usecase "Record Audio" as UC1
usecase "Switch System Mode" as UC2
usecase "View Live Transcript" as UC3
usecase "View Authenticity Gauge" as UC4
usecase "View Evidence Sources" as UC5
usecase "Verify Offline (Local Whisper + KB)" as UC6
usecase "Verify Online (Cloud APIs)" as UC7

User --> UC1
User --> UC2
User --> UC3
User --> UC4
User --> UC5

UC1 ..> UC6 : <<includes>>
UC1 ..> UC7 : <<includes>>

UC7 --> GroqAPI
UC7 --> SerperAPI
UC7 --> GoogleAPI
UC7 --> GeminiAPI
```
