import React, { useState } from 'react';
import HomePage from './components/HomePage';
import GeneratorPage from './components/GeneratorPage';
import AboutPage from './components/AboutPage';
import Navigation from './components/Navigation';
import { AnimatePresence } from 'framer-motion';

export type SectionId = 'home' | 'generator' | 'about';

const App: React.FC = () => {
  const [activeSection, setActiveSection] = useState<SectionId>('home');

  const renderPage = () => {
    switch (activeSection) {
      case 'home':
        return <HomePage />;
      case 'generator':
        return <GeneratorPage />;
      case 'about':
        return <AboutPage />;
      default:
        return <HomePage />;
    }
  };

  return (
    <div className="bg-black text-slate-200">
      <Navigation activeSection={activeSection} setActiveSection={setActiveSection} />
      <main>
        <AnimatePresence mode="wait">
          {React.cloneElement(renderPage(), { key: activeSection })}
        </AnimatePresence>
      </main>
    </div>
  );
};

export default App;
