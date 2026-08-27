import React, { useState, useEffect } from 'react';
import CaseRail from './components/CaseRail';
import UtilityBar from './components/UtilityBar';
import IntroField from './components/IntroField';
import MetricsLedger from './components/MetricsLedger';
import ReviewDocket from './components/ReviewDocket';
import RankedCommunities from './components/RankedCommunities';
import EvidenceWorkspace from './components/EvidenceWorkspace';
import MetricsView from './components/MetricsView';
import MethodologyView from './components/MethodologyView';
import { api } from './api';

export default function App() {
  const [activeTab, setActiveTab] = useState('triage');
  const [railCollapsed, setRailCollapsed] = useState(false);
  const [threshold, setThreshold] = useState(0.50);
  const [clusters, setClusters] = useState([]);
  const [selectedClusterId, setSelectedClusterId] = useState(null);
  const [clusterDetail, setClusterDetail] = useState(null);
  const [graphData, setGraphData] = useState(null);
  const [fpCostData, setFpCostData] = useState([]);
  const [datasetStats, setDatasetStats] = useState(null);
  const [config, setConfig] = useState(null);
  const [loadingClusters, setLoadingClusters] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState(null);

  // Load dataset stats, config, and FP cost table on mount with explicit error handling
  useEffect(() => {
    api.datasetStats()
      .then(setDatasetStats)
      .catch((err) => setError(`Dataset Stats API Error: ${err.message}`));
      
    api.fpCost()
      .then(setFpCostData)
      .catch((err) => setError(`FP Cost API Error: ${err.message}`));

    api.config()
      .then(setConfig)
      .catch((err) => setError(`Config API Error: ${err.message}`));
  }, []);

  const [debouncedThreshold, setDebouncedThreshold] = useState(0.50);

  // Debounce slider updates by 150ms to prevent network flooding while maintaining instant UI feedback
  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedThreshold(threshold);
    }, 150);
    return () => clearTimeout(handler);
  }, [threshold]);

  // Fetch clusters when debounced threshold changes
  useEffect(() => {
    setLoadingClusters(true);
    setError(null);
    api.clusters({ threshold: debouncedThreshold, limit: 100 })
      .then((data) => {
        setClusters(data.clusters || []);
        if (data.clusters && data.clusters.length > 0) {
          if (!selectedClusterId || !data.clusters.some((c) => c.community_id === selectedClusterId)) {
            setSelectedClusterId(data.clusters[0].community_id);
          }
        } else {
          setSelectedClusterId(null);
          setClusterDetail(null);
          setGraphData(null);
        }
      })
      .catch((err) => {
        setError(`Clusters API Error: ${err.message}`);
      })
      .finally(() => setLoadingClusters(false));
  }, [debouncedThreshold]);

  // Fetch cluster detail and Cytoscape graph when selectedClusterId changes
  useEffect(() => {
    if (!selectedClusterId) return;
    setLoadingDetail(true);
    
    Promise.all([
      api.clusterDetail(selectedClusterId),
      api.clusterGraph(selectedClusterId),
    ])
      .then(([detail, graph]) => {
        setClusterDetail(detail);
        setGraphData(graph);
      })
      .catch((err) => {
        setError(`Cluster Detail API Error: ${err.message}`);
      })
      .finally(() => setLoadingDetail(false));
  }, [selectedClusterId]);

  // Current metrics corresponding to selected threshold
  const currentMetrics = fpCostData.find(
    (row) => Math.abs(row.threshold - threshold) < 0.01
  ) || fpCostData.find((row) => row.threshold === 0.5) || fpCostData[0];

  return (
    <div className="app-shell">
      <CaseRail
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        collapsed={railCollapsed}
        setCollapsed={setRailCollapsed}
      />

      <main className={`main-canvas ${railCollapsed ? 'rail-collapsed' : ''}`}>
        <UtilityBar activeTab={activeTab} datasetStats={datasetStats} />

        <div className="content-area">
          {error && (
            <div className="error-banner" role="alert">
              <strong>⚠️ System / API Notification</strong>
              <span>
                {error.includes('503') || error.includes('not found')
                  ? `Backend artifacts not generated. Run 'python run_pipeline.py' in your terminal to initialize detection outputs.`
                  : error}
              </span>
            </div>
          )}

          {activeTab === 'triage' && (
            <>
              <IntroField datasetStats={datasetStats} />

              <MetricsLedger
                currentMetrics={currentMetrics}
                totalClusters={clusters.length}
                threshold={threshold}
                config={config}
              />

              <div className="workspace">
                {/* Left column: Controls docket + ranked triage list */}
                <div>
                  <ReviewDocket
                    threshold={threshold}
                    setThreshold={setThreshold}
                    config={config}
                    currentMetrics={currentMetrics}
                    totalClusters={clusters.length}
                  />

                  <div className="section-header">
                    <h2 className="section-title">Ranked Risk Communities</h2>
                    <span className="section-count">{clusters.length} Flagged</span>
                  </div>

                  <RankedCommunities
                    clusters={clusters}
                    selectedId={selectedClusterId}
                    onSelectCluster={setSelectedClusterId}
                    loading={loadingClusters}
                  />
                </div>

                {/* Right column: Evidence dossier workspace */}
                <div>
                  <EvidenceWorkspace
                    detail={clusterDetail}
                    graphData={graphData}
                    loading={loadingDetail}
                  />
                </div>
              </div>
            </>
          )}

          {activeTab === 'metrics' && (
            <MetricsView fpCostData={fpCostData} config={config} />
          )}

          {activeTab === 'methodology' && (
            <MethodologyView config={config} />
          )}
        </div>
      </main>
    </div>
  );
}
