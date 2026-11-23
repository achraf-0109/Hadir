import React from 'react';
import './App.css';
import { Navbar } from './components/Navbar';
import { HeroSection } from './components/HeroSection';

function App() {
  return (
    <div className="hadir-app-root">
      <Navbar />
      <main>
        <HeroSection />
      </main>
    </div>
  );
}

export default App;
