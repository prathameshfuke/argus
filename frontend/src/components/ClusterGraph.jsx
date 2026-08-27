import React, { useEffect, useRef, useState } from 'react';
import CytoscapeComponent from 'react-cytoscapejs';

const graphStyleSheet = [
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
      'width': 32,
      'height': 32,
      'transition-property': 'background-color, border-color, border-width, opacity, width, height',
      'transition-duration': '0.2s',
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
      'width': 38,
      'height': 22,
      'transition-property': 'background-color, border-color, border-width, opacity',
      'transition-duration': '0.2s',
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
      'transition-property': 'line-color, width, opacity',
      'transition-duration': '0.2s',
    },
  },
  {
    selector: '.highlighted-node',
    style: {
      'border-color': '#BC493D',
      'border-width': 4,
      'background-color': '#FFF3E0',
      'width': 38,
      'height': 38,
      'font-weight': 'bold',
      'z-index': 999,
      'opacity': 1.0,
    },
  },
  {
    selector: '.highlighted-hub',
    style: {
      'border-color': '#BC493D',
      'border-width': 3,
      'background-color': '#F39C12',
      'z-index': 999,
      'opacity': 1.0,
    },
  },
  {
    selector: '.highlighted-edge',
    style: {
      'line-color': '#BC493D',
      'width': 4,
      'opacity': 1.0,
      'z-index': 999,
    },
  },
  {
    selector: '.dimmed',
    style: {
      'opacity': 0.18,
    },
  },
];

export default function ClusterGraph({
  elements,
  communityId,
  nodeCount,
  edgeCount,
  focusedPair = null,
  onNodeClick = null,
}) {
  const cyRef = useRef(null);
  const [layoutName, setLayoutName] = useState('cose');
  const [isExpandedHeight, setIsExpandedHeight] = useState(false);
  const [selectedNodeInfo, setSelectedNodeInfo] = useState(null);

  // Apply layout whenever elements or layoutName changes
  useEffect(() => {
    if (cyRef.current) {
      const cy = cyRef.current;
      
      const layoutOptions = {
        name: layoutName,
        animate: false,
        padding: 30,
      };

      if (layoutName === 'cose') {
        layoutOptions.nodeRepulsion = () => 8000;
        layoutOptions.idealEdgeLength = () => 55;
      }

      cy.layout(layoutOptions).run();
      cy.fit();
    }
  }, [elements, layoutName]);

  // Handle focusedPair highlighting
  useEffect(() => {
    if (!cyRef.current) return;
    const cy = cyRef.current;

    cy.elements().removeClass('highlighted-node highlighted-hub highlighted-edge dimmed');

    if (focusedPair && (focusedPair.accountA != null || focusedPair.accountB != null)) {
      const { accountA, accountB } = focusedPair;
      cy.elements().addClass('dimmed');

      const nodeA = cy.$(`#acc_${accountA}`);
      const nodeB = cy.$(`#acc_${accountB}`);

      if (nodeA.length) {
        nodeA.removeClass('dimmed').addClass('highlighted-node');
      }
      if (nodeB.length) {
        nodeB.removeClass('dimmed').addClass('highlighted-node');
      }

      // Highlight edges between them and shared hubs
      const relevantEdges = cy.edges().filter((edge) => {
        const src = edge.data('source');
        const tgt = edge.data('target');
        return (
          src === `acc_${accountA}` ||
          src === `acc_${accountB}` ||
          tgt === `acc_${accountA}` ||
          tgt === `acc_${accountB}`
        );
      });

      relevantEdges.forEach((edge) => {
        edge.removeClass('dimmed').addClass('highlighted-edge');
        const srcNode = cy.$(`#${edge.data('source')}`);
        const tgtNode = cy.$(`#${edge.data('target')}`);
        srcNode.removeClass('dimmed');
        tgtNode.removeClass('dimmed');
        if (srcNode.data('type') === 'identifier') srcNode.addClass('highlighted-hub');
        if (tgtNode.data('type') === 'identifier') tgtNode.addClass('highlighted-hub');
      });

      // Fit to focused nodes
      const targetNodes = cy.$(`#acc_${accountA}, #acc_${accountB}`);
      if (targetNodes.length > 0) {
        cy.animate({
          fit: {
            eles: targetNodes.closedNeighborhood(),
            padding: 50,
          },
          duration: 300,
        });
      }
    }
  }, [focusedPair]);

  // Set up cytoscape node click handler
  const handleCyInit = (cy) => {
    cyRef.current = cy;

    cy.off('tap', 'node');
    cy.on('tap', 'node', (evt) => {
      const node = evt.target;
      const data = node.data();
      setSelectedNodeInfo(data);
      if (onNodeClick) {
        onNodeClick(data);
      }
    });

    cy.off('tap');
    cy.on('tap', (evt) => {
      if (evt.target === cy) {
        setSelectedNodeInfo(null);
      }
    });
  };

  const handleZoomIn = () => {
    if (cyRef.current) {
      cyRef.current.zoom(cyRef.current.zoom() * 1.25);
      cyRef.current.center();
    }
  };

  const handleZoomOut = () => {
    if (cyRef.current) {
      cyRef.current.zoom(cyRef.current.zoom() * 0.8);
      cyRef.current.center();
    }
  };

  const handleFit = () => {
    if (cyRef.current) {
      cyRef.current.elements().removeClass('highlighted-node highlighted-hub highlighted-edge dimmed');
      cyRef.current.fit(undefined, 30);
    }
  };

  return (
    <div
      className={`graph-container ${isExpandedHeight ? 'expanded-height' : ''}`}
      role="region"
      aria-label={`Interactive network graph specimen for community #${communityId} with ${nodeCount || 0} account nodes and ${edgeCount || 0} evidence edges`}
    >
      {/* Graph Toolbar Controls */}
      <div className="graph-toolbar">
        <div className="graph-toolbar-group">
          <label className="graph-control-label" htmlFor="layout-select">
            Layout:
          </label>
          <select
            id="layout-select"
            className="graph-select"
            value={layoutName}
            onChange={(e) => setLayoutName(e.target.value)}
          >
            <option value="cose">CoSE Physics</option>
            <option value="concentric">Concentric Rings</option>
            <option value="circle">Circular Orbit</option>
            <option value="breadthfirst">Hierarchical Tree</option>
            <option value="grid">Orthogonal Grid</option>
          </select>
        </div>

        <div className="graph-toolbar-actions">
          <button
            className="graph-btn"
            onClick={handleZoomIn}
            title="Zoom In"
            aria-label="Zoom In"
          >
            +
          </button>
          <button
            className="graph-btn"
            onClick={handleZoomOut}
            title="Zoom Out"
            aria-label="Zoom Out"
          >
            -
          </button>
          <button
            className="graph-btn text-btn"
            onClick={handleFit}
            title="Reset Fit & Unfocus"
          >
            Fit View
          </button>
          <button
            className="graph-btn text-btn"
            onClick={() => setIsExpandedHeight(!isExpandedHeight)}
            title={isExpandedHeight ? 'Compact view' : 'Expand graph height'}
          >
            {isExpandedHeight ? '⇲ Compact' : '⇱ Expand'}
          </button>
        </div>
      </div>

      <CytoscapeComponent
        elements={elements}
        style={{ width: '100%', height: isExpandedHeight ? '560px' : '420px' }}
        stylesheet={graphStyleSheet}
        cy={handleCyInit}
      />

      {/* Selected Node Inspector Overlay */}
      {selectedNodeInfo && (
        <div className="graph-node-inspect-box">
          <div className="inspect-header">
            <strong>{selectedNodeInfo.type === 'account' ? 'Merchant Account' : 'Shared Identifier Hub'}</strong>
            <button className="inspect-close" onClick={() => setSelectedNodeInfo(null)}>✕</button>
          </div>
          <div className="inspect-body">
            <div><strong>ID:</strong> {selectedNodeInfo.label}</div>
            {selectedNodeInfo.type === 'identifier' && (
              <div><strong>Type:</strong> {selectedNodeInfo.ident_type?.replace('shared_', '').toUpperCase()}</div>
            )}
          </div>
        </div>
      )}

      {/* Graph Legend & Status */}
      <div className="graph-legend">
        <div className="legend-item">
          <span className="legend-swatch" style={{ background: '#FCFBF8', border: '2px solid #2E6E5B' }}></span>
          <span>Account Node ({nodeCount || 0})</span>
        </div>
        <div className="legend-item">
          <span className="legend-swatch square" style={{ background: '#E9AE3A' }}></span>
          <span>Shared Identifier Hub</span>
        </div>
        <div className="legend-item">
          <span className="legend-swatch" style={{ background: '#BC493D', height: '2px', borderRadius: '0' }}></span>
          <span>Evidentiary Link ({edgeCount || 0})</span>
        </div>
        <div style={{ marginTop: '4px', opacity: 0.65, fontSize: '9px', fontFamily: 'var(--font-mono)' }}>
          SPECIMEN #{communityId} • CLICK NODE TO INSPECT
        </div>
      </div>
    </div>
  );
}
