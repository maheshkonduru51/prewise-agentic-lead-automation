# Prototype scoring policy · v1.0

These are demonstration assumptions. Prewise has supplied no minimum budget, conversion target or price list. Change rubric.json and bump its version before recalibration.

|Signal|Weight|Award rule|
|---|---:|---|
|Service clarity|30|A recognized service in the original message and a validated need. Negations, job searches and safety flags suppress points.|
|Budget|20|Award 10 for an explicit amount. Reserve 10 for commercial fit, currently unknown.|
|Timeline|20|A recognized time or urgency phrase also extracted into the timeline.|
|Authority|15|Explicit self-identification as an owner, founder, CEO, director or decision maker.|
|Engagement|15|Usable email or phone.|

Other points require service clarity. Maximum currently achievable is 90. The confidence value comes from extraction and is independent of points. Mock values are heuristic.

* HOT starts at 75. A founder requesting SEO today with a contact scores 80. Start the simulated consultation conversation.
* WARM is 45–74. SEO plus email scores 45. Ask for a timeline and budget.
* COLD is 0–44. A newsletter enquiry scores zero and is parked.

Opt-out overrides everything. Human requests, complaints, threats, detected manipulation, conflicting or missing identity and confidence below 0.65 require review. No automated release from handover. Two simulated sends per lead by default. A demo slot is a suggestion only.

## Routing clarification
Commercial points are independent of the decision confidence gate. The [routing policy](testing/routing/c13_routing_fix.md) permits evidence-backed silent parking for clear browsing intent. Mixed signals are reviewed. Consent and safety take precedence. The 65% threshold and all rubric weights remain unchanged.
