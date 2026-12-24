-- Fixed test data for `make verify`. Loaded after backend/migrations/*.sql.
-- The Playwright checks and ACCEPTANCE.md refer to these exact values,
-- so if you change them, update e2e/tests/expected.ts too.
--
-- 5 hosts, 12 events: 6 Microsoft Defender + 6 Bitdefender.
-- Severities: critical 2, high 4, medium 3, low 3.

INSERT INTO hosts (id, bitdefender_computer_id, defender_hostname, fqdn, ip_address, agent_status, first_seen, last_seen) VALUES
  ('11111111-0000-0000-0000-000000000001', NULL,                       'DESKTOP-ACCT01', 'desktop-acct01.corp.example', '10.0.10.21', 'active',  '2026-12-01 08:00', '2026-12-20 17:45'),
  ('11111111-0000-0000-0000-000000000002', NULL,                       'DESKTOP-HR02',   'desktop-hr02.corp.example',   '10.0.10.34', 'active',  '2026-12-02 09:10', '2026-12-20 16:05'),
  ('11111111-0000-0000-0000-000000000003', '5f3a9c1e2b7d4a0011223344', NULL,             'bd-web01.corp.example',       '10.0.20.5',  'active',  '2026-11-28 12:00', '2026-12-20 18:30'),
  ('11111111-0000-0000-0000-000000000004', '5f3a9c1e2b7d4a0055667788', NULL,             'bd-db01.corp.example',        '10.0.20.6',  'offline', '2026-11-28 12:05', '2026-12-18 03:15'),
  ('11111111-0000-0000-0000-000000000005', '5f3a9c1e2b7d4a0099aabbcc', 'LAPTOP-EXEC05',  'laptop-exec05.corp.example',  '10.0.30.9',  'active',  '2026-12-05 07:30', '2026-12-20 19:00');

INSERT INTO events (host_id, timestamp, source_system, source_event_id, event_type, severity, threat_name, category, action_taken, file_path) VALUES
  -- Microsoft Defender
  ('11111111-0000-0000-0000-000000000001', '2026-12-20 17:40', 'microsoft_defender', '1116', 'malware_detected',    'critical', 'Ransom:Win32/Locky',      'Ransomware', 'Quarantined', 'C:\Users\jdoe\Downloads\invoice.exe'),
  ('11111111-0000-0000-0000-000000000001', '2026-12-20 17:41', 'microsoft_defender', '1117', 'malware_action',      'high',     'Ransom:Win32/Locky',      'Ransomware', 'Removed',     'C:\Users\jdoe\Downloads\invoice.exe'),
  ('11111111-0000-0000-0000-000000000002', '2026-12-20 15:12', 'microsoft_defender', '1116', 'malware_detected',    'medium',   'Adware:Win32/BroadCast',  'Adware',     'Quarantined', 'C:\Users\asmith\AppData\Local\Temp\setup.tmp'),
  ('11111111-0000-0000-0000-000000000002', '2026-12-19 11:03', 'microsoft_defender', '5001', 'protection_disabled', 'high',     NULL,                      'Tamper',     NULL,          NULL),
  ('11111111-0000-0000-0000-000000000005', '2026-12-20 18:55', 'microsoft_defender', '1116', 'malware_detected',    'low',      'PUA:Win32/Presenoker',    'PUA',        'Allowed',     'C:\Program Files\Toolbar\tb.dll'),
  ('11111111-0000-0000-0000-000000000005', '2026-12-18 09:20', 'microsoft_defender', '1006', 'scan_found_malware',  'medium',   'Trojan:Win32/Emotet',     'Trojan',     'Quarantined', 'C:\Users\exec\Documents\macro.docm'),
  -- Bitdefender GravityZone
  ('11111111-0000-0000-0000-000000000003', '2026-12-20 18:20', 'bitdefender',        'av-0001', 'av',          'critical', 'Trojan.Linux.Mirai',      'Malware',    'blocked',     '/var/www/uploads/x86'),
  ('11111111-0000-0000-0000-000000000003', '2026-12-20 18:21', 'bitdefender',        'fw-0002', 'fw',          'low',      NULL,                      'Firewall',   'blocked',     NULL),
  ('11111111-0000-0000-0000-000000000004', '2026-12-18 03:10', 'bitdefender',        'atc-003', 'atc',         'high',     'ATC.Suspicious.Behavior', 'Behavior',   'quarantined', '/usr/local/bin/backup.sh'),
  ('11111111-0000-0000-0000-000000000004', '2026-12-17 22:45', 'bitdefender',        'net-004', 'network',     'medium',   'Exploit.CVE-2024-6387',   'Network',    'blocked',     NULL),
  ('11111111-0000-0000-0000-000000000005', '2026-12-20 18:58', 'bitdefender',        'aph-005', 'antiphishing','low',      'Phishing.Site',           'Phishing',   'blocked',     NULL),
  ('11111111-0000-0000-0000-000000000005', '2026-12-19 14:30', 'bitdefender',        'ae-0006', 'antiexploit', 'high',     'Exploit.Office.Macro',    'Exploit',    'blocked',     'C:\Users\exec\Documents\macro.docm');
