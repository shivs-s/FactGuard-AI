# FactGuard-AI ER Diagram

```mermaid
erDiagram
    CLAIM {
        string id PK
        string text
        float score
        string verdict
        datetime timestamp
    }
    SOURCE {
        string id PK
        string title
        string url
        string domain
        string snippet
    }
    KNOWLEDGE_BASE_ENTRY {
        string id PK
        string topic
        string fact
        string subject
        string object
    }
    CLAIM ||--o{ SOURCE : verified_by
    CLAIM }|--o| KNOWLEDGE_BASE_ENTRY : references
```
