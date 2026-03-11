import React from 'react';
import { motion, Variants } from 'framer-motion';

const aboutContent = [
    {
        title: "A Timeless Tradition",
        text: "Kolam is a traditional form of geometric drawing that originates from Southern India. It is a daily ritual practiced by millions of women, who create intricate patterns on the thresholds of their homes using rice flour. These designs are more than just decoration; they are a form of prayer, a welcome to guests, and a symbol of harmony and prosperity."
    },
    {
        title: "Cultural Significance",
        text: "The art of Kolam is deeply embedded in the cultural fabric of the community. Each pattern, often created from memory, is built around a grid of dots and consists of one or more continuous lines that weave around them. This unbroken line symbolizes the cyclical nature of life, while the complex symmetry represents the mathematical order of the universe. It is a practice that fosters mindfulness, creativity, and a connection to tradition."
    },
    {
        title: "Technology Meets Art",
        text: "AlgoKolam is a project born from a passion for both cultural heritage and computational art. By translating the principles of Kolam into algorithms, we create a new medium for this ancient practice. This digital canvas allows for infinite exploration of patterns, honoring the core concepts of symmetry, continuity, and geometric beauty to inspire a new generation."
    }
];

const AboutCard: React.FC<{ title: string; text: string; variants: Variants }> = ({ title, text, variants }) => (
    <motion.div 
        variants={variants}
        whileHover={{
            scale: 1.05,
            y: -10,
            boxShadow: "0px 0px 20px rgba(34, 211, 238, 0.5)"
        }}
        transition={{ type: "spring", stiffness: 300, damping: 20 }}
        className="bg-black/30 backdrop-blur-sm border border-cyan-500/30 rounded-2xl p-6 sm:p-8 flex flex-col h-full cursor-default"
    >
        <h2 className="text-3xl font-semibold text-cyan-400 mb-4">{title}</h2>
        <p className="text-slate-300 leading-relaxed font-sans text-base">
            {text}
        </p>
    </motion.div>
);


const AboutPage: React.FC = () => {
  const containerVariants: Variants = {
    hidden: {},
    visible: {
      transition: {
        delayChildren: 0.2,
        staggerChildren: 0.2,
      },
    },
    exit: {
        transition: {
            staggerChildren: 0.1,
            staggerDirection: -1,
        }
    }
  };

  const itemVariants: Variants = {
    hidden: { opacity: 0, scale: 0.5 },
    visible: {
      opacity: 1,
      scale: 1,
      transition: {
        type: "spring",
        stiffness: 260,
        damping: 20,
      },
    },
    exit: {
        opacity: 0,
        scale: 0.5,
        transition: {
            duration: 0.2,
            ease: "easeOut"
        }
    }
  };
  
  const headingVariants: Variants = {
      hidden: { opacity: 0, scale: 0.8 },
      visible: {
          opacity: 1,
          scale: 1,
          transition: {
              type: 'spring', stiffness: 260, damping: 20, delay: 0.1
          }
      },
      exit: {
          opacity: 0,
          scale: 0.8,
          transition: {
              duration: 0.2,
              ease: "easeOut"
          }
      }
  }

  return (
    <motion.div
        className="min-h-screen z-10 relative flex flex-col items-center justify-center p-4 lg:p-8 py-24"
        initial="hidden"
        animate="visible"
        exit="exit"
    >
        <motion.h1 
            variants={headingVariants}
            className="text-5xl font-bold text-center mb-12 text-white"
        >
            About Kolam
        </motion.h1>
        
        <motion.div
            variants={containerVariants}
            className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl w-full"
        >
            {aboutContent.map((item, index) => (
                <AboutCard key={index} title={item.title} text={item.text} variants={itemVariants} />
            ))}
        </motion.div>
    </motion.div>
  );
};

export default AboutPage;