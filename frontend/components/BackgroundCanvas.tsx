import React, { useRef, useEffect } from 'react';

const BackgroundCanvas: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animationFrameId = useRef<number | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const container = canvas.parentElement;
    if (!container) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    let width = container.clientWidth;
    let height = container.clientHeight;
    
    const setCanvasDimensions = () => {
        width = container.clientWidth;
        height = container.clientHeight;
        const dpr = window.devicePixelRatio || 1;
        canvas.width = width * dpr;
        canvas.height = height * dpr;
        canvas.style.width = `${width}px`;
        canvas.style.height = `${height}px`;
        ctx.scale(dpr, dpr);
    };

    const PARTICLE_COUNT = 3000;
    const particles: {
      startX: number;
      startY: number;
      theta: number; // Represents the particle's base position from 0 to 2*PI
    }[] = [];

    const config = {
      fadeInTime: 4000, // 4 seconds for particles to converge
      speed: 0.00005,
      color: 'rgba(34, 211, 238, 0.5)', // Neon blue (cyan-400)
      particleRadius: 0.8,
      backgroundColor: '#000000', // Black
    };

    const initParticles = () => {
      particles.length = 0;
      for (let i = 0; i < PARTICLE_COUNT; i++) {
        particles.push({
          startX: Math.random() * width,
          startY: Math.random() * height,
          theta: (i / PARTICLE_COUNT) * Math.PI * 2,
        });
      }
    };
    
    let startTime: number | null = null;
    
    const animate = (timestamp: number) => {
      if (!startTime) {
        startTime = timestamp;
      }
      const elapsedTime = timestamp - startTime;
      const time = timestamp * config.speed;
      
      ctx.fillStyle = config.backgroundColor;
      ctx.fillRect(0, 0, width, height);
      
      ctx.fillStyle = config.color;

      const centerX = width / 2;
      const centerY = height / 2;
      const maxRadius = Math.min(width, height) * 0.46;

      for (const p of particles) {
        const { theta } = p;
        
        // --- Generative Floral Kolam Equations ---
        const slowTime = time * 0.5;
        
        const dynamicPetalFactor = Math.sin(time * 0.2) * 2 + 16;
        const baseRadius = (1 + Math.cos(theta * dynamicPetalFactor)) / 2;
        const undulation = Math.sin(theta * dynamicPetalFactor * 2 + slowTime) * 0.1;
        const breath = Math.sin(slowTime * 0.9) * 0.2 + 0.85;
        const radius = maxRadius * (baseRadius + undulation) * breath;

        const swirlAngle = slowTime * 0.3;
        const finalAngle = theta + swirlAngle;
        
        const xComponent = Math.cos(finalAngle) * radius;
        const yComponent = Math.sin(finalAngle) * radius;
        
        const targetX = centerX + xComponent;
        const targetY = centerY + yComponent;

        let currentX = targetX;
        let currentY = targetY;

        if (elapsedTime < config.fadeInTime) {
          const progress = Math.min(1, elapsedTime / config.fadeInTime);
          const easeProgress = 1 - Math.pow(1 - progress, 4); 
          currentX = p.startX + (targetX - p.startX) * easeProgress;
          currentY = p.startY + (targetY - p.startY) * easeProgress;
        }

        ctx.beginPath();
        ctx.arc(currentX, currentY, config.particleRadius, 0, Math.PI * 2);
        ctx.fill();
      }

      animationFrameId.current = requestAnimationFrame(animate);
    };
    
    const handleResize = () => {
        setCanvasDimensions();
        startTime = null;
        initParticles();
    };

    window.addEventListener('resize', handleResize);
    setCanvasDimensions();
    initParticles();
    animate(performance.now());
    
    return () => {
      if (animationFrameId.current) {
        cancelAnimationFrame(animationFrameId.current);
      }
      window.removeEventListener('resize', handleResize);
    };
  }, []);

  return <canvas ref={canvasRef} className="w-full h-full" />;
};

export default BackgroundCanvas;