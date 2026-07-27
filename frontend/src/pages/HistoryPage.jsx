import React, { useEffect, useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import {
  Brain, Search, Filter, Download, Trash2,
  ChevronLeft, ChevronRight, Eye, Calendar
} from 'lucide-react';
import { scansAPI } from '../services/api';
import Navbar from '../components/Navbar';
import toast from 'react-hot-toast';
import { formatDate } from '../utils/dateUtils';
import './HistoryPage.css';

const CLASS_COLORS = {
  glioma: '#ef4444',
  meningioma: '#f97316',
  notumor: '#22c55e',
  pituitary: '#3b82f6',
};
const CLASS_DISPLAY = {
  glioma: 'Glioma',
  meningioma: 'Meningioma',
  notumor: 'No Tumor',
  pituitary: 'Pituitary',
};

const FILTER_OPTIONS = [
  { value: '', label: 'All Classes' },
  { value: 'glioma', label: 'Glioma' },
  { value: 'meningioma', label: 'Meningioma' },
  { value: 'notumor', label: 'No Tumor' },
  { value: 'pituitary', label: 'Pituitary' },
];

export default function HistoryPage() {
  const navigate = useNavigate();
  const [scans, setScans] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [filter, setFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedScan, setSelectedScan] = useState(null);
  const PER_PAGE = 8;

  const fetchScans = useCallback(async () => {
    setLoading(true);
    try {
      const res = await scansAPI.getHistory(page, PER_PAGE, filter || null);
      setScans(res.data.scans);
      setTotal(res.data.total);
    } catch (err) {
      toast.error('Failed to load scan history');
    } finally {
      setLoading(false);
    }
  }, [page, filter]);

  useEffect(() => {
    fetchScans();
  }, [fetchScans]);

  const handleDelete = async (scanId, e) => {
    e.stopPropagation();
    if (!window.confirm('Delete this scan and all associated files?')) return;
    try {
      await scansAPI.deleteScan(scanId);
      toast.success('Scan deleted');
      setScans((prev) => prev.filter((s) => s.id !== scanId));
      setTotal((t) => t - 1);
    } catch {
      toast.error('Failed to delete scan');
    }
  };

  const handleFilterChange = (val) => {
    setFilter(val);
    setPage(1);
  };

  const totalPages = Math.ceil(total / PER_PAGE);

  return (
    <div className="page-wrapper">
      <Navbar />
      <main className="main-content">
        {/* Header */}
        <motion.div
          className="history-header"
          initial={{ opacity: 0, y: -12 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div>
            <h1 className="page-title">📋 Scan History</h1>
            <p className="page-subtitle">{total} total scans analyzed</p>
          </div>
          <button className="btn btn-primary" onClick={() => navigate('/scan')}>
            <Brain size={16} /> New Scan
          </button>
        </motion.div>

        {/* Filters */}
        <motion.div
          className="glass-card filters-bar"
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          <Filter size={16} style={{ color: 'var(--text-muted)', flexShrink: 0 }} />
          <span className="filter-label">Filter by:</span>
          <div className="filter-pills">
            {FILTER_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                className={`filter-pill ${filter === opt.value ? 'active' : ''}`}
                onClick={() => handleFilterChange(opt.value)}
                style={
                  filter === opt.value && opt.value
                    ? { '--pill-color': CLASS_COLORS[opt.value] }
                    : {}
                }
              >
                {opt.value && (
                  <span
                    className="pill-dot"
                    style={{ background: CLASS_COLORS[opt.value] }}
                  />
                )}
                {opt.label}
              </button>
            ))}
          </div>
        </motion.div>

        {/* Table */}
        <motion.div
          className="glass-card table-card"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.15 }}
        >
          {loading ? (
            <div className="table-loading">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="skeleton-row" style={{ animationDelay: `${i * 0.1}s` }} />
              ))}
            </div>
          ) : scans.length === 0 ? (
            <div className="table-empty">
              <Brain size={56} opacity={0.1} />
              <h3>No scans found</h3>
              <p>
                {filter
                  ? `No ${CLASS_DISPLAY[filter]} scans yet.`
                  : "You haven't analyzed any MRI scans yet."}
              </p>
              <button className="btn btn-primary" onClick={() => navigate('/scan')}>
                Upload First Scan
              </button>
            </div>
          ) : (
            <div className="table-container">
              <table className="scan-table">
                <thead>
                  <tr>
                    <th>Scan ID</th>
                    <th>Patient</th>
                    <th>Result</th>
                    <th>Confidence</th>
                    <th>Date</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <AnimatePresence>
                    {scans.map((scan, i) => (
                      <motion.tr
                        key={scan.id}
                        className="scan-row"
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0 }}
                        transition={{ delay: i * 0.04 }}
                        onClick={() => setSelectedScan(scan)}
                      >
                        <td className="scan-id">#{scan.id.toString().padStart(4, '0')}</td>
                        <td>
                          <div className="patient-cell">
                            <div className="patient-avatar">
                              {scan.patient_name?.[0]?.toUpperCase() || '?'}
                            </div>
                            <div>
                              <div className="patient-name">{scan.patient_name || 'Unknown'}</div>
                              {scan.patient_age && (
                                <div className="patient-age">Age {scan.patient_age}</div>
                              )}
                            </div>
                          </div>
                        </td>
                        <td>
                          <span className={`badge badge-${scan.predicted_class}`}>
                            {CLASS_DISPLAY[scan.predicted_class] || scan.predicted_class}
                          </span>
                        </td>
                        <td>
                          <div className="confidence-cell">
                            <div className="conf-bar-bg">
                              <div
                                className="conf-bar-fill"
                                style={{
                                  width: `${(scan.confidence * 100).toFixed(0)}%`,
                                  background: CLASS_COLORS[scan.predicted_class] || '#94a3b8',
                                }}
                              />
                            </div>
                            <span className="conf-pct">{(scan.confidence * 100).toFixed(1)}%</span>
                          </div>
                        </td>
                        <td>
                          <div className="date-cell">
                            <Calendar size={12} />
                            {formatDate(scan.created_at)}
                          </div>
                        </td>
                        <td>
                          <div className="actions-cell" onClick={(e) => e.stopPropagation()}>
                            {scan.heatmap_image_path && (
                              <a
                                href={`http://localhost:8000/api/v1/scans/${scan.id}/heatmap`}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="action-btn view-btn"
                                title="View Heatmap"
                              >
                                <Eye size={14} />
                              </a>
                            )}
                            {scan.report_path && (
                              <a
                                href={`http://localhost:8000/api/v1/scans/${scan.id}/report`}
                                download
                                className="action-btn download-btn"
                                title="Download Report"
                              >
                                <Download size={14} />
                              </a>
                            )}
                            <button
                              className="action-btn delete-btn"
                              onClick={(e) => handleDelete(scan.id, e)}
                              title="Delete Scan"
                            >
                              <Trash2 size={14} />
                            </button>
                          </div>
                        </td>
                      </motion.tr>
                    ))}
                  </AnimatePresence>
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="pagination">
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
              >
                <ChevronLeft size={16} />
              </button>
              <div className="page-numbers">
                {[...Array(totalPages)].map((_, i) => (
                  <button
                    key={i}
                    className={`page-btn ${page === i + 1 ? 'active' : ''}`}
                    onClick={() => setPage(i + 1)}
                  >
                    {i + 1}
                  </button>
                ))}
              </div>
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
              >
                <ChevronRight size={16} />
              </button>
            </div>
          )}
        </motion.div>

        {/* Detail Modal */}
        <AnimatePresence>
          {selectedScan && (
            <motion.div
              className="modal-overlay"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setSelectedScan(null)}
            >
              <motion.div
                className="glass-card modal-card"
                initial={{ scale: 0.9, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.9, opacity: 0 }}
                onClick={(e) => e.stopPropagation()}
              >
                <div className="modal-header">
                  <h3>Scan #{selectedScan.id.toString().padStart(4, '0')} Details</h3>
                  <button className="btn btn-ghost btn-icon" onClick={() => setSelectedScan(null)}>✕</button>
                </div>
                <div className="modal-body">
                  <div className="modal-info-grid">
                    {[
                      ['Patient', selectedScan.patient_name || 'Unknown'],
                      ['Age', selectedScan.patient_age ? `${selectedScan.patient_age} years` : 'N/A'],
                      ['Result', CLASS_DISPLAY[selectedScan.predicted_class]],
                      ['Confidence', `${(selectedScan.confidence * 100).toFixed(2)}%`],
                      ['Date', formatDate(selectedScan.created_at)],
                      ['Notes', selectedScan.notes || 'None'],
                    ].map(([label, value]) => (
                      <div key={label} className="modal-info-item">
                        <span className="modal-info-label">{label}</span>
                        <span className="modal-info-value">{value}</span>
                      </div>
                    ))}
                  </div>
                  {selectedScan.heatmap_image_path && (
                    <img
                      src={`http://localhost:8000/api/v1/scans/${selectedScan.id}/heatmap`}
                      alt="Heatmap"
                      className="modal-heatmap"
                    />
                  )}
                  <div className="modal-actions">
                    {selectedScan.report_path && (
                      <a
                        href={`http://localhost:8000/api/v1/scans/${selectedScan.id}/report`}
                        download
                        className="btn btn-primary"
                      >
                        <Download size={16} /> Download Report
                      </a>
                    )}
                  </div>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  );
}
