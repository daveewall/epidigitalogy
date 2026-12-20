-- Migration: 001_initial_schema
-- Created: 2026-12-20
-- Description: Initial database schema for epidigitalogy-modern

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable TimescaleDB extension (if available)
-- CREATE EXTENSION IF NOT EXISTS timescaledb;

-- =====================================================
-- Table: hosts
-- Description: Canonical host identity registry
-- =====================================================
CREATE TABLE hosts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    bitdefender_computer_id VARCHAR(24) UNIQUE,
    defender_hostname VARCHAR(255),
    fqdn VARCHAR(512),
    ip_address INET,
    first_seen TIMESTAMP NOT NULL DEFAULT NOW(),
    last_seen TIMESTAMP NOT NULL DEFAULT NOW(),
    os_info JSONB,
    agent_status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_hosts_bd_computer_id ON hosts(bitdefender_computer_id);
CREATE INDEX idx_hosts_defender_hostname ON hosts(defender_hostname);
CREATE INDEX idx_hosts_last_seen ON hosts(last_seen);

-- =====================================================
-- Table: events
-- Description: Unified event table - all AV detections and security events
-- =====================================================
CREATE TABLE events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    host_id UUID NOT NULL REFERENCES hosts(id) ON DELETE CASCADE,
    timestamp TIMESTAMP NOT NULL,
    source_system VARCHAR(50) NOT NULL,
    source_event_id VARCHAR(255),
    event_type VARCHAR(100) NOT NULL,
    severity VARCHAR(20),
    threat_name VARCHAR(500),
    threat_id VARCHAR(100),
    category VARCHAR(100),
    action_taken VARCHAR(100),
    file_path TEXT,
    file_hash_md5 VARCHAR(32),
    file_hash_sha256 VARCHAR(64),
    process_context JSONB,
    user_context JSONB,
    network_context JSONB,
    raw_payload JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_events_host_id ON events(host_id);
CREATE INDEX idx_events_timestamp ON events(timestamp);
CREATE INDEX idx_events_source_system ON events(source_system);
CREATE INDEX idx_events_event_type ON events(event_type);
CREATE INDEX idx_events_severity ON events(severity);
CREATE INDEX idx_events_threat_name ON events(threat_name);
CREATE INDEX idx_events_file_hash_sha256 ON events(file_hash_sha256);

-- =====================================================
-- Table: host_mapping
-- Description: Maps host identifiers across AV systems
-- =====================================================
CREATE TABLE host_mapping (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    unified_host_id UUID NOT NULL REFERENCES hosts(id) ON DELETE CASCADE,
    bitdefender_computer_id VARCHAR(24),
    defender_hostname VARCHAR(255),
    defender_host_id VARCHAR(255),
    mapping_type VARCHAR(50) NOT NULL DEFAULT 'automatic',
    confidence VARCHAR(20) DEFAULT 'medium',
    first_mapped TIMESTAMP NOT NULL DEFAULT NOW(),
    last_verified TIMESTAMP NOT NULL DEFAULT NOW(),
    notes TEXT
);

CREATE INDEX idx_host_mapping_unified_id ON host_mapping(unified_host_id);
CREATE INDEX idx_host_mapping_bd_computer_id ON host_mapping(bitdefender_computer_id);
CREATE INDEX idx_host_mapping_defender_hostname ON host_mapping(defender_hostname);

-- Constraints to prevent duplicate mappings
CREATE UNIQUE INDEX idx_host_mapping_unique_bd ON host_mapping(bitdefender_computer_id) 
    WHERE bitdefender_computer_id IS NOT NULL;
CREATE UNIQUE INDEX idx_host_mapping_unique_hostname ON host_mapping(defender_hostname) 
    WHERE defender_hostname IS NOT NULL;

-- =====================================================
-- Table: event_groups
-- Description: Groups hosts for reporting (replaces original GroupName concept)
-- =====================================================
CREATE TABLE event_groups (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    group_type VARCHAR(50),
    parent_group_id UUID REFERENCES event_groups(id) ON DELETE SET NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_event_groups_name ON event_groups(name);
CREATE INDEX idx_event_groups_parent ON event_groups(parent_group_id);

-- =====================================================
-- Table: host_group_membership
-- Description: Many-to-many relationship between hosts and groups
-- =====================================================
CREATE TABLE host_group_membership (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    host_id UUID NOT NULL REFERENCES hosts(id) ON DELETE CASCADE,
    group_id UUID NOT NULL REFERENCES event_groups(id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE(host_id, group_id)
);

CREATE INDEX idx_host_group_membership_host ON host_group_membership(host_id);
CREATE INDEX idx_host_group_membership_group ON host_group_membership(group_id);

-- =====================================================
-- TimescaleDB optimization (if extension available)
-- =====================================================
-- Uncomment when TimescaleDB is installed:
-- SELECT create_hypertable('events', 'timestamp', chunk_time_interval => INTERVAL '1 day');
-- 
-- -- Continuous aggregate for daily counts
-- CREATE MATERIALIZED VIEW events_daily_counts
-- WITH (timescaledb.continuous) AS
-- SELECT
--     time_bucket('1 day', timestamp) AS day,
--     host_id,
--     source_system,
--     event_type,
--     COUNT(*) as count
-- FROM events
-- GROUP BY day, host_id, source_system, event_type
-- WITH NO DATA;
--
-- -- Retention policy: 1 year
-- SELECT add_retention_policy('events', INTERVAL '1 year');

-- =====================================================
-- Seed data: Default event groups
-- =====================================================
INSERT INTO event_groups (name, description, group_type) VALUES
    ('All Hosts', 'Default group for all hosts', 'default'),
    ('High Priority', 'Critical systems', 'priority'),
    ('Workstations', 'User workstations', 'category'),
    ('Servers', 'Server infrastructure', 'category');

-- =====================================================
-- Comments
-- =====================================================
COMMENT ON TABLE hosts IS 'Canonical host identity registry';
COMMENT ON TABLE events IS 'Unified event table - all AV detections and security events';
COMMENT ON TABLE host_mapping IS 'Maps host identifiers across AV systems';
COMMENT ON TABLE event_groups IS 'Groups hosts for reporting';
COMMENT ON TABLE host_group_membership IS 'Many-to-many relationship between hosts and groups';
