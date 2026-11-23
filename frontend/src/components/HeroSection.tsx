import React from 'react';
import { HeroScene } from './HeroScene';
import { HeroText } from './HeroText';

export const HeroSection: React.FC = () => {
  return (
    <section className="hadir-hero-section">
      <div className="hadir-hero-container">
        {/* Left half: Animated scene containing black smoke, portraits, and white focus brackets */}
        <div className="hadir-hero-scene-column">
          <HeroScene />
        </div>

        {/* Right half: Stays still with headline and subtitle */}
        <div className="hadir-hero-content-column">
          <HeroText />
        </div>
      </div>
    </section>
  );
};
