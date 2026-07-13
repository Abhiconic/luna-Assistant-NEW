import { useEffect, useRef } from 'react'

type Particle = {
  x: number
  y: number
  vx: number
  vy: number
  radius: number
  opacity: number
  color: string
  life: number
  maxLife: number
}

const COLORS = [
  'rgba(124, 58, 237,',   // purple
  'rgba(6, 182, 212,',    // cyan
  'rgba(79, 70, 229,',    // indigo
  'rgba(236, 72, 153,',   // pink
  'rgba(255, 255, 255,',  // white
]

function createParticle(w: number, h: number): Particle {
  const maxLife = 120 + Math.random() * 200
  return {
    x: Math.random() * w,
    y: Math.random() * h,
    vx: (Math.random() - 0.5) * 0.3,
    vy: -Math.random() * 0.4 - 0.1,
    radius: 0.5 + Math.random() * 1.5,
    opacity: 0,
    color: COLORS[Math.floor(Math.random() * COLORS.length)],
    life: 0,
    maxLife,
  }
}

/** Floating particle field background rendered on canvas */
export default function ParticleField() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const frameRef = useRef<number>(0)
  const particlesRef = useRef<Particle[]>([])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')!

    const resize = () => {
      canvas.width = window.innerWidth
      canvas.height = window.innerHeight
    }
    resize()
    window.addEventListener('resize', resize)

    // Initialize 60 particles
    const COUNT = 60
    for (let i = 0; i < COUNT; i++) {
      const p = createParticle(canvas.width, canvas.height)
      p.life = Math.random() * p.maxLife // Stagger initial positions
      particlesRef.current.push(p)
    }

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height)

      particlesRef.current.forEach((p, i) => {
        p.life++
        p.x += p.vx
        p.y += p.vy

        // Fade in/out
        const progress = p.life / p.maxLife
        p.opacity = progress < 0.1
          ? progress / 0.1
          : progress > 0.8
          ? (1 - progress) / 0.2
          : 0.4

        // Draw particle
        ctx.beginPath()
        ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2)
        ctx.fillStyle = `${p.color}${p.opacity.toFixed(2)})`
        ctx.fill()

        // Glow effect for larger particles
        if (p.radius > 1.2) {
          ctx.beginPath()
          ctx.arc(p.x, p.y, p.radius * 2.5, 0, Math.PI * 2)
          ctx.fillStyle = `${p.color}${(p.opacity * 0.15).toFixed(2)})`
          ctx.fill()
        }

        // Respawn when life ends or particle goes offscreen
        if (p.life >= p.maxLife || p.y < -10 || p.x < -10 || p.x > canvas.width + 10) {
          particlesRef.current[i] = createParticle(canvas.width, canvas.height)
        }
      })

      frameRef.current = requestAnimationFrame(render)
    }

    render()

    return () => {
      window.removeEventListener('resize', resize)
      cancelAnimationFrame(frameRef.current)
      particlesRef.current = []
    }
  }, [])

  return (
    <canvas
      ref={canvasRef}
      style={{
        position: 'fixed',
        inset: 0,
        width: '100%',
        height: '100%',
        pointerEvents: 'none',
        zIndex: 0,
        opacity: 0.7,
      }}
    />
  )
}
