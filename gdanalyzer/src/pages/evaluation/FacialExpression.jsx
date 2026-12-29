import React, { useState, useEffect } from 'react';
import {
  Eye,
  Camera,
  ShieldAlert,
  Sparkles,
  Info,
  CheckCircle2,
  AlertTriangle,
  HelpCircle
} from 'lucide-react';
import { evaluationService } from '../../services/api';

export default function FacialExpression() {
  const [capabilities, setCapabilities] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function checkStatus() {
      try {
        const res = await evaluationService.getVisualStatus();
        setCapabilities(res);
      } catch (err) {
        console.warn('Visual status check error:', err.message);
      } finally {
        setLoading(false);
      }
    }
    checkStatus();
  }, []);

  // Demo participant visual indicators based on the 4 reference participants
  const demoVisuals = [
    {
      speaker: 'Asha Sharma',
      faceVisiblePct: 96.5,
      cameraFacingPct: 92.0,
      headMovementsPerMin: 5.2,
      lightingQuality: 'Good (Luma: 142)',
      dominantExpression: 'Attentive / Neutral',
      status: 'Reliable'
    },
    {
      speaker: 'Ben Gallagher',
      faceVisiblePct: 88.0,
      cameraFacingPct: 84.5,
      headMovementsPerMin: 8.4,
      lightingQuality: 'Acceptable (Luma: 110)',
      dominantExpression: 'Thoughtful / Speaking',
      status: 'Reliable'
    },
    {
      speaker: 'Chen Wei',
      faceVisiblePct: 98.0,
      cameraFacingPct: 96.0,
      headMovementsPerMin: 4.8,
      lightingQuality: 'Optimal (Luma: 155)',
      dominantExpression: 'Confident / Attentive',
      status: 'Reliable'
    }
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Banner */}
      <div className="card" style={{ background: 'linear-gradient(135deg, #101A35 0%, #1A284F 100%)', color: 'white' }}>
        <div>
          <div className="badge-ai" style={{ backgroundColor: 'rgba(56, 103, 245, 0.2)', color: '#60A5FA', border: '1px solid rgba(56, 103, 245, 0.3)', marginBottom: '8px' }}>
            Module 6 &middot; Optional / Experimental Vision
          </div>
          <h2 style={{ color: 'white', fontSize: '22px', fontWeight: 800 }}>Facial Expression &amp; Attention Recognition</h2>
          <p style={{ color: '#94A3B8', fontSize: '14px', marginTop: '4px' }}>
            Calculates face visibility ratios, near-frontal camera-facing percentages, and observed facial expressions using OpenCV HaarCascades and optional DeepFace.
          </p>
        </div>
      </div>

      {/* Hardware & Module Availability Cockpit */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Camera size={18} color="var(--primary)" />
            <span>Computer Vision Subsystem Status</span>
          </div>
          <span className="status-badge experimental">Experimental Feature</span>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px' }}>
          <div style={{ padding: '14px', backgroundColor: 'var(--card-bg-subtle)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>OpenCV Detection Engine</div>
            <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--success)', marginTop: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <CheckCircle2 size={16} />
              <span>Available (Haar Cascades)</span>
            </div>
          </div>

          <div style={{ padding: '14px', backgroundColor: 'var(--card-bg-subtle)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>DeepFace Facial Expression</div>
            <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--ai-purple)', marginTop: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Sparkles size={16} />
              <span>Optional Add-on</span>
            </div>
          </div>

          <div style={{ padding: '14px', backgroundColor: 'var(--card-bg-subtle)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Frame Sampling Rate</div>
            <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)', marginTop: '4px' }}>
              1 Sample / sec
            </div>
          </div>
        </div>
      </div>

      {/* Participant Visual Indicators Table */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Eye size={18} color="var(--primary)" />
            <span>Participant Visual &amp; Attention Indicators</span>
          </div>
          <span className="badge-ai">Camera-Facing Metrics</span>
        </div>

        <div className="table-container" style={{ border: 'none' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Participant</th>
                <th>Face Visibility</th>
                <th>Camera-Facing Ratio</th>
                <th>Head Movement / min</th>
                <th>Lighting Quality</th>
                <th>Observed Expression</th>
                <th style={{ textAlign: 'right' }}>Signal Status</th>
              </tr>
            </thead>
            <tbody>
              {demoVisuals.map((v, idx) => (
                <tr key={idx}>
                  <td style={{ fontWeight: 700, color: 'var(--primary)' }}>{v.speaker}</td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span className="font-bold">{v.faceVisiblePct}%</span>
                      <div className="progress-bar-wrapper" style={{ width: '70px', height: '6px' }}>
                        <div className="progress-bar-fill primary" style={{ width: `${v.faceVisiblePct}%` }}></div>
                      </div>
                    </div>
                  </td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span className="font-bold text-success">{v.cameraFacingPct}%</span>
                      <div className="progress-bar-wrapper" style={{ width: '70px', height: '6px' }}>
                        <div className="progress-bar-fill success" style={{ width: `${v.cameraFacingPct}%` }}></div>
                      </div>
                    </div>
                  </td>
                  <td>{v.headMovementsPerMin} events/min</td>
                  <td style={{ fontSize: '13px' }}>{v.lightingQuality}</td>
                  <td>
                    <span className="badge-ai">{v.dominantExpression}</span>
                  </td>
                  <td style={{ textAlign: 'right' }}>
                    <span className="status-badge completed">{v.status}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Ethical Disclosure Box */}
      <div className="card" style={{ backgroundColor: 'var(--card-bg-subtle)' }}>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'flex-start' }}>
          <ShieldAlert size={20} color="var(--warning)" style={{ flexShrink: 0, marginTop: '2px' }} />
          <div style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
            <strong style={{ color: 'var(--text-primary)' }}>Important Ethical AI Disclaimer:</strong> {capabilities?.disclaimer || 'These indicators are automated estimates for practice and demonstration. They are not psychological assessments, hiring decisions, or definitive measures of ability. Visual analysis is approximate and much less reliable than transcript statistics.'}
          </div>
        </div>
      </div>
    </div>
  );
}
