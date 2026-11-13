# Runtime architecture

The SDK is split between generated transport code and handwritten usability code.

```mermaid
flowchart LR
    subgraph User["Your application"]
        APP[Python code]
    end
    subgraph Handwritten["Handwritten layer<br/>src/sasvi/*.py"]
        ENT[SVIClient]
        SVC1[DocumentCollection]
        SVC2[AlertsService]
        SVC3[Search]
        SVC4[WorkflowsService]
        SVC5[ConfigDomain]
        BOUND[Bound objects:<br/>Document, Alert,<br/>WorkflowTask, ...]
    end
    subgraph Generated["Generated layer<br/>src/sasvi/_generated/**"]
        GEN[Service clients]
        MODELS[Request / Response models]
    end
    subgraph Wire["Transport"]
        RT[RetryingClient + httpx2]
    end
    subgraph Viya["Viya tenant"]
        SAS[SAS Visual Investigator]
    end

    APP --> ENT
    ENT --> SVC1
    ENT --> SVC2
    ENT --> SVC3
    ENT --> SVC4
    ENT --> SVC5
    SVC1 --> BOUND
    SVC2 --> BOUND
    SVC1 --> GEN
    SVC2 --> GEN
    SVC3 --> GEN
    SVC4 --> GEN
    SVC5 --> GEN
    BOUND -.refresh/update.-> GEN
    GEN --> RT
    RT --> SAS
```

The handwritten layer's job is to translate user-shaped operations
(`alert.disposition(...)`) into the corresponding sequence of generated requests,
to hand back bound Python objects, and to translate generated error payloads into
the typed exception hierarchy. The generated layer is broad but mechanical; the
handwritten layer is narrow but ergonomic.

## Generated code

The generated layer lives under `src/sasvi/_generated`.

What it provides:

- endpoint coverage across `alerts`, `datahub`, `sand`, `workflows`, `files`,
  `folders`, `transport`, and the `saslogon` client the OAuth token providers use
- generated request and response models
- low-level service fidelity

Why it is not enough on its own:

- generated methods mirror the service, not the user workflow
- document and alert mutation flows are harder to express directly
- repeated lock, fetch, and patch mechanics are easy to get wrong

## Handwritten layer

The handwritten layer lives in modules such as:

- `src/sasvi/_client.py`
- `src/sasvi/documents/`
- `src/sasvi/alerts/`
- `src/sasvi/search/`
- `src/sasvi/workflows/`
- `src/sasvi/admin/`

What it adds:

- `SVIClient` as one entry point
- bound objects with follow-on behavior
- task-oriented service helpers
- predictable error translation

## Why the docs focus on the stable surface

The stable handwritten layer is the fastest route from zero to working code. The generated layer
still matters, but it is best used when you already know which endpoint you need.

## Extension point

If a workflow is missing from the handwritten layer, start from `sasvi.api.<service>` first.
That lets you solve the immediate problem without forking the runtime model.
