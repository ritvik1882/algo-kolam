import React, { useState } from 'react';
import { motion } from 'framer-motion';
import type { SectionId } from '../App';

interface NavigationProps {
  activeSection: SectionId;
  setActiveSection: (sectionId: SectionId) => void;
}

const NavLink: React.FC<{
  sectionId: SectionId;
  activeSection: SectionId;
  setActiveSection: (sectionId: SectionId) => void;
  children: React.ReactNode;
  onClick?: () => void;
}> = ({ sectionId, activeSection, setActiveSection, children, onClick }) => {
  const handleClick = (e: React.MouseEvent<HTMLButtonElement>) => {
    e.preventDefault();
    setActiveSection(sectionId);
    if (onClick) onClick();
  };

  return (
    <motion.button
      onClick={handleClick}
      aria-current={activeSection === sectionId ? 'page' : undefined}
      className={`relative px-4 py-2 text-base font-medium transition-colors duration-300 ${
        activeSection === sectionId ? 'text-cyan-400' : 'text-slate-300 hover:text-cyan-400'
      }`}
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
    >
      <span className="relative z-10">{children}</span>
      {activeSection === sectionId && (
        <motion.div
          className="absolute bottom-0 left-0 right-0 h-0.5 bg-cyan-400"
          layoutId="active-nav-underline"
          transition={{ type: 'spring', stiffness: 380, damping: 30 }}
        />
      )}
    </motion.button>
  );
};

const Navigation: React.FC<NavigationProps> = ({ activeSection, setActiveSection }) => {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 bg-black/70 backdrop-blur-lg border-b border-cyan-500/20">
      <nav>
        <div className="container mx-auto px-6 py-4 flex justify-between items-center">
          <div className="flex items-center gap-2 text-2xl font-bold tracking-wider text-white">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" className="text-cyan-400">
                <path d="M12 2L14.5 9.5L22 12L14.5 14.5L12 22L9.5 14.5L2 12L9.5 9.5L12 2Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            AlgoKolam
          </div>
          <div className="hidden md:flex items-center space-x-2">
            <NavLink sectionId="home" activeSection={activeSection} setActiveSection={setActiveSection}>Home</NavLink>
            <NavLink sectionId="generator" activeSection={activeSection} setActiveSection={setActiveSection}>Generator</NavLink>
            <NavLink sectionId="about" activeSection={activeSection} setActiveSection={setActiveSection}>About</NavLink>
          </div>
          <div className="md:hidden">
            <button onClick={() => setIsOpen(!isOpen)} className="text-white focus:outline-none" aria-label="Toggle menu" aria-expanded={isOpen}>
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d={isOpen ? "M6 18L18 6M6 6l12 12" : "M4 6h16M4 12h16m-7 6h7"}></path>
              </svg>
            </button>
          </div>
        </div>
        {isOpen && (
          <motion.div 
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="md:hidden bg-black/90 border-t border-cyan-500/20"
          >
            <div className="px-2 pt-2 pb-3 space-y-1 sm:px-3 flex flex-col items-center">
              <NavLink sectionId="home" activeSection={activeSection} setActiveSection={setActiveSection} onClick={() => setIsOpen(false)}>Home</NavLink>
              <NavLink sectionId="generator" activeSection={activeSection} setActiveSection={setActiveSection} onClick={() => setIsOpen(false)}>Generator</NavLink>
              <NavLink sectionId="about" activeSection={activeSection} setActiveSection={setActiveSection} onClick={() => setIsOpen(false)}>About</NavLink>
            </div>
          </motion.div>
        )}
      </nav>
    </header>
  );
};

export default Navigation;