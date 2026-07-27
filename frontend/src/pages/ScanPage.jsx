import React, { useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useDropzone } from 'react-dropzone';
import {
  Upload, Brain, AlertTriangle, CheckCircle, Download,
  Eye, EyeOff, Loader, X, Info, FileImage
} from 'lucide-react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell
} from 'recharts';
import { scansAPI } from '../services/api';
import Navbar from '../components/Navbar';
import toast from 'react-hot-toast';
import './ScanPage.css';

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
  pituitary: 'Pituitary Tumor',
};
const CLASS_ICONS = {
  glioma: AlertTriangle,
  meningioma: AlertTriangle,
  notumor: CheckCircle,
  pituitary: Info,
};

export default function ScanPage() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [showHeatmap, setShowHeatmap] = useState(false);
  const [patientName, setPatientName] = useState('');
  const [patientAge, setPatientAge] = useState('');
  const [notes, setNotes] = useState('');

  const onDrop = useCallback((accepted) => {
    if (accepted.length === 0) return;
    const f = accepted[0];
    setFile(f);
    setPreview(URL.createObjectURL(f));
    setResult(null);
    setShowHeatmap(false);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'image/*': ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'] },
    maxFiles: 1,
    maxSize: 20 * 1024 * 1024,
    onDropRejected: (rejected) => {
      const err = rejected[0]?.errors[0];
      if (err?.code === 'file-too-large') toast.error('File too large (max 20MB)');
      else toast.error('Invalid file type. Please upload an MRI image.');
    },
  });

  const handleAnalyze = async () => {
    if (!file) return;
    setLoading(true);
    setResult(null);

    const formData = new FormData();
    formData.append('file', file);
    if (patientName) formData.append('patient_name', patientName);
    if (patientAge) formData.append('patient_age', parseInt(patientAge));
    if (notes) formData.append('notes', notes);

    try {
      const res = await scansAPI.predict(formData);
      setResult(res.data);
      toast.success('Analysis complete! 🧠');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Analysis failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setFile(null);
    setPreview(null);
    setResult(null);
    setShowHeatmap(false);
    setPatientName('');
    setPatientAge('');
    setNotes('');
  };

  const chartData = result
    ? Object.entries(result.probabilities).map(([cls, prob]) => ({
        name: CLASS_DISPLAY[cls] || cls,
        value: Math.round(prob * 100),
        color: CLASS_COLORS[cls] || '#94a3b8',
      })).sort((a, b) => b.value - a.value)
    : [];

  const ResultIcon = result ? (CLASS_ICONS[result.predicted_class] || Info) : null;

  return (
    <div className="page-wrapper">
      <Navbar />
      <main className="main-content">
        <motion.div initial={{ opacity: 0, y: -12 }} animate={{ opacity: 1, y: 0 }}>
          <h1 className="page-title">🔬 MRI Brain Scan Analysis</h1>
          <p className="page-subtitle">Upload an MRI scan to detect and classify brain tumors using AI</p>
        </motion.div>

        <div className="scan-layout">
          {/* Left: Upload + Options */}
          <motion.div
            className="scan-left"
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.1 }}
          >
            {/* Drop Zone */}
            <div className="glass-card dropzone-card">
              <div
                {...getRootProps()}
                className={`dropzone ${isDragActive ? 'dragging' : ''} ${preview ? 'has-file' : ''}`}
              >
                <input {...getInputProps()} />
                {preview ? (
                  <div className="preview-container">
                    <img src={preview} alt="MRI preview" className="preview-image" />
                    <div className="preview-overlay">
                      <FileImage size={20} />
                      <span>{file?.name}</span>
                      <span className="preview-size">{(file?.size / 1024 / 1024).toFixed(2)} MB</span>
                    </div>
                  </div>
                ) : (
                  <div className="dropzone-empty">
                    <motion.div
                      className="dropzone-icon"
                      animate={{ y: isDragActive ? -8 : 0 }}
                      transition={{ type: 'spring', stiffness: 300 }}
                    >
                      <Upload size={32} />
                    </motion.div>
                    <h3>Drop MRI scan here</h3>
                    <p>or click to browse files</p>
                    <div className="dropzone-hint">JPG, PNG, BMP, TIFF • Max 20MB</div>
                  </div>
                )}
              </div>

              {preview && (
                <button className="btn btn-ghost btn-sm change-file-btn" onClick={(e) => { e.stopPropagation(); handleReset(); }}>
                  <X size={14} /> Change File
                </button>
              )}
            </div>

            {/* Patient Info */}
            <div className="glass-card patient-card">
              <h3 className="card-section-title">Patient Information <span className="optional-tag">optional</span></h3>
              <div className="patient-form">
                <div className="form-group">
                  <label className="form-label">Patient Name</label>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="e.g. John Doe"
                    value={patientName}
                    onChange={(e) => setPatientName(e.target.value)}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Age</label>
                  <input
                    type="number"
                    className="form-input"
                    placeholder="e.g. 45"
                    value={patientAge}
                    onChange={(e) => setPatientAge(e.target.value)}
                    min="1" max="120"
                  />
                </div>
                <div className="form-group" style={{ gridColumn: '1 / -1' }}>
                  <label className="form-label">Clinical Notes</label>
                  <textarea
                    className="form-input"
                    placeholder="Any relevant symptoms or observations..."
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    rows={3}
                    style={{ resize: 'vertical' }}
                  />
                </div>
              </div>
            </div>

            {/* Analyze Button */}
            <button
              className="btn btn-primary btn-lg analyze-btn"
              onClick={handleAnalyze}
              disabled={!file || loading}
            >
              {loading ? (
                <><div className="spinner" /> Analyzing Scan...</>
              ) : (
                <><Brain size={20} /> Analyze MRI Scan</>
              )}
            </button>
          </motion.div>

          {/* Right: Results */}
          <motion.div
            className="scan-right"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.15 }}
          >
            <AnimatePresence mode="wait">
              {loading && (
                <motion.div
                  key="loading"
                  className="glass-card results-loading"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                >
                  <div className="brain-scan-anim">
                    <Brain size={56} className="brain-icon-anim" />
                    <div className="scan-rings">
                      {[0, 1, 2].map(i => (
                        <div key={i} className="scan-ring" style={{ animationDelay: `${i * 0.4}s` }} />
                      ))}
                    </div>
                  </div>
                  <h3>Analyzing MRI Scan</h3>
                  <p>Running EfficientNet-B4 inference + Grad-CAM...</p>
                  <div className="loading-steps">
                    {['Preprocessing image', 'Running AI model', 'Generating heatmap', 'Creating report'].map((step, i) => (
                      <motion.div
                        key={step}
                        className="loading-step"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: i * 0.6 }}
                      >
                        <div className="step-dot" /> {step}
                      </motion.div>
                    ))}
                  </div>
                </motion.div>
              )}

              {!loading && !result && (
                <motion.div
                  key="empty"
                  className="glass-card results-empty"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                >
                  <Brain size={64} opacity={0.1} />
                  <h3>Results will appear here</h3>
                  <p>Upload an MRI scan and click <strong>Analyze</strong> to get AI predictions with Grad-CAM heatmap and PDF report</p>
                </motion.div>
              )}

              {!loading && result && (
                <motion.div
                  key="result"
                  className="results-container"
                  initial={{ opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ type: 'spring', stiffness: 200 }}
                >
                  {/* Prediction Badge */}
                  <div className="glass-card result-badge-card">
                    <div className="result-header">
                      <div
                        className="result-class-icon"
                        style={{ '--cls-color': CLASS_COLORS[result.predicted_class] || '#94a3b8' }}
                      >
                        <ResultIcon size={28} />
                      </div>
                      <div>
                        <div className="result-label">Detected Condition</div>
                        <div
                          className="result-class-name"
                          style={{ color: CLASS_COLORS[result.predicted_class] }}
                        >
                          {result.display_name}
                        </div>
                      </div>
                      <div className="result-confidence">
                        <span className="conf-value">{(result.confidence * 100).toFixed(1)}%</span>
                        <span className="conf-label">Confidence</span>
                      </div>
                    </div>
                    <div className="result-risk-banner" style={{ '--risk-color': CLASS_COLORS[result.predicted_class] }}>
                      {result.risk_level}
                    </div>
                  </div>

                  {/* Confidence Chart */}
                  <div className="glass-card prob-chart-card">
                    <h3 className="card-section-title">Class Probabilities</h3>
                    <ResponsiveContainer width="100%" height={160}>
                      <BarChart data={chartData} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }}>
                        <XAxis type="number" domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} tickFormatter={(v) => `${v}%`} axisLine={false} tickLine={false} />
                        <YAxis type="category" dataKey="name" tick={{ fill: '#94a3b8', fontSize: 12 }} axisLine={false} tickLine={false} width={90} />
                        <Tooltip
                          formatter={(value) => [`${value}%`, 'Confidence']}
                          contentStyle={{ background: '#1a2540', border: '1px solid rgba(0,212,255,0.2)', borderRadius: 8, color: '#f0f6ff' }}
                          cursor={{ fill: 'rgba(255,255,255,0.04)' }}
                        />
                        <Bar dataKey="value" radius={[0, 6, 6, 0]}>
                          {chartData.map((entry, i) => (
                            <Cell key={i} fill={entry.color} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>

                  {/* Heatmap Viewer */}
                  <div className="glass-card heatmap-card">
                    <div className="heatmap-header">
                      <h3 className="card-section-title">Grad-CAM Heatmap</h3>
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => setShowHeatmap(!showHeatmap)}
                      >
                        {showHeatmap ? <><EyeOff size={14} /> Original</> : <><Eye size={14} /> Show Heatmap</>}
                      </button>
                    </div>
                    <div className="heatmap-viewer">
                      <AnimatePresence mode="wait">
                        <motion.img
                          key={showHeatmap ? 'heatmap' : 'original'}
                          src={showHeatmap
                            ? `http://localhost:8000${result.heatmap_url}`
                            : preview}
                          alt={showHeatmap ? 'Grad-CAM Heatmap' : 'Original MRI'}
                          className="heatmap-image"
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          exit={{ opacity: 0 }}
                          transition={{ duration: 0.3 }}
                        />
                      </AnimatePresence>
                      <div className="heatmap-label">
                        {showHeatmap ? '🔴 Red = High AI Focus Region' : '📷 Original MRI Scan'}
                      </div>
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="result-actions">
                    <a
                      href={`http://localhost:8000${result.report_url}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn btn-primary"
                      download
                    >
                      <Download size={16} /> Download PDF Report
                    </a>
                    <button className="btn btn-secondary" onClick={handleReset}>
                      <Upload size={16} /> New Scan
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        </div>
      </main>
    </div>
  );
}
