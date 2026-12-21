import React, { useEffect, useRef } from 'react';
import * as d3 from 'd3';

interface SecurityEvent {
  id: string;
  timestamp: string;
  source_system: string;
  event_type: string;
  severity: string;
  threat_name?: string;
}

interface NetworkGraphProps {
  events: SecurityEvent[];
  width?: number;
  height?: number;
}

const NetworkGraph: React.FC<NetworkGraphProps> = ({ 
  events, 
  width = 800, 
  height = 600 
}) => {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!svgRef.current || events.length === 0) return;

    // Clear previous content
    d3.select(svgRef.current).selectAll("*").remove();

    const svg = d3.select(svgRef.current)
      .attr("width", width)
      .attr("height", height);

    // Create force simulation
    const simulation = d3.forceSimulation<any>()
      .force("link", d3.forceLink<any, any>().id((d: any) => d.id).distance(100))
      .force("charge", d3.forceManyBody().strength(-300))
      .force("center", d3.forceCenter(width / 2, height / 2));

    // Process data for network graph
    const nodes = processEventDataForNetwork(events);
    const links = generateLinksFromEvents(events);

    // Create links
    const link = svg.append("g")
      .attr("class", "links")
      .selectAll("line")
      .data(links)
      .enter().append("line")
      .attr("stroke-width", (d: any) => Math.sqrt(d.value))
      .attr("stroke", "#999")
      .attr("stroke-opacity", 0.6);

    // Create nodes
    const node = svg.append("g")
      .attr("class", "nodes")
      .selectAll("circle")
      .data(nodes)
      .enter().append("circle")
      .attr("r", (d: any) => d.size)
      .attr("fill", (d: any) => getColorForSeverity(d.severity))
      .attr("stroke", "#fff")
      .attr("stroke-width", 1.5)
      .call(d3.drag<SVGCircleElement, any>()
        .on("start", dragstarted)
        .on("drag", dragged)
        .on("end", dragended));

    // Add labels
    const text = svg.append("g")
      .attr("class", "labels")
      .selectAll("text")
      .data(nodes)
      .enter().append("text")
      .text((d: any) => d.label)
      .attr("font-size", 10)
      .attr("dx", 12)
      .attr("dy", 4);

    // Update simulation
    simulation
      .nodes(nodes)
      .on("tick", ticked);

    simulation.force("link", d3.forceLink(links).id((d: any) => d.id));

    function ticked() {
      link
        .attr("x1", (d: any) => d.source.x)
        .attr("y1", (d: any) => d.source.y)
        .attr("x2", (d: any) => d.target.x)
        .attr("y2", (d: any) => d.target.y);

      node
        .attr("cx", (d: any) => d.x)
        .attr("cy", (d: any) => d.y);

      text
        .attr("x", (d: any) => d.x)
        .attr("y", (d: any) => d.y);
    }

    function dragstarted(event: any, d: any) {
      if (!event.active) simulation.alphaTarget(0.3).restart();
      d.fx = d.x;
      d.fy = d.y;
    }

    function dragged(event: any, d: any) {
      d.fx = event.x;
      d.fy = event.y;
    }

    function dragended(event: any, d: any) {
      if (!event.active) simulation.alphaTarget(0);
      d.fx = null;
      d.fy = null;
    }

  }, [events, width, height]);

  return (
    <svg ref={svgRef} className="network-graph"></svg>
  );
};

// Helper functions
function processEventDataForNetwork(events: SecurityEvent[]) {
  const nodeMap = new Map<string, any>();
  
  events.forEach(event => {
    // Create nodes for hosts and event types
    const hostNode = `host_${event.id}`;
    const eventNode = `event_${event.event_type}`;
    
    if (!nodeMap.has(hostNode)) {
      nodeMap.set(hostNode, {
        id: hostNode,
        label: `Host ${event.id.substring(0, 8)}`,
        type: 'host',
        size: 8,
        severity: event.severity
      });
    }
    
    if (!nodeMap.has(eventNode)) {
      nodeMap.set(eventNode, {
        id: eventNode,
        label: event.event_type,
        type: 'event',
        size: 6,
        severity: event.severity
      });
    }
  });
  
  return Array.from(nodeMap.values());
}

function generateLinksFromEvents(events: SecurityEvent[]) {
  const links: Array<{source: string, target: string, value: number}> = [];
  const eventCounts = new Map<string, number>();
  
  events.forEach(event => {
    const linkId = `${event.id}_${event.event_type}`;
    eventCounts.set(linkId, (eventCounts.get(linkId) || 0) + 1);
  });
  
  Array.from(eventCounts.entries()).forEach(([linkId, count]) => {
    const [hostPart, eventPart] = linkId.split('_');
    links.push({
      source: `host_${hostPart}`,
      target: `event_${eventPart}`,
      value: count
    });
  });
  
  return links;
}

function getColorForSeverity(severity: string): string {
  const severityColors: { [key: string]: string } = {
    'low': '#4CAF50',
    'medium': '#FF9800', 
    'high': '#F44336',
    'critical': '#9C27B0'
  };
  
  return severityColors[severity] || '#2196F3';
}

export default NetworkGraph;