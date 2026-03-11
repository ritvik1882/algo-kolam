import React, { useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { MotionCanvasApp } from './motion/MotionCanvasApp';

const GeneratorPage: React.FC = () => {
  const containerRef = useRef<HTMLDivElement>(null);
  const appRef = useRef<MotionCanvasApp | null>(null);

  useEffect(() => {
    const currentContainer = containerRef.current;
    if (currentContainer) {
      // The GUI needs a specific parent to append to
      const guiContainer = document.createElement('div');
      guiContainer.style.position = 'absolute';
      guiContainer.style.top = '10px';
      guiContainer.style.right = '10px';
      guiContainer.style.zIndex = '10';
      currentContainer.appendChild(guiContainer);
      
      appRef.current = new MotionCanvasApp(currentContainer, guiContainer);
      appRef.current.init();
    }

    return () => {
      appRef.current?.destroy();
      appRef.current = null;
    };
  }, []);

  const handleNext = () => {
    appRef.current?.webgl?.next();
  };

  return (
    <div className="min-h-screen z-10 relative flex flex-col items-center justify-center p-4 py-24">
      <div className="w-full flex flex-col items-center justify-center max-w-4xl">
        <motion.div 
          className="w-full h-[70vh] max-h-[800px] bg-black/50 rounded-2xl border border-cyan-500/20 shadow-2xl shadow-cyan-900/30 relative"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.7 }}
        >
          <div ref={containerRef} className="w-full h-full rounded-lg overflow-hidden relative"></div>
        </motion.div>
        
        <motion.div 
          className="flex gap-4 font-sans mt-6"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
        >
          <motion.button
            onClick={handleNext}
            className="bg-cyan-500 text-black font-bold py-3 px-8 rounded-lg shadow-[0_0_15px_rgba(34,211,238,0.4)]"
            whileHover={{ scale: 1.02, y:-2, boxShadow: "0 0 25px rgba(34,211,238,0.6)" }}
            whileTap={{ scale: 0.98 }}
          >
            Next Pattern
          </motion.button>
        </motion.div>
      </div>
    </div>
  );
};

export default GeneratorPage;