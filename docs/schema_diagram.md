# FactGuard-AI Schema Diagram

```mermaid
classDiagram
    class PayloadSchema {
      +String text
      +Boolean is_final
      +Float score
      +String verdict
      +List~SourceSchema~ sources
    }
    class SourceSchema {
      +String title
      +String link
      +String snippet
      +Float relevance_score
      +String domain
    }
    class WebSocketMessage {
      +String action
      +String mode
      +PayloadSchema payload
    }
    
    WebSocketMessage "1" --> "1" PayloadSchema : Contains
    PayloadSchema "1" --> "*" SourceSchema : Has Sources
```
