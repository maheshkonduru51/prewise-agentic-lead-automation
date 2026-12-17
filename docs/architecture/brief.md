# Archify authoring brief
Deliver five independent landscape views. Use teal for the trusted Python process, blue for persisted state, amber for human decisions, dotted lines for planned adapters. Label simulated boundaries explicitly. Use the adjacent Mermaid sources as the topology. No secrets or example personal data.
1. System. Sources left, FastAPI centre, SQL store below and operator UI above. Group optional verified Meta, Forms, Telegram and CRM adapters outside the working path.
2. Workflow. Lay out eight stages left to right. Show receipt persistence before slow extraction and fan out score decisions vertically.
3. Providers. Separate mock from the approved live path. Draw a single selected Gemini profile, never a key carousel. Label validation and bounded retries.
4. ER. Place leads and events centrally. Show unique identity and event keys and dependent history. Qualifications live in event results and latest profile. Follow-ups live in outbox.
5. Recovery. Separate transport failures, validation failures, manual decisions and opt-out. Show pending event recovery after transaction rollback.
Export SVGs to docs/architecture/{system,workflow,providers,entities,recovery}.svg and reference the relative SVG path using Markdown image syntax in README.md after checking each export. The standalone HTML diagrams are already linked.

The original entities export documents the earlier schema. Use schema.html for the current eleven-table design. The generic CRM receiver now accepts mapped inbound payloads. Vendor-specific adapters remain optional.
