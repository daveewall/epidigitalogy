# Acceptance criteria

The definition of "done" for the UI. `make verify` checks the **(auto)** items
with Playwright; the **(manual)** items are checked by looking at the
screenshots in `artifacts/screenshots/`. A change is only ready to commit when
`make verify` passes **and** every item below holds.

Dave owns this file: edit it to steer the work. When you add an item, give it
the next free ID. An agent may *propose* new items in its report, but must not
delete or weaken one to get a pass.

Test data comes from `e2e/fixtures/seed.sql`: 5 hosts, 12 events (6 Microsoft
Defender, 6 Bitdefender; 2 critical, 4 high, 3 medium, 3 low), plus the 4
default groups from the migration.

## Every screen

- **A0 (auto)** Every screen (`/login`, `/`, `/events`, `/hosts`, `/groups`) loads with
  no uncaught JavaScript errors, no console errors, no failed or 4xx/5xx API
  requests, and no red dev-server error overlay.
- **M1 (manual)** Nothing overlaps, is cut off or overflows at 1440x900: labels,
  axis ticks and table cells are fully readable.
- **M2 (manual)** No placeholder text left on screen ("Loading...", "TODO", "undefined",
  "NaN", "Invalid Date", raw JSON).

## Login

- **A1 (auto)** `/login` shows username and password fields. Wrong password shows
  "Invalid username or password". `admin` / `admin` signs in, stores a token and
  lands on the dashboard.

## Dashboard (`/`)

- **A2 (auto)** Heading "Security Monitoring Dashboard". "Total Events" shows 12 and
  "Data Sources" shows 2. Two charts render (by severity, by source). Both
  Microsoft Defender and Bitdefender appear.
- **M3 (manual)** The charts are readable and make sense for the data: categories
  (severity, source) are not drawn as a line between unrelated points, and the
  axis labels are not truncated.

## Events (`/events`)

- **A3 (auto)** Heading "Security Events". The table lists all 12 events with
  timestamp, source, type, severity, threat name and file path; both sources
  appear; no "Invalid Date". Filter Source = Bitdefender shows 6 rows, all
  Bitdefender. Filter Severity = Critical shows 2 rows.
- **M4 (manual)** Severity is visually distinct (colour badge) and newest events are
  at the top.

## Hosts (`/hosts`)

- **A4 (auto)** Heading "Managed Hosts". The table lists all 5 hosts with hostname,
  Bitdefender ID, FQDN, IP, first/last seen and status. Searching "DESKTOP"
  leaves 2 rows.

## Groups (`/groups`)

- **A5 (auto)** Heading "Event Groups". Lists All Hosts, High Priority, Workstations
  and Servers.

## Proposed (Dave to confirm or delete)

- **P1 (manual)** A navigation menu on every screen links to Dashboard, Events,
  Hosts and Groups (today the only way between screens is typing the URL).
- **P2 (manual)** The network graph component (`NetworkGraph.tsx`) is shown
  somewhere, e.g. on the dashboard (today it is never rendered).
