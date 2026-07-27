import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { BarChart2, Brain, CheckCircle, AlertTriangle, Upload, Clock } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { scansAPI } from '../services/api';
import useAuthStore from '../store/authStore';
import Navbar from '../components/Navbar';
import { formatDistanceToNow } from '../utils/dateUtils';
import './Dashboard.css';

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

const stagger = {
  show: { transition: { staggerChildren: 0.1 } },
};
const item = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0 },
};

export default function Dashboard() {
  const { user } = useAuthStore();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    scansAPI.getDashboard()
      .then((res) => setStats(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const chartData = stats
    ? Object.entries(stats.class_breakdown).map(([cls, count]) => ({
        name: CLASS_DISPLAY[cls] || cls,
        count,
        color: CLASS_COLORS[cls] || '#94a3b8',
      }))
    : [];

  return (
    <div className="page-wrapper">
      <Navbar />
      <main className="main-content">
        {/* Header */}
        <motion.div
          className="dashboard-header"
          initial={{ opacity: 0, y: -16 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div>
            <h1 className="page-title">
              Good {getTimeOfDay()}, <span className="gradient-text">{user?.name?.split(' ')[0]}</span> 👋
            </h1>
            <p className="page-subtitle">Here's your brain tumor analysis overview</p>
          </div>
          <button
            className="btn btn-primary btn-lg"
            onClick={() => navigate('/scan')}
          >
            <Upload size={18} /> New Scan
          </button>
        </motion.div>

        {loading ? (
          <div className="loading-grid">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="glass-card skeleton-card" />
            ))}
          </div>
        ) : (
          <motion.div variants={stagger} initial="hidden" animate="show">
            {/* Stats Cards */}
            <div className="stats-grid">
              {[
                {
                  icon: Brain,
                  label: 'Total Scans',
                  value: stats?.total_scans ?? 0,
                  color: '#00d4ff',
                  sub: 'All time',
                },
                {
                  icon: AlertTriangle,
                  label: 'Tumors Detected',
                  value: stats?.tumor_detected ?? 0,
                  color: '#ef4444',
                  sub: `${stats?.total_scans ? Math.round((stats.tumor_detected / stats.total_scans) * 100) : 0}% positive rate`,
                },
                {
                  icon: CheckCircle,
                  label: 'No Tumor',
                  value: stats?.no_tumor ?? 0,
                  color: '#22c55e',
                  sub: 'Clear scans',
                },
                {
                  icon: BarChart2,
                  label: 'Accuracy Target',
                  value: '97%+',
                  color: '#7c3aed',
                  sub: 'EfficientNet-B4',
                },
              ].map((stat) => (
                <motion.div key={stat.label} variants={item} className="stat-card glass-card">
                  <div className="stat-card-icon" style={{ '--icon-color': stat.color }}>
                    <stat.icon size={22} />
                  </div>
                  <div className="stat-card-content">
                    <div className="stat-card-value">{stat.value}</div>
                    <div className="stat-card-label">{stat.label}</div>
                    <div className="stat-card-sub">{stat.sub}</div>
                  </div>
                </motion.div>
              ))}
            </div>

            {/* Chart + Recent Scans */}
            <div className="dashboard-bottom">
              {/* Bar Chart */}
              <motion.div variants={item} className="glass-card chart-card">
                <h3 className="card-title">Tumor Class Distribution</h3>
                {chartData.length > 0 ? (
                  <ResponsiveContainer width="100%" height={200}>
                    <BarChart data={chartData} margin={{ top: 8, right: 0, left: -20, bottom: 0 }}>
                      <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 12 }} axisLine={false} tickLine={false} />
                      <YAxis tick={{ fill: '#94a3b8', fontSize: 12 }} axisLine={false} tickLine={false} />
                      <Tooltip
                        contentStyle={{ background: '#1a2540', border: '1px solid rgba(0,212,255,0.2)', borderRadius: 8, color: '#f0f6ff' }}
                        cursor={{ fill: 'rgba(0,212,255,0.05)' }}
                      />
                      <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                        {chartData.map((entry, index) => (
                          <Cell key={index} fill={entry.color} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="empty-chart">
                    <Brain size={40} opacity={0.2} />
                    <p>No scan data yet</p>
                  </div>
                )}
              </motion.div>

              {/* Recent Scans */}
              <motion.div variants={item} className="glass-card recent-card">
                <div className="card-header">
                  <h3 className="card-title">Recent Scans</h3>
                  <button className="btn btn-ghost btn-sm" onClick={() => navigate('/history')}>View All</button>
                </div>
                {stats?.recent_scans?.length > 0 ? (
                  <div className="recent-list">
                    {stats.recent_scans.map((scan) => (
                      <div
                        key={scan.id}
                        className="recent-item"
                        onClick={() => navigate('/history')}
                      >
                        <div className="recent-item-icon" style={{ '--cls-color': CLASS_COLORS[scan.predicted_class] || '#94a3b8' }}>
                          <Brain size={16} />
                        </div>
                        <div className="recent-item-info">
                          <span className="recent-item-name">{scan.patient_name || 'Unknown'}</span>
                          <span className="recent-item-time">
                            <Clock size={11} /> {formatDistanceToNow(scan.created_at)}
                          </span>
                        </div>
                        <span className={`badge badge-${scan.predicted_class}`}>
                          {CLASS_DISPLAY[scan.predicted_class] || scan.predicted_class}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="empty-chart">
                    <Clock size={40} opacity={0.2} />
                    <p>No scans yet — <button className="link-btn" onClick={() => navigate('/scan')}>upload one!</button></p>
                  </div>
                )}
              </motion.div>
            </div>
          </motion.div>
        )}
      </main>
    </div>
  );
}

function getTimeOfDay() {
  const h = new Date().getHours();
  if (h < 12) return 'Morning';
  if (h < 17) return 'Afternoon';
  return 'Evening';
}
