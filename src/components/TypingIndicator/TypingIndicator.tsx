import { motion } from 'framer-motion'

export default function TypingIndicator() {
  return (
    <div style={{ padding: '8px 24px', display: 'flex', gap: 6 }}>
      {[0, 1, 2].map((i) => (
        <motion.div
          key={i}
          animate={{ y: [0, -4, 0] }}
          transition={{ repeat: Infinity, duration: 0.8, delay: i * 0.15, ease: 'easeInOut' }}
          style={{ width: 6, height: 6, borderRadius: '50%', background: '#555' }}
        />
      ))}
    </div>
  )
}
