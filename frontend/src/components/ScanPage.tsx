import React, { useCallback, useEffect, useRef, useState } from 'react';

const API_URL = 'http://localhost:8000';

type CameraState = 'idle' | 'connecting' | 'live' | 'error';
type ScanOutcome = 'recorded' | 'duplicate' | 'unknown' | null;

interface ScanStatusPayload {
  camera_live: boolean;
  face_present: boolean;
  status: string;
  outcome: ScanOutcome;
  saved: boolean;
  duplicate: boolean;
  person_id: string | null;
  student_name: string | null;
  date: string | null;
  time: string | null;
  original_time: string | null;
  message: string;
  session_name: string | null;
  frame_width: number | null;
  frame_height: number | null;
}

const INITIAL_STATUS: ScanStatusPayload = {
  camera_live: false,
  face_present: false,
  status: 'idle',
  outcome: null,
  saved: false,
  duplicate: false,
  person_id: null,
  student_name: null,
  date: null,
  time: null,
  original_time: null,
  message: '',
  session_name: null,
  frame_width: null,
  frame_height: null,
};

function formatTodayDate(): string {
  return new Date().toLocaleDateString('en-US', {
    weekday: 'short',
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

export const ScanPage: React.FC = () => {
  const [cameraState, setCameraState] = useState<CameraState>('idle');
  const [streamUrl, setStreamUrl] = useState<string | null>(null);
  const [error, setError] = useState<string>('');
  const [scanData, setScanData] = useState<ScanStatusPayload>(INITIAL_STATUS);
  const [aspectRatio, setAspectRatio] = useState<{ w: number; h: number }>({ w: 4, h: 3 });
  const [showSideResult, setShowSideResult] = useState<boolean>(false);
  const [isResetting, setIsResetting] = useState<boolean>(false);
  const [isSessionResetting, setIsSessionResetting] = useState<boolean>(false);

  const sideResultTimerRef = useRef<number | null>(null);
  const lastOutcomeKeyRef = useRef<string | null>(null);

  const clearSideResultTimer = useCallback(() => {
    if (sideResultTimerRef.current !== null) {
      window.clearTimeout(sideResultTimerRef.current);
      sideResultTimerRef.current = null;
    }
  }, []);

  const fetchStatus = useCallback(async () => {
    try {
      const res = await fetch(`${API_URL}/scan/status`, { cache: 'no-store' });
      if (!res.ok) return;
      const data: ScanStatusPayload = await res.json();
      setScanData(data);

      if (data.frame_width && data.frame_height) {
        setAspectRatio({ w: data.frame_width, h: data.frame_height });
      }

      if (data.outcome) {
        const key = `${data.outcome}|${data.person_id ?? ''}|${data.date ?? ''}|${data.time ?? ''}`;
        if (key !== lastOutcomeKeyRef.current) {
          lastOutcomeKeyRef.current = key;
          setShowSideResult(true);
          clearSideResultTimer();
          sideResultTimerRef.current = window.setTimeout(() => {
            setShowSideResult(false);
            sideResultTimerRef.current = null;
          }, 12000);
        }
      } else {
        lastOutcomeKeyRef.current = null;
      }
    } catch {
      // Ignore transient polling errors while stream is connecting
    }
  }, [clearSideResultTimer]);

  // Load initial session metadata on mount
  useEffect(() => {
    fetchStatus();
    return () => {
      clearSideResultTimer();
    };
  }, [fetchStatus, clearSideResultTimer]);

  // Poll structured scan status while stream is active
  useEffect(() => {
    if (!streamUrl) return;
    fetchStatus();
    const intervalId = window.setInterval(fetchStatus, 350);
    return () => window.clearInterval(intervalId);
  }, [streamUrl, fetchStatus]);

  const startScan = () => {
    setError('');
    setShowSideResult(false);
    lastOutcomeKeyRef.current = null;
    clearSideResultTimer();
    setCameraState('connecting');
    // Single stream connection URL for the duration of the scan
    setStreamUrl(`${API_URL}/camera/stream`);
  };

  const stopScan = () => {
    setStreamUrl(null);
    setCameraState('idle');
    setError('');
    setShowSideResult(false);
    lastOutcomeKeyRef.current = null;
    clearSideResultTimer();
    setScanData((prev) => ({
      ...INITIAL_STATUS,
      session_name: prev.session_name,
    }));
  };

  const handleTryAgain = async () => {
    setIsResetting(true);
    setShowSideResult(false);
    lastOutcomeKeyRef.current = null;
    clearSideResultTimer();
    try {
      const res = await fetch(`${API_URL}/scan/reset`);
      if (res.ok) {
        const data: ScanStatusPayload = await res.json();
        setScanData(data);
      }
    } catch {
      // Even if reset request briefly fails, keep stream open
    } finally {
      setIsResetting(false);
    }
  };

  const handleSessionReset = async () => {
    if (isSessionResetting) return;
    setIsSessionResetting(true);
    setStreamUrl(null);
    setCameraState('idle');
    setError('');
    setShowSideResult(false);
    lastOutcomeKeyRef.current = null;
    clearSideResultTimer();
    try {
      const res = await fetch(`${API_URL}/scan/session/reset`, { method: 'POST' });
      if (res.ok) {
        const data: ScanStatusPayload = await res.json();
        setScanData(data);
      } else {
        setError('Could not reset the session. Check the backend and try again.');
      }
    } catch {
      setError('Could not reset the session. Check the backend and try again.');
    } finally {
      setIsSessionResetting(false);
    }
  };

  const handleStreamLoad = (e: React.SyntheticEvent<HTMLImageElement>) => {
    setCameraState('live');
    setError('');
    const { naturalWidth, naturalHeight } = e.currentTarget;
    if (naturalWidth > 0 && naturalHeight > 0) {
      setAspectRatio({ w: naturalWidth, h: naturalHeight });
    }
  };

  const handleStreamError = () => {
    setStreamUrl(null);
    setCameraState('error');
    setError('Could not open the camera stream. Check the backend and try again.');
  };

  const isLive = cameraState === 'live';
  const isScanningActive = cameraState === 'connecting' || cameraState === 'live';
  const showCenterSight = !isLive || !scanData.face_present;
  const activeOutcome = isLive ? scanData.outcome : null;

  const cameraStatusLabel =
    cameraState === 'live'
      ? 'Live'
      : cameraState === 'connecting'
        ? 'Connecting…'
        : cameraState === 'error'
          ? 'Disconnected'
          : 'Idle';

  return (
    <section className="hadir-scan-page">
      <div className="hadir-scan-container">
        <div className="hadir-scan-layout">
          {/* Left / Primary: Live Camera Feed (~2/3 desktop, first on mobile) */}
          <div className="hadir-scan-camera-card">
            <div
              className="hadir-scan-camera-zone"
              style={{ aspectRatio: `${aspectRatio.w} / ${aspectRatio.h}` }}
            >
              {streamUrl && (
                <img
                  className="hadir-scan-camera-feed"
                  src={streamUrl}
                  alt="Hadir live recognition feed"
                  onLoad={handleStreamLoad}
                  onError={handleStreamError}
                />
              )}

              {/* Idle / Error placeholder */}
              {!streamUrl && (
                <div className="hadir-scan-placeholder">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                    <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
                    <circle cx="12" cy="13" r="4" />
                  </svg>
                  <span>
                    {cameraState === 'error' ? 'Camera stream unavailable' : 'Camera is idle'}
                  </span>
                </div>
              )}

              {/* Centered L-shaped framing guide (hidden once OpenCV detects a face) */}
              {showCenterSight && (
                <div className="hadir-scan-sight-guide" aria-hidden="true">
                  <div className="hadir-scan-sight-box">
                    <span className="hadir-scan-corner tl" />
                    <span className="hadir-scan-corner tr" />
                    <span className="hadir-scan-corner bl" />
                    <span className="hadir-scan-corner br" />
                  </div>
                </div>
              )}

              {/* Short camera prompt while waiting for a face */}
              {isLive && !scanData.face_present && !activeOutcome && (
                <div className="hadir-scan-prompt-pill">
                  <span>Look at the camera.</span>
                </div>
              )}

              {/* High-contrast bottom outcome banner inside the live feed */}
              {activeOutcome === 'recorded' && scanData.saved && (
                <div className="hadir-scan-outcome-banner is-recorded" role="status">
                  <span className="hadir-scan-outcome-icon" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="20 6 9 17 4 12" />
                    </svg>
                  </span>
                  <div className="hadir-scan-outcome-text">
                    <strong>✓ Attendance recorded</strong>
                    <span>
                      {scanData.student_name}
                      {scanData.time ? ` • ${scanData.time}` : ''}
                    </span>
                  </div>
                </div>
              )}

              {activeOutcome === 'duplicate' && (
                <div className="hadir-scan-outcome-banner is-duplicate" role="status">
                  <span className="hadir-scan-outcome-icon" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                      <circle cx="12" cy="12" r="10" />
                      <polyline points="12 6 12 12 16 14" />
                    </svg>
                  </span>
                  <div className="hadir-scan-outcome-text">
                    <strong>Already checked in</strong>
                    <span>
                      {scanData.student_name ? `${scanData.student_name} • ` : ''}
                      Original time: {scanData.original_time || scanData.time || '—'}
                    </span>
                  </div>
                </div>
              )}

              {activeOutcome === 'unknown' && (
                <div className="hadir-scan-outcome-banner is-unknown" role="alert">
                  <span className="hadir-scan-outcome-icon" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                      <circle cx="12" cy="12" r="10" />
                      <line x1="15" y1="9" x2="9" y2="15" />
                      <line x1="9" y1="9" x2="15" y2="15" />
                    </svg>
                  </span>
                  <div className="hadir-scan-outcome-text">
                    <strong>Face not recognized</strong>
                    <span>Unable to verify identity</span>
                  </div>
                  <button
                    type="button"
                    className="hadir-scan-retry-btn"
                    onClick={handleTryAgain}
                    disabled={isResetting}
                  >
                    {isResetting ? 'Resetting…' : 'Try again'}
                  </button>
                </div>
              )}
            </div>

            {error && (
              <p className="hadir-scan-error-msg" role="alert">
                {error}
              </p>
            )}
          </div>

          {/* Right / Compact Side Panel (~1/3 desktop, underneath on mobile) */}
          <aside className="hadir-scan-side-panel">
            <div className="hadir-scan-panel-head">
              <div className="hadir-scan-panel-title-wrap">
                <span className="hadir-scan-live-dot" data-status={cameraState} />
                <h1 className="hadir-scan-panel-title">Attendance session</h1>
              </div>
              <span className="hadir-scan-status-pill" data-status={cameraState}>
                {cameraStatusLabel}
              </span>
            </div>

            <div className="hadir-scan-meta-list">
              {scanData.session_name && (
                <div className="hadir-scan-meta-row">
                  <span className="hadir-scan-meta-label">Session</span>
                  <span className="hadir-scan-meta-value">{scanData.session_name}</span>
                </div>
              )}
              <div className="hadir-scan-meta-row">
                <span className="hadir-scan-meta-label">Date</span>
                <span className="hadir-scan-meta-value">{formatTodayDate()}</span>
              </div>
              <div className="hadir-scan-meta-row">
                <span className="hadir-scan-meta-label">Camera status</span>
                <span className="hadir-scan-meta-value" data-status={cameraState}>
                  {cameraStatusLabel}
                </span>
              </div>
            </div>

            {!isScanningActive && (
              <p className="hadir-scan-idle-instruction">
                Position your face inside the frame to check in.
              </p>
            )}

            {/* Momentary result date & hour in the side panel */}
            {showSideResult && scanData.outcome && (
              <div className={`hadir-scan-side-result is-${scanData.outcome}`}>
                <div className="hadir-scan-side-result-header">
                  <strong>
                    {scanData.outcome === 'recorded' && scanData.saved
                      ? '✓ Attendance recorded'
                      : scanData.outcome === 'duplicate'
                        ? 'Already checked in'
                        : 'Face not recognized'}
                  </strong>
                  {scanData.student_name && (
                    <span className="hadir-scan-side-result-name">{scanData.student_name}</span>
                  )}
                </div>
                <div className="hadir-scan-side-result-time">
                  <div>
                    <span className="hadir-scan-meta-label">Date</span>
                    <span className="hadir-scan-mono">{scanData.date || '—'}</span>
                  </div>
                  <div>
                    <span className="hadir-scan-meta-label">Hour</span>
                    <span className="hadir-scan-mono">
                      {scanData.outcome === 'duplicate'
                        ? scanData.original_time || scanData.time || '—'
                        : scanData.time || '—'}
                    </span>
                  </div>
                </div>
              </div>
            )}

            <div className="hadir-scan-panel-actions">
              {!isScanningActive ? (
                <button
                  type="button"
                  className="hadir-btn-minimal-primary hadir-scan-control-btn"
                  onClick={startScan}
                >
                  Start scan
                </button>
              ) : (
                <button
                  type="button"
                  className="hadir-btn-minimal-secondary hadir-scan-stop-btn hadir-scan-control-btn"
                  onClick={stopScan}
                >
                  Stop scan
                </button>
              )}
              <button
                type="button"
                className="hadir-btn-minimal-secondary hadir-scan-reset-btn"
                onClick={handleSessionReset}
                disabled={isSessionResetting}
              >
                {isSessionResetting ? 'Resetting…' : 'Reset'}
              </button>
            </div>
          </aside>
        </div>
      </div>
    </section>
  );
};
