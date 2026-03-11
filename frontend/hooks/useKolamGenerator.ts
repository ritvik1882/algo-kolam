import { useRef, useCallback } from 'react';
import { KolamShape, KolamType } from '../types';
import type { KolamSettings } from '../types';

export const useKolamGenerator = (
  canvasRef: React.RefObject<HTMLCanvasElement>,
  settings: KolamSettings
) => {
  const { shape, type, complexity, color } = settings;
  const animationFrameId = useRef<number | null>(null);

  const generate = useCallback(() => {
    if (animationFrameId.current) {
      cancelAnimationFrame(animationFrameId.current);
    }
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const width = canvas.width;
    const height = canvas.height;
    const padding = width * 0.1;
    const gridSize = Math.floor(complexity / 2) * 2 + 1; // Ensure it's an odd number
    const stepX = (width - 2 * padding) / (gridSize - 1);
    const stepY = (height - 2 * padding) / (gridSize - 1);

    const points: { x: number; y: number }[] = [];
    const backgroundColor = '#000000'; // black
    
    // Clear canvas
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = backgroundColor;
    ctx.fillRect(0, 0, width, height);

    // Create point grid
    for (let i = 0; i < gridSize; i++) {
      for (let j = 0; j < gridSize; j++) {
        const x = padding + i * stepX;
        const y = padding + j * stepY;

        // Shape masking
        let inShape = true;
        if (shape === KolamShape.CIRCLE) {
          const dx = x - width / 2;
          const dy = y - height / 2;
          const radius = (width - 2 * padding) / 2;
          if (dx * dx + dy * dy > radius * radius) {
            inShape = false;
          }
        } else if (shape === KolamShape.RECTANGLE) {
           // Default is square-like grid, for rectangle we could adjust stepX/stepY
           // but for this implementation we'll keep it simple
        }

        if (inShape) {
          points.push({ x, y });
        }
      }
    }
    
    const draw = () => {
        ctx.fillStyle = backgroundColor;
        ctx.fillRect(0, 0, width, height);
        ctx.strokeStyle = color;
        ctx.fillStyle = color;
        ctx.lineWidth = Math.max(2, 6 - Math.floor(complexity / 3));
        ctx.lineCap = 'round';

        if (type === KolamType.DOTTED) {
            points.forEach(p => {
                ctx.beginPath();
                ctx.arc(p.x, p.y, ctx.lineWidth * 1.5, 0, Math.PI * 2);
                ctx.fill();
            });
        } else if (type === KolamType.LINES) {
            const time = Date.now() * 0.0005;
            for (let i = 0; i < points.length; i++) {
                for (let j = i + 1; j < points.length; j++) {
                    const p1 = points[i];
                    const p2 = points[j];
                    const dist = Math.sqrt(Math.pow(p1.x - p2.x, 2) + Math.pow(p1.y - p2.y, 2));

                    if (dist < stepX * 2.1 && dist > stepX * 0.5) {
                        ctx.beginPath();
                        ctx.moveTo(p1.x, p1.y);

                        const midX = (p1.x + p2.x) / 2;
                        const midY = (p1.y + p2.y) / 2;
                        const dx = p2.x - p1.x;
                        const dy = p2.y - p1.y;

                        const offset = Math.sin(dist / 30 + time) * stepX * 0.5;
                        const cpX = midX - dy * offset / dist;
                        const cpY = midY + dx * offset / dist;
                        
                        ctx.quadraticCurveTo(cpX, cpY, p2.x, p2.y);
                        ctx.stroke();
                    }
                }
            }
        }
    };
    
    if (type === KolamType.LINES) {
      const animate = () => {
          draw();
          animationFrameId.current = requestAnimationFrame(animate);
      };
      animate();
    } else {
      draw();
    }

  }, [canvasRef, shape, type, complexity, color]);
  
  return { generate };
};