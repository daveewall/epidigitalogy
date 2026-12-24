// Values that come from e2e/fixtures/seed.sql and the migration's default groups.
// Keep in sync with those files.
export const SEED = {
  totalEvents: 12,
  defenderEvents: 6,
  bitdefenderEvents: 6,
  criticalEvents: 2,
  sources: 2,
  hosts: 5,
  hostsMatchingDesktop: 2, // DESKTOP-ACCT01, DESKTOP-HR02
  sampleHostname: 'DESKTOP-ACCT01',
  sampleBitdefenderId: '5f3a9c1e2b7d4a0011223344',
  defaultGroups: ['All Hosts', 'High Priority', 'Workstations', 'Servers'],
};

export const ADMIN = { username: 'admin', password: 'admin' };

// Every screen the app routes to (frontend/src/App.tsx).
export const SCREENS = [
  { name: 'login', path: '/login' },
  { name: 'dashboard', path: '/' },
  { name: 'events', path: '/events' },
  { name: 'hosts', path: '/hosts' },
  { name: 'groups', path: '/groups' },
];
