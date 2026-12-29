import React from 'react';
import { BrowserRouter, Routes, Route, Navigate, useParams, useLocation } from 'react-router-dom';
import ProtectedRoute from './routes/ProtectedRoute';

// Layouts
import PublicLayout from './layouts/PublicLayout';
import AuthLayout from './layouts/AuthLayout';
import DashboardLayout from './layouts/DashboardLayout';

// Public Pages
import LandingPage from './pages/public/LandingPage';

// Auth Pages
import Login from './pages/auth/Login';
import Register from './pages/auth/Register';
import ForgotPassword from './pages/auth/ForgotPassword';

// Dashboard Pages
import DashboardOverview from './pages/dashboard/DashboardOverview';
import GDSessions from './pages/dashboard/GDSessions';
import CreateGDSession from './pages/dashboard/CreateGDSession';

// Evaluation Pages (All 8 AI Modules + Live Cockpit)
import LiveMonitoring from './pages/evaluation/LiveMonitoring';
import SpeakerIdentification from './pages/evaluation/SpeakerIdentification';
import SpeechToText from './pages/evaluation/SpeechToText';
import SpeechQualityAnalysis from './pages/evaluation/SpeechQualityAnalysis';
import ContentAnalysis from './pages/evaluation/ContentAnalysis';
import SentimentAnalysis from './pages/evaluation/SentimentAnalysis';
import FacialExpression from './pages/evaluation/FacialExpression';
import GestureDetection from './pages/evaluation/GestureDetection';
import ScoringReport from './pages/evaluation/ScoringReport';

// Results Pages
import IndividualReports from './pages/results/IndividualReports';
import ComparisonReports from './pages/results/ComparisonReports';
import ExportReports from './pages/results/ExportReports';

// Management Pages
import Participants from './pages/management/Participants';
import SessionHistory from './pages/management/SessionHistory';
import Settings from './pages/management/Settings';
import Profile from './pages/management/Profile';

/** Backward compatibility: old /app/... URLs forward to the root-level routes. */
function LegacyAppRedirect() {
  const { '*': rest } = useParams();
  const { search } = useLocation();
  return <Navigate to={`/${rest || 'dashboard'}${search}`} replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* 01. Public Showcase */}
        <Route element={<PublicLayout />}>
          <Route path="/" element={<LandingPage />} />
        </Route>

        {/* 02. Authentication */}
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
        </Route>

        {/* Logged-in Platform Shell (5 Core Sections) */}
        <Route path="/app/*" element={<LegacyAppRedirect />} />
        <Route element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>

          {/* 02. Main Dashboard */}
          <Route path="/dashboard" element={<DashboardOverview />} />
          <Route path="/sessions" element={<GDSessions />} />
          <Route path="/sessions/create" element={<CreateGDSession />} />

          {/* 03. Evaluation (Live Monitoring + 8 AI Submodules) */}
          <Route path="/evaluation/live" element={<LiveMonitoring />} />
          <Route path="/evaluation/speaker-id" element={<SpeakerIdentification />} />
          <Route path="/evaluation/speakers" element={<SpeakerIdentification />} />
          <Route path="/evaluation/speech-to-text" element={<SpeechToText />} />
          <Route path="/evaluation/speech-quality" element={<SpeechQualityAnalysis />} />
          <Route path="/evaluation/content-analysis" element={<ContentAnalysis />} />
          <Route path="/evaluation/sentiment" element={<SentimentAnalysis />} />
          <Route path="/evaluation/facial-expression" element={<FacialExpression />} />
          <Route path="/evaluation/gesture-detection" element={<GestureDetection />} />
          <Route path="/evaluation/scoring" element={<ScoringReport />} />

          {/* 04. Results */}
          <Route path="/results/individual" element={<IndividualReports />} />
          <Route path="/results/comparison" element={<ComparisonReports />} />
          <Route path="/results/export" element={<ExportReports />} />

          {/* 05. Management */}
          <Route path="/management/participants" element={<Participants />} />
          <Route path="/management/history" element={<SessionHistory />} />
          <Route path="/management/settings" element={<Settings />} />
          <Route path="/management/profile" element={<Profile />} />
        </Route>
        </Route>

        {/* Fallback Catch-All */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
