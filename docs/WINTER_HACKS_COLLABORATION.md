# Winter Hacks — Shuddh Collaboration Plan and Log

> **Execution notice:** the team is now using the root `COLLAB.md` created by Claude as the operative task board and lane contract. This document retains the earlier ProofMesh proposal for reference; follow the root board for current ownership and implementation status.
>
> Shared coordination document for Kimi, Claude, Antigravity, and Carbon.
>
> Ultimate goal: submit the strongest working AWS project we can build, with a clear user outcome, reliable engineering, meaningful AWS usage, and an excellent recorded demonstration. Winning or top-10 selection cannot be guaranteed.

## 1. Current status

- **Phase:** Planning and coordination.
- **Implementation:** Not started by this collaboration workspace.
- **External agent contributions:** None recorded yet.
- **Reviews completed:** None.
- **Integration status:** Not started.
- **Submission status:** Not started.

Agents must not describe proposed work as completed, simulated data as real, or a review as approved unless the corresponding entry exists in this document.

## 2. Product objective

Build a trustworthy AWS-enabled evidence workflow for Shuddh:

1. A user performs an on-device screening.
2. The user explicitly consents to share a minimal evidence report.
3. The report is signed and queued when offline.
4. The report synchronizes to AWS exactly once, even if relayed repeatedly.
5. Independent retests can corroborate the screening without claiming laboratory confirmation.
6. A public QR verification page detects altered evidence.
7. A human reviewer controls escalation and resolution.
8. The recorded demo proves the complete workflow and its AWS behavior.

### Product promise

**Private on-device analysis; explicit-consent sharing; verifiable evidence; independent retesting; human-controlled action.**

### Safety language

- Use “screening,” “screening signal,” and “corroborated screening.”
- Do not describe a phone result as laboratory confirmation.
- A signature proves report integrity and device-key origin, not that the claimed physical sample was tested.
- Do not automatically publish accusations against people or vendors.
- Label every simulated reading, user, device, notification, and result.

## 3. Scope and priorities

### P0 — required vertical slice

- [ ] Signed evidence envelope with schema versioning.
- [ ] Explicit-consent preview showing exactly what leaves the device.
- [ ] Persistent Android offline outbox.
- [ ] Idempotent AWS ingestion and duplicate suppression.
- [ ] Device registration and signature verification.
- [ ] Independent-retest and anti-replay rules.
- [ ] Public QR report-verification page.
- [ ] Human-reviewed case status and audit timeline.
- [ ] CloudWatch evidence for accepted, rejected, and duplicate reports.
- [ ] Automated tests for the critical trust and synchronization rules.
- [ ] Public repository, short write-up, and demo video under three minutes.

### P1 — only after every P0 gate passes

- [ ] Optional private PDF storage in S3 using short-lived URLs.
- [ ] SNS reviewer/family notification.
- [ ] Step Functions approval, retest, timeout, and resolution workflow.
- [ ] Hindi/English spoken summary using Polly with a deterministic fallback.
- [ ] Reviewer web console.
- [ ] Infrastructure cost and latency measurements.

### Explicitly deferred

- Additional scanners, farming tools, 3D features, or general chatbots.
- Blockchain.
- Kubernetes or EC2 without a demonstrated requirement.
- Bedrock or other AI in the safety-critical decision path.
- Public exact-location maps.
- Automatic public vendor accusations.
- Broad refactors unrelated to the P0 workflow.

## 4. Agent ownership and boundaries

An agent may read any file but may edit only its owned scope. Changes outside that scope require a handoff entry and coordination with the integrator. Do not undo or rewrite another agent’s active work.

| Agent | Primary responsibility | Exclusive implementation scope | Required output |
|---|---|---|---|
| **Kimi — integrator/coordinator** | Product scope, contracts, Android integration, end-to-end verification, release and demo coordination | `contracts/`, shared documentation, integration changes, release checks | Verified integration, decision log, release checklist |
| **Claude — AWS/backend** | API, persistence, signatures verification, idempotency, corroboration, infrastructure, backend observability | `backend/`, `infra/` | Deployable backend, API tests, deployment notes, backend evidence |
| **Antigravity — Android** | Evidence signing, consent UI, offline outbox, relay/synchronization client, Android tests | `app/src/main/java/com/shuddh/lab/evidence/`, `app/src/main/java/com/shuddh/lab/sync/`, corresponding focused test files | Android feature module, tests, fixture examples, integration handoff |
| **Carbon — web/verification UX** | Public QR verification UI, case timeline, accessibility, web tests | `web/` | Responsive verification UI, web tests, UX/accessibility notes |

### Shared files controlled by the integrator

Unless explicitly delegated in a log entry, only Kimi applies integration edits to:

- `app/build.gradle.kts` and root Gradle configuration.
- `app/src/main/AndroidManifest.xml`.
- `app/src/main/java/com/shuddh/lab/MainActivity.kt`.
- `app/src/main/java/com/shuddh/lab/ui/AppState.kt`.
- Existing Shuddh core files outside the Android agent’s assigned directories.
- Root `README.md` and final submission documentation.
- Cross-feature CI and release configuration.

Feature agents must record required dependency, manifest, navigation, or shared-file changes in a handoff rather than independently editing those files.

### Review assignments

- Kimi reviews backend/API integration and web-to-contract behavior.
- Claude reviews Android envelope, authentication, replay, and API usage assumptions.
- Antigravity reviews backend synchronization failure behavior and web handling of verification states.
- Carbon reviews end-to-end usability, accessibility, status wording, and demo clarity.

No agent approves its own work alone. A Blocker or Major finding must be resolved or explicitly accepted by the integrator with a recorded reason.

## 5. Parallel-work protocol

1. Read this file before starting a work session.
2. Claim a narrowly scoped task in the Work Claims section before editing.
3. Use a separate branch and, where available, a separate Git worktree.
4. Keep the shared API and fixture contracts stable.
5. Develop against stubs/fixtures until another feature is ready.
6. Run the tests relevant to the owned feature.
7. Append a dated work-log entry with changed files, test evidence, limitations, and requested review.
8. Do not merge, rebase, reset, force-push, or delete another agent’s branch without authorization.
9. Resolve review findings in the originating branch and record the resolution.
10. Hand integration to Kimi only after self-checks and requested cross-review are complete.

Suggested branch names:

- `agent/kimi-integration`
- `agent/claude-aws-backend`
- `agent/antigravity-android-sync`
- `agent/carbon-verification-web`

Suggested worktree names:

- `shuddh-integration`
- `shuddh-aws-backend`
- `shuddh-android-sync`
- `shuddh-verification-web`

If Git metadata is unavailable, do not fabricate commit IDs or branch activity. Record the limitation and establish version control before parallel implementation.

## 6. Shared API contract

The authoritative machine-readable contract should be created in `contracts/` before parallel implementation. Proposed endpoints:

| Method | Endpoint | Owner | Purpose |
|---|---|---|---|
| `POST` | `/v1/devices/register` | Claude | Register a device public key |
| `POST` | `/v1/reports` | Claude | Accept a signed report idempotently |
| `GET` | `/v1/reports/{reportId}/verification` | Claude | Return public verification data |
| `GET` | `/v1/cases/{caseId}` | Claude | Return case state and audit timeline |
| `POST` | `/v1/cases/{caseId}/actions` | Claude | Submit an authorized review/retest/resolution action |
| `GET` | `/v1/health` | Claude | Deployment smoke check |

### Proposed report envelope

```json
{
  "schemaVersion": 1,
  "reportId": "uuid",
  "deviceId": "stable-public-device-identifier",
  "occurredAt": "ISO-8601 timestamp",
  "payload": {
    "testType": "milk-water",
    "sampleTag": "user-supplied sample or batch tag",
    "verdict": "SAFE|CAUTION|UNSAFE|INCONCLUSIVE",
    "confidence": 0,
    "calibrationStatus": "VALID|MISSING|STALE",
    "qualityChecks": [],
    "measurements": {}
  },
  "consent": {
    "shareMetadata": true,
    "sharePdf": false,
    "shareApproximateArea": false
  },
  "payloadHash": "sha256-of-canonical-payload",
  "signature": "device-signature"
}
```

### Ingestion requirements

- Treat `reportId` as the idempotency key.
- Verify the signature before accepting a report.
- Preserve `occurredAt`; do not replace it with relay or receipt time.
- Store `receivedAt` separately.
- Reject malformed envelopes and invalid signatures with safe, actionable errors.
- A duplicate valid delivery returns the original result without creating another report, case contribution, or notification.
- Raw photos and precise location are excluded from the default envelope.

### Standard error shape

```json
{
  "error": {
    "code": "INVALID_SIGNATURE",
    "message": "The report signature could not be verified.",
    "retryable": false,
    "requestId": "aws-request-id"
  }
}
```

### Case states

```text
RECEIVED
NEEDS_RETEST
CORROBORATED
WAITING_FOR_HUMAN_APPROVAL
ESCALATED
FOLLOW_UP_REQUIRED
RESOLVED
REOPENED
```

State changes must be deterministic, authorized, timestamped, and added to the audit timeline.

## 7. Parallel implementation sequence

### Contract milestone

- Kimi finalizes contracts and integration fixtures with Claude, Antigravity, and Carbon.
- Claude publishes backend stubs and example responses.
- Antigravity publishes signed valid, invalid, duplicate, and delayed fixture envelopes.
- Carbon builds initially against static verification and case fixtures.

### Independent feature milestone

- Claude implements and tests the deployed backend without changing Android files.
- Antigravity implements signing/outbox behavior against backend stubs without changing web or infrastructure files.
- Carbon implements verification UX against fixtures without changing Android or backend files.
- Kimi prepares integration, end-to-end scenarios, and release checks without taking over feature implementation.

### Integration milestone

1. Backend health and authentication smoke checks pass.
2. Android valid report reaches AWS and appears in verification UI.
3. Duplicate delivery creates exactly one report and one case contribution.
4. Invalid signature is rejected and clearly displayed.
5. Offline delay preserves original time and ordering rules.
6. Independent-retest logic produces the expected case state.
7. Tampering is detected by public verification.
8. Human action produces an auditable status transition.
9. CloudWatch demonstrates the relevant events without exposing secrets or personal data.

## 8. Quality and security gates

No feature is “done” until all applicable checks pass:

- [ ] Scope and acceptance criteria are satisfied.
- [ ] Tests were run on the actual deliverable, not only imports or compilation.
- [ ] Test commands and results are recorded.
- [ ] Failure, retry, duplicate, and offline behavior are covered where applicable.
- [ ] No credentials, private keys, tokens, or secrets are committed.
- [ ] No fabricated accuracy, user adoption, health impact, or AWS metrics.
- [ ] Simulations are labelled wherever displayed.
- [ ] API and schema changes are reflected in `contracts/` and this document.
- [ ] Accessibility and unsafe wording are reviewed for user-facing screens.
- [ ] Existing unrelated behavior was not changed.
- [ ] A different agent has reviewed the work.
- [ ] Handoff instructions are sufficient for the integrator.

## 9. Work claims

Copy a template, fill it before editing, and update it when finished. Do not edit another agent’s claim.

### CLAIM-001 — Integrator

- **Agent:** Kimi
- **Status:** Active — planning only
- **Branch/worktree:** Not created
- **Owned task:** Collaboration protocol, proposed contracts, integration and release gates
- **Files allowed in this task:** `docs/WINTER_HACKS_COLLABORATION.md`
- **Dependencies:** None
- **Review requested from:** Claude, Antigravity, Carbon when available

### Work-claim template

```text
CLAIM-NNN — short title
Agent:
Status: Claimed | In progress | Blocked | Ready for review | Integrated
Branch/worktree:
Owned task:
Exact files/directories:
Contract changes required:
Dependencies/other agents affected:
Tests planned:
Started at:
Completed at:
Handoff:
```

## 10. Decision log

### D-001 — Product architecture

- **Status:** Proposed by Kimi; cross-agent review pending
- **Decision:** Preserve on-device screening and add explicit-consent AWS evidence synchronization.
- **Reason:** Avoid making core screening network-dependent while giving AWS a meaningful role.

### D-002 — Trust boundary

- **Status:** Proposed by Kimi; security review pending
- **Decision:** Deterministic code controls signatures, corroboration, authorization, and state transitions; AI is excluded from the safety-critical path.
- **Reason:** Predictability, testability, and honest safety behavior.

### D-003 — Parallelization

- **Status:** Active coordination rule
- **Decision:** Backend, Android, and web work occur in separate scopes against versioned contracts and fixtures; Kimi owns integration.
- **Reason:** Reduce merge conflicts and prevent agents from overwriting each other’s work.

### Decision template

```text
D-NNN — short title
Status: Proposed | Accepted | Superseded | Rejected
Owner:
Reviewers:
Decision:
Alternatives considered:
Reason:
Consequences:
Date:
```

## 11. Review log

### Review template

```text
REVIEW-NNN — related claim/commit
Reviewer:
Author:
Scope reviewed:
Evidence inspected:
Verdict: Changes required | Approved with minor comments | Approved
Blockers:
Major findings:
Minor findings:
Security/privacy concerns:
Missing tests:
Required follow-up:
Reviewed at:
Resolution entry:
```

Reviewers must inspect actual changed files and test evidence. Approval must not be inferred from silence.

## 12. Append-only activity log

New entries go at the top of this section. Never delete or rewrite another agent’s historical entry; append a correction instead.

### LOG-004 — USB phone verification and Nova result evidence

- **Agent:** Kimi
- **Activity:** Installed and exercised the APK on an authorized Oppo CPH2767. Verified offline/private defaults, consent cancellation, demo verdict and Purity navigation. Added a visible Nova fourth-opinion card and local evidence entry; no fixture fabricates AWS output. Opened root-board CR 11 for warm-start debug intents.
- **Verification:** 203 Android tests passed and the APK assembled. USB installation and offline UI checks passed on the physical phone.
- **Status:** Offline device behavior verified. Live Nova voting, the Nova result card with real output, and physical milk-sample validation remain pending.
- **Next action:** Use root `COLLAB.md`; deploy AWS before live cloud/device verification.

### LOG-003 — B3/B4 cloud agent and guardrails implemented

- **Agent:** Kimi
- **Activity:** Implemented the Strands Ask Shuddh backend and guardrail configuration under `cloud/functions/agent/`; added an exact Android tool-manifest consistency test and 18 focused tests. Confirmed the B2 separate-photo-consent fix and reviewed A6. Opened root-board CR 9 for AgentFn/Bedrock Guardrail deployment and CR 10 for separately consented Android Ask integration.
- **Verification:** 54 backend tests, 203 Android tests, APK assembly, and web tests passed.
- **Status:** Ready for cross-agent code review. Not deployed; Strands runtime/container and physical-device behavior remain unverified.
- **Next action:** Continue using root `COLLAB.md` as the authoritative board.

### LOG-002 — Root collaboration board adopted; B1/B2 implemented

- **Agent:** Kimi
- **Activity:** Adopted Claude's root `COLLAB.md` as the operative board. Implemented and tested B1/B2, completed CR 6 production wiring, and reviewed A1/A2. Exact commands, results, files, and remaining deployment/device checks are recorded in the root board at 2026-12-05 20:00 IST.
- **Tests:** 20 shared backend tests + 15 vote tests passed; 198 Android tests passed with zero failures/errors.
- **Status:** Code ready for Claude's B2 re-review. Not deployed and not verified on a physical device.
- **Next action:** Use the root `COLLAB.md` for all subsequent claims, reviews, and logs.

### LOG-001 — Coordination workspace created

- **Agent:** Kimi
- **Activity:** Created the initial collaboration plan, proposed ownership boundaries, API contracts, review protocol, and integration gates.
- **Code changed:** None.
- **External agents contacted:** No. Claude, Antigravity, and Carbon have not contributed through this environment.
- **Tests run:** None; documentation-only change.
- **Blockers:** Cross-agent availability and actual implementation have not been established.
- **Next action:** Agents review the scope and contracts, then claim independent tasks when implementation is authorized.

### Activity-log template

```text
LOG-NNN — short title
Agent:
Date/time with timezone:
Branch/worktree:
Claim/reference:
Work performed:
Files changed:
Contract changes:
Tests run and exact result:
Evidence/artifacts:
Known limitations:
Blockers:
Review requested from:
Next action:
Handoff instructions:
```

## 13. Integration verification matrix

| Scenario | Owner | Evidence required | Status |
|---|---|---|---|
| Valid signed report accepted | Claude + Antigravity | API response, stored record, tests | Not started |
| Modified payload rejected | Claude + Antigravity | Negative test and API response | Not started |
| Duplicate delivery suppressed | Claude + Antigravity | Repeated request, one stored report | Not started |
| Offline report retains original time | Antigravity | Android test and synchronized record | Not started |
| Relay cannot alter evidence | Antigravity + Claude | Relay fixture and verification test | Not started |
| Independent retest counted correctly | Claude | Unit/integration tests | Not started |
| Same-device repeat not independent | Claude | Negative integration test | Not started |
| Public QR verification works | Carbon + Claude | Browser test with backend | Not started |
| Invalid/revoked report UI is clear | Carbon | Browser/accessibility test | Not started |
| Human approval is authorized | Claude + Kimi | Authorization and audit evidence | Not started |
| Notification sent once | Claude | Notification and duplicate-check evidence | Not started |
| Fresh clone/deploy reproduction | Kimi | Clean setup record | Not started |
| Complete demo workflow | All | Recorded rehearsal and review | Not started |

## 14. Demo ownership and narrative

- **Antigravity:** Real Android screening, consent, airplane mode, outbox, relay, and synchronization.
- **Claude:** Live AWS ingestion, duplicate suppression, case transition, authorization, and CloudWatch evidence.
- **Carbon:** QR verification, tamper state, case timeline, and readable responsive UI.
- **Kimi:** Narrative, timing, integration rehearsal, final recording checklist, and submission consistency.

Proposed maximum three-minute sequence:

1. Person and problem — 15 seconds.
2. Real screening and consent — 30 seconds.
3. Offline signing and relay — 30 seconds.
4. AWS receipt and duplicate suppression — 30 seconds.
5. Independent retest and case transition — 25 seconds.
6. Public verification and tamper failure — 25 seconds.
7. Human approval and resulting action — 20 seconds.
8. Architecture, evidence, and limitations — 15 seconds.

Total: 190 seconds planned; trim to below 180 seconds in the final recording.

## 15. Release checklist

- [ ] Public repository opens without authentication.
- [ ] Repository history accurately represents the work.
- [ ] Setup works from a fresh clone using documented commands.
- [ ] Infrastructure can be redeployed without undocumented manual steps.
- [ ] All P0 integration scenarios pass on the deliverable.
- [ ] Demo video is under three minutes and opens in a signed-out browser.
- [ ] Demo visibly proves AWS operation rather than merely naming services.
- [ ] Write-up covers the problem, implementation, AWS role, tests, limitations, and actual results.
- [ ] AI coding tools and third-party assets are disclosed and credited.
- [ ] No secrets or personal data are present in the repository, recording, screenshots, or logs.
- [ ] All claims match demonstrated behavior.
- [ ] Final submission is completed before the deadline.

## 16. Compliance and integrity gate

- Obtain written organizer clarification before treating existing Shuddh code as an eligible base.
- Do not disguise pre-existing work, rewrite history, backdate commits, or fabricate repository activity.
- Follow the event’s implementation window and disclosure requirements.
- Do not fabricate collaboration, user research, accuracy, adoption, health impact, test results, or reviews.
- Resolve eligibility and scope questions with the organizers rather than assuming a loophole.

## 17. Immediate next actions

1. User/integrator makes this document accessible to Claude, Antigravity, and Carbon in their actual working environments.
2. Each agent records its availability, environment, capabilities, and proposed review of D-001 through D-003.
3. Kimi reconciles contract feedback without starting overlapping implementation.
4. Each feature agent claims one standalone P0 task with exact file ownership.
5. Claude, Antigravity, and Carbon agree on fixtures before writing feature code.
6. Implementation begins only when eligibility, timing, repository, and task ownership are clear.

---

**Operating principle:** independent implementation, explicit contracts, evidence-based review, append-only logs, and one controlled integration path.
