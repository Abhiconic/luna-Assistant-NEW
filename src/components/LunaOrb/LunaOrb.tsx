import { motion } from 'framer-motion'
import { useUIStore } from '../../store/uiStore'

export default function LunaOrb({ size = 48 }: { size?: number }) {
  const { isThinking } = useUIStore()

  return (
    <div style={{ width: size, height: size, position: 'relative', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <motion.div
        animate={{
          scale: isThinking ? [1, 1.1, 1] : 1,
          opacity: isThinking ? [0.6, 1, 0.6] : 1,
        }}
        transition={isThinking ? { repeat: Infinity, duration: 1.5, ease: 'easeInOut' } : {}}
        style={{
          width: size * 0.8, height: size * 0.8, borderRadius: '50%',
          background: 'radial-gradient(circle at 35% 30%, #ffffff, #555555)',
          boxShadow: '0 4px 12px rgba(0,0,0,0.5)',
        }}
      />
    </div>
  )
}
