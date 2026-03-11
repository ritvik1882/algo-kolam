import React, { useEffect } from 'react';
import { motion } from 'framer-motion';

// Add particlesJS to the window interface for TypeScript
declare global {
  interface Window {
    particlesJS: (id: string, config: any) => void;
  }
}

const HomePage: React.FC = () => {

  useEffect(() => {
    // Check if particles.js is loaded
    if (typeof window.particlesJS === 'function') {
      window.particlesJS("particles-js", {
        "particles": {
          "number": {
            "value": 125,
            "density": {
              "enable": true,
              "value_area": 800
            }
          },
          "color": {
            "value": "#ffffff"
          },
          "shape": {
            "type": "edge",
            "stroke": {
              "width": 0,
              "color": "#000000"
            },
            "polygon": {
              "nb_sides": 5
            }
          },
          "opacity": {
            "value": 0.4,
            "random": false,
            "anim": {
              "enable": false
            }
          },
          "size": {
            "value": 2,
            "random": true,
            "anim": {
              "enable": false
            }
          },
          "line_linked": {
            "enable": true,
            "distance": 224,
            "color": "#ffffff",
            "opacity": 0.5,
            "width": 1.3
          },
          "move": {
            "enable": true,
            "speed": 2,
            "direction": "none",
            "random": false,
            "straight": false,
            "out_mode": "out",
            "bounce": false
          }
        },
        "interactivity": {
          "detect_on": "canvas",
          "events": {
            "onhover": {
              "enable": true,
              "mode": "repulse"
            },
            "onclick": {
              "enable": true,
              "mode": "push"
            },
            "resize": true
          },
          "modes": {
            "repulse": {
              "distance": 100,
              "duration": 0.4
            },
            "push": {
              "particles_nb": 4
            }
          }
        },
        "retina_detect": true
      });
    }
  }, []);

  return (
    <div className="relative min-h-screen flex items-center justify-center overflow-hidden">
      <div 
        id="particles-js" 
        className="fixed top-0 left-0 w-full h-full z-0"
        style={{ background: 'linear-gradient(135deg, black , black, black)' }}
      />
      <motion.div
        className="relative z-10 w-[90vw] max-w-4xl text-center text-white select-none"
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 2, ease: 'easeOut' }}
      >
        <a href="/" style={{ textDecoration: 'none', color: 'inherit' }}>
          <h1 className="text-4xl md:text-6xl font-bold tracking-[0.05em] uppercase mb-[0.3em] [text-shadow:_0_0_10px_rgba(255,255,255,0.7)]">
            Algokolam
            <br />
            <span className="text-xl md:text-2xl font-light tracking-[0.1em] uppercase text-[#a0c4ff] [text-shadow:_0_0_8px_#a0c4ff]">
              Where Ancient Artistry Meets Modern Algorithms
            </span>
          </h1>
        </a>
      </motion.div>
    </div>
  );
};

export default HomePage;