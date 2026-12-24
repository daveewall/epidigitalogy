// =============================================================================
// EpiDigitalogy Modern - legacy "Digital Disease Tracking Chart" visuals
// Faithful re-implementation of the legacy D3 v3 charts (js/chart.js,
// js/graphs.js) on D3 v7. Visual output matches the old app:
//   - BarChart          -> "Alert Count by Client Group" / "Alert Count by Day"
//                          (legacy graphs.js: 70px tall, band scale,
//                           barWidth = width / n, bar:hover turns brown)
//   - TimeSeriesChart   -> main #chart: time axis on top, one row per host,
//                          event blocks (3x12px), zoom/pan x-only
//                          (legacy chart.js plot(), blockHeight=12,
//                           blockWidth=3, scaleExtent [1,10])
//   - DetailChart       -> drill-down #chartDetails: one row per feed,
//                          taller blocks (3x30), scaleExtent [1,50]
//                          (legacy chart.js plotDetails())
// =============================================================================

import React, { useEffect, useRef, useMemo } from 'react';
import * as d3 from 'd3';

export interface EventRow {
  id: string;
  host_id: string;
  timestamp: string;
  source_system: string;
  event_type: string;
  severity?: string;
  threat_name?: string;
  action_taken?: string;
  file_path?: string;
  created_at?: string;
}

// -----------------------------------------------------------------------------
// Shared helpers
// -----------------------------------------------------------------------------

// Legacy feed classes (epi.css): F/Firewall blocked, f/Firewall logged,
// I/IPS alert, D/Download, V/AV threat (not cleaned), v/AV cleaned,
// U/definition update, C/User Control. The new API has no feed letters, so
// event_type + action_taken + severity are mapped onto the same palette.
export function eventClass(e: EventRow): string {
  const t = (e.event_type || '').toLowerCase();
  const action = (e.action_taken || '').toLowerCase();
  if (t.includes('firewall') || t.includes('connection')) return 'f';
  if (t.includes('ips') || t.includes('intrusion') || t.includes('attack')) return 'i';
  if (t.includes('download') || t.includes('web') || t.includes('url')) return 'd';
  if (t.includes('update') || t.includes('definition')) return 'u';
  if (t.includes('control') || t.includes('policy') || t.includes('usb')) return 'c';
  if (t.includes('malware') || t.includes('threat') || t.includes('virus') || t.includes('av')) {
    return action.includes('clean') || action.includes('quarantin') || action.includes('deleted') || action.includes('removed')
      ? 'v'
      : 'V';
  }
  return 'x';
}

const sevNum = (s?: string): number =>
  ({ critical: 4, high: 3, medium: 2, low: 1 } as Record<string, number>)[(s || '').toLowerCase()] ?? 0;

export function severityRank(e: EventRow): number {
  return sevNum(e.severity);
}

// Legacy tick format '%_m/%e' -> e.g. 12/22
const legacyTickFormat = d3.timeFormat('%-m/%-e');

interface TipBox {
  show(html: string, event: MouseEvent): void;
  hide(): void;
}

function useTip(): TipBox {
  const tipRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    const el = document.createElement('div');
    el.className = 'd3-tip';
    el.style.opacity = '0';
    document.body.appendChild(el);
    tipRef.current = el;
    return () => {
      if (tipRef.current && tipRef.current.parentNode) {
        tipRef.current.parentNode.removeChild(tipRef.current);
      }
      tipRef.current = null;
    };
  }, []);
  return useMemo(() => ({
    show(html: string, event: MouseEvent) {
      const el = tipRef.current;
      if (!el) return;
      el.innerHTML = html;
      el.style.opacity = '1';
      el.style.left = `${event.pageX + 12}px`;
      el.style.top = `${event.pageY - 10}px`;
    },
    hide() {
      if (tipRef.current) tipRef.current.style.opacity = '0';
    },
  }), []);
}

// =============================================================================
// BarChart - legacy updateAlertCountByGroup() / updateAlertCountByDate()
// =============================================================================

export interface BarDatum {
  label: string;
  total: number;
}

interface BarChartProps {
  data: BarDatum[];
  height?: number;
  onBarClick?: (label: string) => void;
  tipHtml?: (d: BarDatum) => string;
}

export const BarChart: React.FC<BarChartProps> = ({ data, height = 70, onBarClick, tipHtml }) => {
  const ref = useRef<SVGSVGElement>(null);
  const tip = useTip();

  useEffect(() => {
    const svgEl = ref.current;
    if (!svgEl) return;
    const container = svgEl.parentElement as HTMLElement;
    const width = container?.clientWidth || 400;

    const svg = d3.select(svgEl).attr('width', width).attr('height', height);
    svg.selectAll('*').remove();
    if (!data.length) return;

    const y = d3.scaleLinear().domain([0, Math.max(1, d3.max(data, (d) => d.total) || 0)]).range([height, 0]);

    // Legacy barWidth = width / n, clamped for the date chart (<=5px)
    let barWidth = width / data.length;
    if (barWidth > 5) barWidth = 5;

    const g = svg.append('g').attr('transform', 'translate(0,0)');

    g.selectAll('rect.bar')
      .data(data)
      .enter()
      .append('rect')
      .attr('class', 'bar')
      .attr('x', (_d, i) => i * barWidth)
      .attr('width', Math.max(1, barWidth - 1))
      .attr('y', (d) => y(d.total))
      .attr('height', (d) => height - y(d.total))
      .on('mouseover', function (event: MouseEvent, d) {
        d3.select(this).classed('hover', true);
        tip.show(tipHtml ? tipHtml(d) : `${d.label}: ${d.total}`, event);
      })
      .on('mouseout', function () {
        d3.select(this).classed('hover', false);
        tip.hide();
      })
      .on('click', (_event, d) => onBarClick?.(d.label));

    // Subtle axis baseline like the legacy widget
    svg.append('line')
      .attr('x1', 0).attr('x2', width)
      .attr('y1', height - 0.5).attr('y2', height - 0.5)
      .attr('stroke', '#000').attr('shape-rendering', 'crispEdges');
  }, [data, height, onBarClick, tipHtml, tip]);

  return <svg ref={ref} className="bar-chart" />;
};

// =============================================================================
// TimeSeriesChart - legacy plot() (main epi chart)
// =============================================================================

export interface HostRow {
  id: string;
  label: string;
  events: EventRow[];
}

interface TimeSeriesChartProps {
  hosts: HostRow[];
  height?: number;
  onBlockClick?: (e: EventRow) => void;
  margin?: { top: number; right: number; bottom: number; left: number };
}

export const TimeSeriesChart: React.FC<TimeSeriesChartProps> = ({
  hosts,
  height,
  onBlockClick,
  margin = { top: 40, right: 40, bottom: 40, left: 110 },
}) => {
  const ref = useRef<SVGSVGElement>(null);
  const tip = useTip();

  useEffect(() => {
    const svgEl = ref.current;
    if (!svgEl) return;
    const container = svgEl.parentElement as HTMLElement;
    const width = container?.clientWidth || 900;

    const hostHeight = 14; // blockHeight(12) + 2 gap, matching legacy
    const xAxisHeight = 75;
    const totalHeight = height ?? hosts.length * hostHeight + xAxisHeight;
    const innerW = width - margin.left - margin.right;
    const innerH = totalHeight - margin.top - margin.bottom;

    const allTimes = hosts.flatMap((h) => h.events.map((e) => new Date(e.timestamp).getTime()));
    const minT = allTimes.length ? d3.min(allTimes)! : Date.now();
    const maxT = allTimes.length ? d3.max(allTimes)! : Date.now();
    const pad = Math.max((maxT - minT) * 0.02, 60_000);

    const x = d3.scaleTime().domain([new Date(minT - pad), new Date(maxT + pad)]).range([0, innerW]);

    // Legacy: ordinal y-scale, hosts reversed so first host is on top
    const hostIds = hosts.map((h) => h.id).reverse();
    const y = d3.scaleBand<string>().domain(hostIds).range([innerH, 0]);

    const intervalDays = (maxT - minT) / 86_400_000;
    const xAxis = d3.axisTop(x)
      .ticks(intervalDays <= 14 ? d3.timeDay.every(1) : Math.ceil(intervalDays / 14))
      .tickFormat(legacyTickFormat as any)
      .tickSize(4)
      .tickPadding(2);

    const svg = d3.select(svgEl)
      .attr('class', 'chart')
      .attr('width', width)
      .attr('height', totalHeight);
    svg.selectAll('*').remove();

    const g = svg.append('g').attr('transform', `translate(${margin.left},${margin.top})`);

    // Persistent gridline layer (inserted first so it sits behind the blocks)
    const gridG = g.append('g').attr('class', 'gridlines');

    // Zoom: x-only, blocks keep constant width (legacy behaviour).
    // Attached to the <svg> so wheel events fire anywhere over the chart
    // (a <g> only receives events over its own painted area).
    const blockWidth = 3;
    const zoom = d3.zoom<SVGSVGElement, unknown>()
      .scaleExtent([1, 10])
      .translateExtent([[0, 0], [innerW, innerH]])
      .extent([[0, 0], [innerW, innerH]])
      .filter((event: any) => !event.button)
      .on('zoom', (event) => {
        const t = event.transform;
        g.select('g.x.axis').call(xAxis.scale(t.rescaleX(x)) as any);
        g.selectAll<SVGRectElement, EventRow>('rect.epi-block')
          .attr('transform', `translate(${t.x},0)scale(${t.k},1)`)
          .attr('width', blockWidth / t.k);
        const ticks = t.rescaleX(x).ticks(10);
        gridG.selectAll('line')
          .data(ticks)
          .join('line')
          .attr('class', 'gridline')
          .attr('x1', (d) => t.rescaleX(x)(d))
          .attr('x2', (d) => t.rescaleX(x)(d))
          .attr('y1', 0)
          .attr('y2', innerH);
      });

    svg.call(zoom as any);
    svg.on('dblclick.zoom', null);

    // Gridlines + event blocks
    const plot = g.append('g').attr('class', 'epiinfo');

    plot.selectAll('rect.epi-block')
      .data(hosts.flatMap((h) => h.events))
      .enter()
      .append('rect')
      .attr('class', (d) => `epi-block ${eventClass(d)}`)
      .attr('width', blockWidth)
      .attr('height', 12)
      .attr('x', (d) => x(new Date(d.timestamp)))
      .attr('y', (d) => (y(d.host_id) ?? 0))
      .style('cursor', 'pointer')
      .on('mouseover', function (event: MouseEvent, d) {
        d3.select(this).classed('hover', true);
        const host = hosts.find((h) => h.id === d.host_id);
        tip.show(
          `<span class="tip-host">${host?.label ?? d.host_id}</span><br/>` +
          `${new Date(d.timestamp).toLocaleString()}<br/>` +
          `Type: ${d.event_type}${d.severity ? ` — Severity: ${d.severity}` : ''}` +
          `${d.threat_name ? `<br/>Threat: ${d.threat_name}` : ''}`,
          event,
        );
      })
      .on('mouseout', function () {
        d3.select(this).classed('hover', false);
        tip.hide();
      })
      .on('click', (_event, d) => onBlockClick?.(d));

    // Axes
    g.append('g').attr('class', 'x axis').call(xAxis);
    g.append('g')
      .attr('class', 'y axis')
      .call(
        d3.axisLeft(y)
          .tickFormat((id) => {
            const h = hosts.find((hh) => hh.id === id);
            return (h?.label || String(id)).replace(/^.*[\\/]/, '');
          })
          .tickSize(6)
          .tickPadding(2) as any,
      );
  }, [hosts, height, onBlockClick, margin, tip]);

  return <svg ref={ref} className="epi-chart" />;
};

// =============================================================================
// DetailChart - legacy plotDetails() (drill-down, one row per feed/type)
// =============================================================================

export interface FeedRow {
  name: string;
  events: EventRow[];
}

interface DetailChartProps {
  feeds: FeedRow[];
  onBlockClick?: (e: EventRow) => void;
}

export const DetailChart: React.FC<DetailChartProps> = ({ feeds, onBlockClick }) => {
  const ref = useRef<SVGSVGElement>(null);
  const tip = useTip();

  useEffect(() => {
    const svgEl = ref.current;
    if (!svgEl) return;
    const container = svgEl.parentElement as HTMLElement;
    const width = container?.clientWidth || 800;

    const rowHeight = 30;
    const margin = { top: 40, right: 40, bottom: 40, left: 120 };
    const innerW = width - margin.left - margin.right;
    const innerH = feeds.length * rowHeight + 50 - margin.top - margin.bottom;

    const allTimes = feeds.flatMap((f) => f.events.map((e) => new Date(e.timestamp).getTime()));
    const minT = allTimes.length ? d3.min(allTimes)! : Date.now();
    const maxT = allTimes.length ? d3.max(allTimes)! : Date.now();
    const pad = Math.max((maxT - minT) * 0.02, 60_000);

    const x = d3.scaleTime().domain([new Date(minT - pad), new Date(maxT + pad)]).range([0, innerW]);
    const feedNames = feeds.map((f) => f.name);
    const y = d3.scaleBand<string>().domain(feedNames).range([0, innerH]);

    const intervalDays = (maxT - minT) / 86_400_000;
    const xAxis = d3.axisTop(x)
      .ticks(intervalDays <= 14 ? d3.timeDay.every(1) : Math.ceil(intervalDays / 14))
      .tickFormat(legacyTickFormat as any)
      .tickSize(5)
      .tickPadding(8);

    const svg = d3.select(svgEl).attr('class', 'chart').attr('width', width).attr('height', innerH + margin.top + margin.bottom);
    svg.selectAll('*').remove();

    const g = svg.append('g').attr('transform', `translate(${margin.left},${margin.top})`);
    const gridG = g.append('g').attr('class', 'gridlines');

    const blockWidth = 3;
    const zoom = d3.zoom<SVGSVGElement, unknown>()
      .scaleExtent([1, 50])
      .translateExtent([[0, 0], [innerW, innerH]])
      .extent([[0, 0], [innerW, innerH]])
      .filter((event: any) => !event.button)
      .on('zoom', (event) => {
        const t = event.transform;
        g.select('g.x.axis').call(xAxis.scale(t.rescaleX(x)) as any);
        g.selectAll<SVGRectElement, EventRow>('rect.detail-block')
          .attr('transform', `translate(${t.x},0)scale(${t.k},1)`)
          .attr('width', blockWidth / t.k);
        const ticks = t.rescaleX(x).ticks(10);
        gridG.selectAll('line')
          .data(ticks)
          .join('line')
          .attr('class', 'gridline')
          .attr('x1', (d) => t.rescaleX(x)(d))
          .attr('x2', (d) => t.rescaleX(x)(d))
          .attr('y1', 0)
          .attr('y2', innerH);
      });

    svg.call(zoom as any);
    svg.on('dblclick.zoom', null);

    const plot = g.append('g').attr('class', 'epiDetails');

    plot.selectAll('rect.detail-block')
      .data(feeds.flatMap((f) => f.events))
      .enter()
      .append('rect')
      .attr('class', (d) => `detail-block ${eventClass(d)}`)
      .attr('width', blockWidth)
      .attr('height', rowHeight)
      .attr('x', (d) => x(new Date(d.timestamp)))
      .attr('y', (d) => {
        const feed = feeds.find((f) => f.events.some((e) => e.id === d.id));
        return feed ? y(feed.name) ?? 0 : 0;
      })
      .style('cursor', 'pointer')
      .on('mouseover', function (event: MouseEvent, d) {
        d3.select(this).classed('hover', true);
        tip.show(
          `${new Date(d.timestamp).toLocaleString()}<br/>` +
          `Type: ${d.event_type}${d.severity ? ` — Severity: ${d.severity}` : ''}` +
          `${d.threat_name ? `<br/>Threat: ${d.threat_name}` : ''}` +
          `${d.action_taken ? `<br/>Action: ${d.action_taken}` : ''}` +
          `${d.file_path ? `<br/>File: ${d.file_path}` : ''}`,
          event,
        );
      })
      .on('mouseout', function () {
        d3.select(this).classed('hover', false);
        tip.hide();
      })
      .on('click', (_event, d) => onBlockClick?.(d));

    g.append('g').attr('class', 'x axis').call(xAxis);
    g.append('g').attr('class', 'y axis').call(d3.axisLeft(y).tickSize(6).tickPadding(4) as any);
  }, [feeds, onBlockClick, tip]);

  return <svg ref={ref} className="epi-chart" />;
};