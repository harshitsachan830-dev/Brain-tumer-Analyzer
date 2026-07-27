import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { useForm } from 'react-hook-form';
import { useNavigate } from 'react-router-dom';
import { Brain, Eye, EyeOff, Mail, Lock, User, ChevronRight, Loader } from 'lucide-react';
import useAuthStore from '../store/authStore';
import toast from 'react-hot-toast';
import './AuthPage.css';

const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show: (i) => ({ opacity: 1, y: 0, transition: { delay: i * 0.08, duration: 0.5 } }),
};

export default function AuthPage() {
  const [isLogin, setIsLogin] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const { login, register: registerUser } = useAuthStore();
  const navigate = useNavigate();

  const { register, handleSubmit, reset, formState: { errors } } = useForm();

  const onSubmit = async (data) => {
    setLoading(true);
    try {
      if (isLogin) {
        await login(data.email, data.password);
        toast.success(`Welcome back! 🧠`);
      } else {
        await registerUser(data.name, data.email, data.password);
        toast.success(`Account created! Welcome to NeuroScan AI 🎉`);
      }
      navigate('/dashboard');
    } catch (err) {
      const msg = err.response?.data?.detail || (isLogin ? 'Invalid credentials' : 'Registration failed');
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  const switchMode = () => {
    setIsLogin(!isLogin);
    reset();
  };

  return (
    <div className="auth-page">
      {/* Animated background blobs */}
      <div className="auth-bg">
        <div className="blob blob-1" />
        <div className="blob blob-2" />
        <div className="blob blob-3" />
      </div>

      <div className="auth-layout">
        {/* Left side — branding */}
        <motion.div
          className="auth-brand"
          initial={{ opacity: 0, x: -40 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.7 }}
        >
          <div className="brand-logo">
            <Brain size={32} />
          </div>
          <h1 className="brand-title">
            Neuro<span className="gradient-text">Scan</span> AI
          </h1>
          <p className="brand-desc">
            Next-generation brain tumor detection powered by deep learning. 
            Upload your MRI scan and get instant AI-powered analysis with 
            explainable results.
          </p>

          <div className="brand-stats">
            {[
              { value: '97%+', label: 'Accuracy' },
              { value: '4', label: 'Tumor Classes' },
              { value: '<2s', label: 'Analysis Time' },
            ].map((stat, i) => (
              <motion.div
                key={stat.label}
                className="stat-item"
                custom={i}
                variants={fadeUp}
                initial="hidden"
                animate="show"
              >
                <span className="stat-value gradient-text">{stat.value}</span>
                <span className="stat-label">{stat.label}</span>
              </motion.div>
            ))}
          </div>

          <div className="brand-classes">
            {[
              { label: 'Glioma', color: '#ef4444' },
              { label: 'Meningioma', color: '#f97316' },
              { label: 'Pituitary', color: '#3b82f6' },
              { label: 'No Tumor', color: '#22c55e' },
            ].map((cls) => (
              <span key={cls.label} className="class-pill" style={{ '--pill-color': cls.color }}>
                {cls.label}
              </span>
            ))}
          </div>
        </motion.div>

        {/* Right side — form */}
        <motion.div
          className="auth-form-container glass-card"
          initial={{ opacity: 0, x: 40 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.7, delay: 0.1 }}
        >
          <div className="auth-form-header">
            <h2>{isLogin ? 'Welcome Back' : 'Create Account'}</h2>
            <p>{isLogin ? 'Sign in to your NeuroScan account' : 'Start analyzing brain MRI scans today'}</p>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="auth-form">
            {!isLogin && (
              <motion.div
                className="form-group"
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
              >
                <label className="form-label">Full Name</label>
                <div className="input-icon-wrap">
                  <User size={16} className="input-icon" />
                  <input
                    type="text"
                    className="form-input with-icon"
                    placeholder="Dr. John Smith"
                    {...register('name', {
                      required: 'Name is required',
                      minLength: { value: 2, message: 'Name too short' },
                    })}
                  />
                </div>
                {errors.name && <span className="form-error">{errors.name.message}</span>}
              </motion.div>
            )}

            <div className="form-group">
              <label className="form-label">Email Address</label>
              <div className="input-icon-wrap">
                <Mail size={16} className="input-icon" />
                <input
                  type="email"
                  className="form-input with-icon"
                  placeholder="doctor@hospital.com"
                  {...register('email', {
                    required: 'Email is required',
                    pattern: { value: /^[^\s@]+@[^\s@]+\.[^\s@]+$/, message: 'Invalid email' },
                  })}
                />
              </div>
              {errors.email && <span className="form-error">{errors.email.message}</span>}
            </div>

            <div className="form-group">
              <label className="form-label">Password</label>
              <div className="input-icon-wrap">
                <Lock size={16} className="input-icon" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  className="form-input with-icon with-icon-right"
                  placeholder="••••••••"
                  {...register('password', {
                    required: 'Password is required',
                    minLength: { value: 6, message: 'Password must be at least 6 characters' },
                  })}
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
              {errors.password && <span className="form-error">{errors.password.message}</span>}
            </div>

            <button
              type="submit"
              className="btn btn-primary btn-lg"
              disabled={loading}
              style={{ width: '100%', marginTop: 8 }}
            >
              {loading ? (
                <><div className="spinner" /> Processing...</>
              ) : (
                <>{isLogin ? 'Sign In' : 'Create Account'} <ChevronRight size={18} /></>
              )}
            </button>
          </form>

          <div className="auth-switch">
            <span>{isLogin ? "Don't have an account?" : 'Already have an account?'}</span>
            <button className="auth-switch-btn" onClick={switchMode}>
              {isLogin ? 'Sign Up' : 'Sign In'}
            </button>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
