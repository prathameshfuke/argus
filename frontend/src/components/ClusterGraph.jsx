import React, { useEffect, useRef } from 'react';
import CytoscapeComponent from 'react-cytoscapejs';

const styleSheet = [
  {
    selector: 'node[type = "account"]',
    style: {
      'background-color': '#FCFBF8',
      'border-color': '#2E6E5B',
      'border-width': 2.5,
      'label': 'data(label)',
      'color': '#173046',
      'font-family': 'DM Mono, monospace',
      'font-size': '10px',
      'text-valign': 'center',
      'text-halign': 'center',
      'width': 30,
      'height': 30,
    },
  },
  {
    selector: 'node[type = "identifier"]',
    style: {
      'shape': 'round-rectangle',
      'background-color': '#E9AE3A',
      'border-color': '#173046',
      'border-width': 1.5,
      'label': 'data(label)',
      'color': '#173046',
      'font-family': 'DM Mono, monospace',
      'font-size': '9px',
      'font-weight': 'bold',
      'text-valign': 'center',
      'text-halign': 'center',
      'width': 34,
      'height': 22,
    },
  },
  {
    selector: 'edge',
    style: {
      'width': 2,
      'line-color': '#BC493D',
      'curve-style': 'bezier',
      'line-style': 'solid',
      'opacity': 0.7,
    },
  },
];

export default function ClusterGraph({ elements, communityId, nodeCount, edgeCount }) {
  const cyRef = useRef(null);

  useEffect(() => {
    if (cyRef.current) {
      const cy = cyRef.current;
      cy.layout({
        name: 'cose',
        animate: false,
        padding: 30,
        nodeRepulsion: () => 8000,
        idealEdgeLength: () => 50,
      }).run();
      cy.fit();
    }
  }, [elements]);

  return (
    <div
      className="graph-container"
      role="region"
      aria-label={`Interactive network graph specimen for community #${communityId} with ${nodeCount || 0} account nodes and ${edgeCount || 0} evidence edges`}
    >
      <CytoscapeComponent
        elements={elements}
        style={{ width: '100%', height: '100%' }}
        stylesheet={styleSheet}
        cy={(cy) => {
          cyRef.current = cy;
        }}
      />

      <div className="graph-legend">
        <div className="legend-item">
          <span className="legend-swatch" style={{ background: '#FCFBF8', border: '2px solid #2E6E5B' }}></span>
          <span>Account Node</span>
        </div>
        <div className="legend-item">
          <span className="legend-swatch square" style={{ background: '#E9AE3A' }}></span>
          <span>Shared Identifier Hub</span>
        </div>
        <div className="legend-item">
          <span className="legend-swatch" style={{ background: '#BC493D', height: '2px', borderRadius: '0' }}></span>
          <span>Evidentiary Link</span>
        </div>
        <div style={{ marginTop: '4px', opacity: 0.6, fontSize: '9px' }}>
          SPECIMEN #{communityId} • {nodeCount || 0} ACCOUNTS
        </div>
      </div>
    </div>
  );
}
