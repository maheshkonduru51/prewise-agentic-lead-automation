# Consent and dispatch security

OPTED_OUT is terminal on the canonical lead. Normalized email and phone link sources. Instagram sender history supports suppression without authorizing a name-only merge. An unlinked identity cannot reliably be associated with a previous opt-out. No verified re-consent process is implemented. Neither a new enquiry nor an operator status shortcut may restore consent.

Moving to OPTED_OUT cancels actionable outbox states, pending booking actions and open retries. Follow-up rows are historical. Their eligibility is determined by the linked outbox state. Earlier simulated sends remain historical. Activity records explain cancellations. A replay returns the original event result and cannot authorize delivery. Human assistance is recorded for manual handling independently of automated marketing.

Workflow.dispatch reloads persisted state, checks the canonical lead and in-flight stop markers, and invokes only the simulated transport under a consent lock. Initial dispatch and delivery retries use this same gate. A stop registers before waiting for the processing lock. This covers a single application process, including competing threads. It cannot retract a completed send. Multi-worker execution, distributed consent coordination, real scheduling and external delivery are unverified. Before any external integration require access control, durable consent records, provider-specific cancellation and final authorization at the sending boundary.

[Offline evidence](testing/c27_opt_out.md)

## C28 human handover

A human request registers an outreach hold before waiting for the local workflow lock. Entering HANDED_OVER suppresses outstanding outbox work and delivery retries. The dispatch gate independently checks lead status, including after a stale queue entry is restored. Linked enquiries reuse an unresolved review. Combined unsubscribe and assistance requests retain manual review under terminal OPTED_OUT. An open review tracks responsibility at queue level only. There is no named owner field or transition to close an opted-out lead.

Operator actions must satisfy both the action allowlist and domain.edges. A rejected transition commits an audit and, for an existing lead, a timeline entry before returning HTTP 409. Unsupported action strings are redacted. Verification covers a single process and linked identities in simulated delivery.
