import { useEffect, useRef, useState, useCallback } from 'react';
import { getDocuments } from '../services/api';
import * as d3Force from 'd3-force';

const COLORS = {
  text:  '#6366f1',
  image: '#2dd4bf',
  audio: '#f59e0b',
};

const GLOW = {
  text:  'rgba(99,102,241,0.3)',
  image: 'rgba(45,212,191,0.3)',
  audio: 'rgba(245,158,11,0.3)',
};

export default function GraphPage() {
  const canvasRef = useRef(null);
  const simRef = useRef(null);
  const nodesRef = useRef([]);
  const linksRef = useRef([]);
  const mouseRef = useRef({ x: 0, y: 0 });
  const hoverRef = useRef(null);
  const tooltipRef = useRef(null);
  const [tooltip, setTooltip] = useState(null);
  const [docs, setDocs] = useState([]);
  const rafRef = useRef(null);
  const transformRef = useRef({ x: 0, y: 0, k: 1 });

  // Load documents and build graph
  useEffect(() => {
    const load = async () => {
      try {
        const d = await getDocuments({ limit: 500 });
        setDocs(d);
        buildGraph(d);
      } catch { }
    };
    load();
    return () => { if (simRef.current) simRef.current.stop(); if (rafRef.current) cancelAnimationFrame(rafRef.current); };
  }, []);

  const buildGraph = useCallback((documents) => {
    if (!documents.length) return;

    const nodes = documents.map((doc, i) => ({
      id: doc.id,
      name: doc.file_name,
      modality: doc.modality,
      path: doc.file_path,
      size: doc.chunk_count || 1,
      status: doc.index_status,
      x: 0, y: 0,
      vx: 0, vy: 0,
    }));

    // Build edges: connect docs that share a folder or have similar names
    const links = [];
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j];
        const dirA = a.path.substring(0, a.path.lastIndexOf('\\') || a.path.lastIndexOf('/'));
        const dirB = b.path.substring(0, b.path.lastIndexOf('\\') || b.path.lastIndexOf('/'));

        if (dirA === dirB) {
          links.push({ source: a.id, target: b.id, strength: 0.3 });
        } else {
          // Weak connection between same modality
          if (a.modality === b.modality && Math.random() < 0.05) {
            links.push({ source: a.id, target: b.id, strength: 0.05 });
          }
        }
      }
    }

    nodesRef.current = nodes;
    linksRef.current = links;

    // Create simulation
    const sim = d3Force.forceSimulation(nodes)
      .force('charge', d3Force.forceManyBody().strength(-80).distanceMax(300))
      .force('center', d3Force.forceCenter(0, 0).strength(0.05))
      .force('link', d3Force.forceLink(links).id(d => d.id).distance(60).strength(d => d.strength))
      .force('collision', d3Force.forceCollide().radius(d => Math.sqrt(d.size) * 3 + 8))
      .alphaDecay(0.008)
      .velocityDecay(0.3);

    simRef.current = sim;
    startRender();
  }, []);

  const startRender = useCallback(() => {
    const render = () => {
      draw();
      rafRef.current = requestAnimationFrame(render);
    };
    rafRef.current = requestAnimationFrame(render);
  }, []);

  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;

    if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
      canvas.width = w * dpr;
      canvas.height = h * dpr;
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const t = transformRef.current;
    const cx = w / 2 + t.x;
    const cy = h / 2 + t.y;
    const k = t.k;

    const nodes = nodesRef.current;
    const links = linksRef.current;
    const mouse = mouseRef.current;

    // Apply mouse repulsion on hover
    if (mouse.x !== 0 && mouse.y !== 0) {
      const mx = (mouse.x - cx) / k;
      const my = (mouse.y - cy) / k;
      for (const node of nodes) {
        const dx = node.x - mx;
        const dy = node.y - my;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 100 && dist > 0) {
          const force = (100 - dist) * 0.008;
          node.vx += (dx / dist) * force;
          node.vy += (dy / dist) * force;
        }
      }
    }

    // Draw links
    ctx.lineWidth = 0.5;
    for (const link of links) {
      const s = link.source, tgt = link.target;
      if (!s.x || !tgt.x) continue;
      const sx = s.x * k + cx, sy = s.y * k + cy;
      const tx = tgt.x * k + cx, ty = tgt.y * k + cy;

      // Cull offscreen
      if (Math.max(sx, tx) < -20 || Math.min(sx, tx) > w + 20) continue;
      if (Math.max(sy, ty) < -20 || Math.min(sy, ty) > h + 20) continue;

      ctx.strokeStyle = `rgba(255,255,255,${0.04 * link.strength / 0.3})`;
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(tx, ty);
      ctx.stroke();
    }

    // Find hovered node
    let hoveredNode = null;
    const mx2 = (mouse.x - cx) / k;
    const my2 = (mouse.y - cy) / k;

    // Draw nodes
    for (const node of nodes) {
      const x = node.x * k + cx;
      const y = node.y * k + cy;

      if (x < -30 || x > w + 30 || y < -30 || y > h + 30) continue;

      const r = (Math.sqrt(node.size) * 2 + 4) * k;
      const color = COLORS[node.modality] || '#666';

      // Check hover
      const dmx = node.x - mx2;
      const dmy = node.y - my2;
      const isHovered = Math.sqrt(dmx * dmx + dmy * dmy) < r / k + 6;

      if (isHovered) hoveredNode = node;

      // Glow for hovered
      if (isHovered) {
        ctx.shadowColor = GLOW[node.modality] || 'rgba(255,255,255,0.2)';
        ctx.shadowBlur = 16;
      }

      ctx.fillStyle = color;
      ctx.globalAlpha = isHovered ? 1 : 0.6;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();

      ctx.shadowBlur = 0;
      ctx.globalAlpha = 1;

      // Label for hovered
      if (isHovered) {
        ctx.fillStyle = '#d4d7e0';
        ctx.font = `${11 * k}px Inter, sans-serif`;
        ctx.textAlign = 'center';
        ctx.fillText(node.name, x, y - r - 6);
      }
    }

    // Update tooltip state
    if (hoveredNode !== hoverRef.current) {
      hoverRef.current = hoveredNode;
      if (hoveredNode) {
        setTooltip({
          name: hoveredNode.name,
          modality: hoveredNode.modality,
          x: hoveredNode.x * k + cx + 12,
          y: hoveredNode.y * k + cy - 12,
        });
      } else {
        setTooltip(null);
      }
    }
  }, []);

  // Mouse tracking
  const handleMouseMove = useCallback((e) => {
    const rect = canvasRef.current?.getBoundingClientRect();
    if (rect) {
      mouseRef.current = { x: e.clientX - rect.left, y: e.clientY - rect.top };
    }
  }, []);

  const handleMouseLeave = useCallback(() => {
    mouseRef.current = { x: 0, y: 0 };
    hoverRef.current = null;
    setTooltip(null);
  }, []);

  // Zoom
  const handleWheel = useCallback((e) => {
    e.preventDefault();
    const t = transformRef.current;
    const factor = e.deltaY > 0 ? 0.92 : 1.08;
    t.k = Math.max(0.2, Math.min(4, t.k * factor));
  }, []);

  // Pan
  const dragRef = useRef(null);
  const handleMouseDown = useCallback((e) => {
    dragRef.current = { x: e.clientX - transformRef.current.x, y: e.clientY - transformRef.current.y };
  }, []);
  const handleMouseUp = useCallback(() => { dragRef.current = null; }, []);
  const handleDrag = useCallback((e) => {
    if (!dragRef.current) return;
    transformRef.current.x = e.clientX - dragRef.current.x;
    transformRef.current.y = e.clientY - dragRef.current.y;
  }, []);

  return (
    <div className="graph-page">
      <div className="page-header">
        <h2 className="page-header__title">Knowledge Graph</h2>
        <span style={{fontSize:11, color:'var(--text-muted)'}}>{docs.length} nodes</span>
      </div>

      <div className="graph-container">
        {docs.length === 0 ? (
          <div className="empty-state" style={{marginTop: 80}}>
            <div className="empty-state__icon">◎</div>
            <div className="empty-state__title">No documents to visualize</div>
            <div className="empty-state__desc">Index some files to see the knowledge graph</div>
          </div>
        ) : (
          <canvas
            ref={canvasRef}
            style={{width:'100%', height:'100%', cursor: tooltip ? 'pointer' : 'grab'}}
            onMouseMove={(e) => { handleMouseMove(e); handleDrag(e); }}
            onMouseLeave={handleMouseLeave}
            onWheel={handleWheel}
            onMouseDown={handleMouseDown}
            onMouseUp={handleMouseUp}
          />
        )}

        {docs.length > 0 && (
          <div className="graph-legend">
            <div className="graph-legend__item">
              <div className="graph-legend__dot" style={{background:COLORS.text}} />
              Text
            </div>
            <div className="graph-legend__item">
              <div className="graph-legend__dot" style={{background:COLORS.image}} />
              Images
            </div>
            <div className="graph-legend__item">
              <div className="graph-legend__dot" style={{background:COLORS.audio}} />
              Audio
            </div>
          </div>
        )}

        {tooltip && (
          <div className="graph-tooltip graph-tooltip--visible" style={{left:tooltip.x, top:tooltip.y}}>
            {tooltip.name}
          </div>
        )}
      </div>
    </div>
  );
}
