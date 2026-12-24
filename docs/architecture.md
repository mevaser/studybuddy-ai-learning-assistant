# Engineering decisions

## Where the data goes

```mermaid
flowchart LR
  A[Student] --> G[JWT authorizer]
  B[Lecturer] --> G
  G --> P[Policy and enrollment]
  P --> R[Course retrieval]
  P --> U[Own preferences]
  R --> T[Chat and daily count transaction]
  T --> K[Keys-only stream]
  K --> Q[SQS]
  Q --> W[Classifier]
  W --> D[Topic and count transaction]
  P --> L[Report]
  D --> L
  Q --> F[Dead letter queue]
```

This is a proposed architecture. The loopback lab simulates roles, uses an in-memory store and runs classification immediately. The cloud handlers and the lab call the same service. No original student data, Cognito accounts, course files, or production routes are used.

## Identity and visibility

- [Policy](../backend/access.py) treats API Gateway's verified access-token subject as the user. The teacher group alone is insufficient. A teacher also needs a matching assignment for the requested course. There is no implicit administrator bypass.
- Students can update one interest tag and read their own course history. [Roster](../backend/reports.py) exposes display names and subject IDs to assigned teachers. Individual reports check enrollment. The API never returns transcripts, actual prompts or personal profiles to the lecturer. The reporting path uses only members and per-day projections.
- The browser lab is intentionally a single-person role simulator with fabricated identities. It does not authenticate anyone. The reference [PKCE helper](../frontend/login.mjs) creates the S256 challenge and checks the callback origin, path and single-use state. A real hosted UI would still need the Cognito domain, secure popup messaging, code exchange, token lifecycle and logout. Never place a confidential client credential in a browser.
- Do not expose direct Lambda invocation to users. Trust in the authorizer depends on the invocation boundary. The local role switch is absent from the cloud handler. Errors return generic messages and log only failure types.
- The historical project used separate services for embeddings, language generation and topic classification. Version 2 uses a bilingual, deterministic teaching pack. Classification and retrieval are scoped by course. No biography goes to an external model.

## DynamoDB access patterns

| Partition | Sort key | Read pattern |
| --- | --- | --- |
| person:subject | profile | Own interest |
| class:course | member:subject | Role lookup or enrolled students |
| chat:course:subject | request ID | Own message or own partition |
| stats:course | YYYY-MM-DD:subject | Inclusive local-day reports |

[Storage](../backend/dynamo.py) uses strongly consistent point reads and follows LastEvaluatedKey on partition queries. Dates use Asia/Jerusalem and a next-day exclusive boundary. An individual report currently reads the course's daily range and reduces it to the selected student server-side. At larger scale, index per student and date. History returns 30 messages but currently sorts the retained partition in memory. Enrollment is current, so a historical report can change if membership changes.

A conditional transaction stores each answer once and increments its day counter. The client must reuse its request ID for transport retries. A parallel duplicate can run local retrieval twice but cannot increment the counter twice. Message TTL is 30 days and the API excludes expired history immediately. DynamoDB deletion is asynchronous. Daily counts, identifiers, preferences and membership need an institutional retention and deletion policy before production.

## Failure modes

[Stream relay and consumer](../backend/events.py) pass only three IDs. The queue does not carry text. Retries mark only failed records. The classifier writes its label and increments the topic counter in one conditional transaction. An unmatched question is a successful unknown label. Failures remain pending. Replaying a completed message is harmless. Events for deleted messages are skipped.

The [SAM reference](../template.yaml) includes limited retry policies, a failure queue, an alarm, scoped IAM, managed queue encryption and a public Cognito client without a secret. The alarm has no notification target. Redrive needs operator review because stream and SQS failure envelopes differ. The template does not recreate the university deployment, provision enrollments or wire a live login UI. Linting and emulation do not validate real IAM, AWS event delivery, capacity or billing. Provisioning resources could incur charges. There is no deployment step.

## Before handling real data

Confirm decommissioning or revoke the historical client credentials. Review remaining public Git history separately. Establish enrollment provisioning, deletion, consent, audit and incident procedures. Restrict permissions and log retention in the target account. Validate the trusted identity boundary and measure relevance on representative, approved course questions before replacing the sample retrieval engine.
