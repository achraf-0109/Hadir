import React from 'react';

export const Navbar: React.FC = () => {
  return (
    <header className="hadir-navbar">
      <div className="hadir-nav-container">
        {/* Brand Logo */}
        <div className="hadir-logo-wrap">
          <div className="hadir-logo-mark">
            <span className="hadir-logo-bracket-l"></span>
            <span className="hadir-logo-dot"></span>
            <span className="hadir-logo-bracket-r"></span>
          </div>
          <span className="hadir-brand-name">Hadir</span>
          <span className="hadir-version-tag">AI</span>
        </div>

        {/* Navigation Links */}
        <nav className="hadir-nav-links">
          <a href="#how-it-works" className="nav-link">Platform</a>
          <a href="#accuracy" className="nav-link">Accuracy</a>
          <a href="#institutions" className="nav-link">Campuses</a>
        </nav>

        {/* Minimalist Action Buttons */}
        <div className="hadir-nav-actions">
          <button className="hadir-nav-btn-ghost">Sign In</button>
          <button className="hadir-nav-btn-minimal">Book Demo</button>
        </div>
      </div>
    </header>
  );
};

