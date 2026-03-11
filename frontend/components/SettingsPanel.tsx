import React from 'react';
import { motion } from 'framer-motion';
import { KolamShape, KolamType } from '../types';
import type { KolamSettings } from '../types';

interface SettingsPanelProps {
  settings: KolamSettings;
  setSettings: React.Dispatch<React.SetStateAction<KolamSettings>>;
}

const SettingButton: React.FC<{
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}> = ({ active, onClick, children }) => {
  return (
    <motion.button
      onClick={onClick}
      className={`px-3 py-1.5 text-sm rounded-md transition-colors w-full capitalize ${
        active
          ? 'bg-cyan-500 text-black font-semibold shadow-[0_0_10px_rgba(34,211,238,0.4)]'
          : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
      }`}
      whileTap={{ scale: 0.95 }}
    >
      {children}
    </motion.button>
  );
};

const SettingsPanel: React.FC<SettingsPanelProps> = ({ settings, setSettings }) => {
  const PRESET_COLORS = ['#22D3EE', '#A78BFA', '#F472B6', '#34D399', '#FBBF24', '#818CF8', '#EC4899'];

  return (
    <motion.div
      className="w-full bg-black/30 backdrop-blur-sm border border-cyan-500/20 rounded-2xl p-4 sm:p-6 my-6 font-sans"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.1 }}
    >
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-4">
        {/* Shape */}
        <div className="space-y-2">
          <label className="text-sm font-medium text-slate-400 block mb-2">Shape</label>
          <div className="flex gap-2">
            {Object.values(KolamShape).map(shape => (
              <SettingButton key={shape} active={settings.shape === shape} onClick={() => setSettings(s => ({ ...s, shape }))}>
                {shape}
              </SettingButton>
            ))}
          </div>
        </div>
        {/* Type */}
        <div className="space-y-2">
          <label className="text-sm font-medium text-slate-400 block mb-2">Type</label>
          <div className="flex gap-2">
            {Object.values(KolamType).map(type => (
              <SettingButton key={type} active={settings.type === type} onClick={() => setSettings(s => ({ ...s, type }))}>
                {type}
              </SettingButton>
            ))}
          </div>
        </div>
        {/* Complexity */}
        <div className="space-y-2 sm:col-span-2 lg:col-span-1">
          <label htmlFor="complexity" className="text-sm font-medium text-slate-400 flex justify-between items-center mb-2">
            <span>Complexity</span>
            <span className="text-cyan-400 font-mono bg-slate-800 px-2 py-0.5 rounded text-xs">{settings.complexity}</span>
          </label>
          <input
            id="complexity"
            type="range"
            min="3"
            max="15"
            step="2"
            value={settings.complexity}
            onChange={(e) => setSettings(s => ({ ...s, complexity: parseInt(e.target.value, 10) }))}
            className="w-full h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-cyan-500"
          />
        </div>
        {/* Color */}
        <div className="space-y-2">
          <label className="text-sm font-medium text-slate-400 block mb-2">Color</label>
          <div className="flex items-center gap-2.5">
            <div className="relative w-8 h-8 rounded-md overflow-hidden border-2 border-slate-600 flex-shrink-0">
              <input
                type="color"
                value={settings.color}
                onChange={(e) => setSettings(s => ({ ...s, color: e.target.value }))}
                className="absolute -top-1 -left-1 w-12 h-12 cursor-pointer p-0 border-none bg-transparent"
                aria-label="Custom color picker"
              />
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              {PRESET_COLORS.map(color => (
                <motion.button
                  key={color}
                  onClick={() => setSettings(s => ({ ...s, color }))}
                  className={`w-5 h-5 rounded-full transition-transform ${settings.color.toUpperCase() === color.toUpperCase() ? 'ring-2 ring-offset-2 ring-offset-black ring-white' : 'ring-1 ring-white/20'}`}
                  style={{ backgroundColor: color }}
                  whileHover={{ scale: 1.2 }}
                  aria-label={`Set color to ${color}`}
                />
              ))}
            </div>
          </div>
        </div>
      </div>
    </motion.div>
  );
};

export default SettingsPanel;
