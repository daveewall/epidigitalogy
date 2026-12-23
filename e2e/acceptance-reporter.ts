/**
 * Writes artifacts/acceptance.md + acceptance.json: one row per ACCEPTANCE.md
 * item, keyed by the "[A1]"-style prefix in each test title.
 */
import type { Reporter, TestCase, TestResult, FullResult } from '@playwright/test/reporter';
import * as fs from 'fs';
import * as path from 'path';

type Row = { id: string; title: string; status: string; error?: string; screenshots: string[] };

class AcceptanceReporter implements Reporter {
  private rows = new Map<string, Row>();
  constructor(private opts: { outputDir: string }) {}

  onTestEnd(test: TestCase, result: TestResult) {
    const m = test.title.match(/^\[(A\d+)\]\s*(.*)$/);
    if (!m) return;
    const [, id, title] = m;
    const shots = fs.existsSync(path.join(this.opts.outputDir, 'screenshots'))
      ? fs.readdirSync(path.join(this.opts.outputDir, 'screenshots')).filter((f) => f.startsWith(id + '-'))
      : [];
    const firstError = result.errors[0]?.message?.split('\n').find((l) => l.trim()) ?? '';
    this.rows.set(id, {
      id,
      title,
      status: result.status,
      error: firstError.replace(/\u001b\[[0-9;]*m/g, '').slice(0, 200),
      screenshots: shots.sort(),
    });
  }

  onEnd(_: FullResult) {
    const rows = [...this.rows.values()].sort((a, b) => Number(a.id.slice(1)) - Number(b.id.slice(1)));
    const md = [
      '## Automated acceptance checks',
      '',
      '| ID | Check | Result | Screenshots | First error |',
      '|---|---|---|---|---|',
      ...rows.map(
        (r) =>
          `| ${r.id} | ${r.title} | ${r.status === 'passed' ? 'PASS' : '**' + r.status.toUpperCase() + '**'} | ` +
          `${r.screenshots.map((s) => `screenshots/${s}`).join('<br>') || '-'} | ${(r.error || '').replace(/\|/g, '\\|')} |`,
      ),
      '',
      'Items marked (manual) in ACCEPTANCE.md are not covered here: check them by looking at the screenshots.',
    ].join('\n');
    fs.mkdirSync(this.opts.outputDir, { recursive: true });
    fs.writeFileSync(path.join(this.opts.outputDir, 'acceptance.md'), md + '\n');
    fs.writeFileSync(path.join(this.opts.outputDir, 'acceptance.json'), JSON.stringify(rows, null, 2));
  }
}

export default AcceptanceReporter;
