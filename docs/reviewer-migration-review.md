# Reviewer and coordination migration review

Revision c1d3e5f709ab follows 9a21bc913a71. It creates six new tables: workflow_leases, workflow_stops, workflow_progress, reviewer_sessions, reviewer_runs, and reviewer_limits. It adds an index on reviewer_runs.session_id. It enables RLS on each new table and revokes browser-role and PUBLIC grants. No existing lead, audit, evaluation, identity, or auth table is modified.

Reviewer sessions contain serialized isolated synthetic SQLite workspaces. The API only accepts sample identifiers and scopes every run to a hashed, random session cookie. Sessions expire after two hours. Rows remain private after expiry. Retention cleanup requires separate review.

Workflow coordination uses a PostgreSQL transaction advisory lock and a fenced lease. Stop signals are visible across transactions. Failed stop operations retain their hold for operator investigation. Progress is stored separately so another instance can read it. Use a direct or session-pooled PostgreSQL connection with the table owner or an explicitly authorized backend role.

Risks include additional database connections, storage growth, and serialized workflow throughput. Preview must verify lock behavior, request duration, privileges and synthetic isolation. Rollback uses application rollback while retaining the additive tables and audit history. The migration deliberately refuses automatic downgrade. Failed stop holds require investigation before release.
