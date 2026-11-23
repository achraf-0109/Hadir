import React from 'react';
import Logo from "../assets/logo.png";

export const Navbar: React.FC = () => {
  return (
    <header className="hadir-navbar">
      <div className="hadir-nav-container">
        {/* Brand Logo */}
        <div className="hadir-logo-wrap">
          <img src={Logo} alt="Hadir" style={{ height: 40, width: "auto" }} />
        </div>

        {/* Navigation Links */}
        <nav className="hadir-nav-links">
          <a href="#how-it-works" className="nav-link">Home</a>
          <a href="#accuracy" className="nav-link">Scan</a>
        </nav>

        {/* Minimalist Action Buttons */}
        <div className="hadir-nav-actions">
          <button className="hadir-nav-btn-minimal">Book Demo</button>
        </div>
      </div>
    </header>
  );
};

