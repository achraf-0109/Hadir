import React from 'react';
import './App.css';
import { Navbar } from './components/Navbar';
import { HeroSection } from './components/HeroSection';
import { TestimonialsSection } from './components/TestimonialsSection';

function App() {
  return (
    <div className="hadir-app-root">
      <Navbar />
      <main>
        <HeroSection />
        <TestimonialsSection />
      </main>
    </div>
  );
}

export default App;
