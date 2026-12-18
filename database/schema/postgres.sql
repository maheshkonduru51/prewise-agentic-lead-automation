BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 097159feb498

CREATE TABLE evaluation_results (
    report JSON,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id)
);

CREATE INDEX ix_evaluation_results_created ON evaluation_results (created);

CREATE TABLE leads (
    email VARCHAR(254),
    phone VARCHAR(16),
    status VARCHAR,
    source VARCHAR,
    profile JSON,
    score JSON,
    route VARCHAR,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    UNIQUE (email),
    UNIQUE (phone)
);

CREATE INDEX ix_leads_created ON leads (created);

CREATE INDEX ix_leads_status ON leads (status);

CREATE TABLE events (
    key VARCHAR NOT NULL,
    raw JSON NOT NULL,
    data JSON NOT NULL,
    lead_id INTEGER,
    result JSON,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    FOREIGN KEY(lead_id) REFERENCES leads (id),
    UNIQUE (key)
);

CREATE INDEX ix_events_created ON events (created);

CREATE INDEX ix_events_lead_id ON events (lead_id);

CREATE TABLE human_reviews (
    lead_id INTEGER,
    reason VARCHAR,
    resolution VARCHAR,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    FOREIGN KEY(lead_id) REFERENCES leads (id)
);

CREATE INDEX ix_human_reviews_created ON human_reviews (created);

CREATE INDEX ix_human_reviews_lead_id ON human_reviews (lead_id);

CREATE TABLE lead_activities (
    lead_id INTEGER NOT NULL,
    detail VARCHAR,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    FOREIGN KEY(lead_id) REFERENCES leads (id)
);

CREATE INDEX ix_lead_activities_created ON lead_activities (created);

CREATE INDEX ix_lead_activities_lead_id ON lead_activities (lead_id);

CREATE TABLE audit_logs (
    event_id INTEGER,
    detail JSON,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    FOREIGN KEY(event_id) REFERENCES events (id)
);

CREATE INDEX ix_audit_logs_created ON audit_logs (created);

CREATE INDEX ix_audit_logs_event_id ON audit_logs (event_id);

CREATE TABLE message_outbox (
    event_id INTEGER,
    lead_id INTEGER,
    message VARCHAR,
    state VARCHAR,
    booking VARCHAR,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    FOREIGN KEY(event_id) REFERENCES events (id),
    FOREIGN KEY(lead_id) REFERENCES leads (id),
    UNIQUE (event_id)
);

CREATE INDEX ix_message_outbox_created ON message_outbox (created);

CREATE INDEX ix_message_outbox_lead_id ON message_outbox (lead_id);

CREATE TABLE processing_errors (
    event_id INTEGER,
    kind VARCHAR,
    state VARCHAR,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    FOREIGN KEY(event_id) REFERENCES events (id)
);

CREATE INDEX ix_processing_errors_created ON processing_errors (created);

CREATE INDEX ix_processing_errors_event_id ON processing_errors (event_id);

INSERT INTO alembic_version (version_num) VALUES ('097159feb498') RETURNING alembic_version.version_num;

-- Running upgrade 097159feb498 -> 261775d35283

CREATE TABLE integration_connections (
    source VARCHAR NOT NULL,
    last_event_id INTEGER NOT NULL,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    FOREIGN KEY(last_event_id) REFERENCES events (id),
    UNIQUE (source)
);

CREATE INDEX ix_integration_connections_created ON integration_connections (created);

CREATE TABLE qualifications (
    event_id INTEGER NOT NULL,
    profile JSON NOT NULL,
    model JSON NOT NULL,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    FOREIGN KEY(event_id) REFERENCES events (id)
);

CREATE INDEX ix_qualifications_created ON qualifications (created);

CREATE INDEX ix_qualifications_event_id ON qualifications (event_id);

CREATE TABLE follow_ups (
    outbox_id INTEGER NOT NULL,
    purpose VARCHAR NOT NULL,
    id SERIAL NOT NULL,
    created TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    FOREIGN KEY(outbox_id) REFERENCES message_outbox (id),
    UNIQUE (outbox_id)
);

CREATE INDEX ix_follow_ups_created ON follow_ups (created);

UPDATE alembic_version SET version_num='261775d35283' WHERE alembic_version.version_num = '097159feb498';

-- Running upgrade 261775d35283 -> 9a21bc913a71

CREATE INDEX ix_integration_last_event ON integration_connections (last_event_id);

ALTER TABLE events ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE events FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE events FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE events FROM authenticated; END IF; END $$;

ALTER TABLE leads ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE leads FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE leads FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE leads FROM authenticated; END IF; END $$;

ALTER TABLE lead_activities ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE lead_activities FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE lead_activities FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE lead_activities FROM authenticated; END IF; END $$;

ALTER TABLE qualifications ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE qualifications FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE qualifications FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE qualifications FROM authenticated; END IF; END $$;

ALTER TABLE follow_ups ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE follow_ups FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE follow_ups FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE follow_ups FROM authenticated; END IF; END $$;

ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE audit_logs FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE audit_logs FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE audit_logs FROM authenticated; END IF; END $$;

ALTER TABLE processing_errors ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE processing_errors FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE processing_errors FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE processing_errors FROM authenticated; END IF; END $$;

ALTER TABLE message_outbox ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE message_outbox FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE message_outbox FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE message_outbox FROM authenticated; END IF; END $$;

ALTER TABLE evaluation_results ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE evaluation_results FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE evaluation_results FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE evaluation_results FROM authenticated; END IF; END $$;

ALTER TABLE human_reviews ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE human_reviews FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE human_reviews FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE human_reviews FROM authenticated; END IF; END $$;

ALTER TABLE integration_connections ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE integration_connections FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE integration_connections FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE integration_connections FROM authenticated; END IF; END $$;

ALTER TABLE alembic_version ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE alembic_version FROM PUBLIC;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='anon') THEN REVOKE ALL ON TABLE alembic_version FROM anon; END IF; END $$;

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='authenticated') THEN REVOKE ALL ON TABLE alembic_version FROM authenticated; END IF; END $$;

UPDATE alembic_version SET version_num='9a21bc913a71' WHERE alembic_version.version_num = '261775d35283';

COMMIT;
