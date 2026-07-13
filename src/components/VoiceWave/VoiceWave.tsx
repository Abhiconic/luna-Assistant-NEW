import { useEffect, useRef } from 'react'

/** Canvas-based real-time audio waveform visualizer */
export default function VoiceWave() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const animFrameRef = useRef<number>(0)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const streamRef = useRef<MediaStream | null>(null)

  useEffect(() => {
    let audioCtx: AudioContext | null = null

    const start = async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        streamRef.current = stream
        audioCtx = new AudioContext()
        const source = audioCtx.createMediaStreamSource(stream)
        const analyser = audioCtx.createAnalyser()
        analyser.fftSize = 64
        source.connect(analyser)
        analyserRef.current = analyser
        draw()
      } catch {
        drawFallback()
      }
    }

    const draw = () => {
      const canvas = canvasRef.current
      if (!canvas) return
      const ctx = canvas.getContext('2d')!
      const analyser = analyserRef.current!
      const dataArray = new Uint8Array(analyser.frequencyBinCount)

      const render = () => {
        analyser.getByteFrequencyData(dataArray)
        ctx.clearRect(0, 0, canvas.width, canvas.height)

        const bars = 16
        const barWidth = canvas.width / bars - 2
        const cx = canvas.width / 2
        const cy = canvas.height / 2

        for (let i = 0; i < bars; i++) {
          const value = dataArray[i] / 255
          const barHeight = Math.max(3, value * cy * 1.8)
          const x = (i / bars) * canvas.width + barWidth / 2

          const gradient = ctx.createLinearGradient(0, cy - barHeight, 0, cy + barHeight)
          gradient.addColorStop(0, `rgba(159,103,255,${0.4 + value * 0.6})`)
          gradient.addColorStop(1, `rgba(6,182,212,${0.3 + value * 0.5})`)

          ctx.fillStyle = gradient
          ctx.beginPath()
          ctx.roundRect(x - barWidth / 2, cy - barHeight, barWidth, barHeight * 2, 3)
          ctx.fill()
        }

        animFrameRef.current = requestAnimationFrame(render)
      }

      render()
    }

    // Fallback animated bars when no mic permission
    const drawFallback = () => {
      const canvas = canvasRef.current
      if (!canvas) return
      const ctx = canvas.getContext('2d')!
      let t = 0

      const render = () => {
        ctx.clearRect(0, 0, canvas.width, canvas.height)
        const bars = 16
        const barWidth = canvas.width / bars - 2
        const cy = canvas.height / 2

        for (let i = 0; i < bars; i++) {
          const phase = (i / bars) * Math.PI * 2
          const value = (Math.sin(t + phase) + 1) / 2 * 0.5 + 0.1
          const barHeight = value * cy * 1.5
          const x = (i / bars) * canvas.width + barWidth / 2

          const gradient = ctx.createLinearGradient(0, cy - barHeight, 0, cy + barHeight)
          gradient.addColorStop(0, `rgba(159,103,255,${0.3 + value * 0.4})`)
          gradient.addColorStop(1, `rgba(6,182,212,0.3)`)

          ctx.fillStyle = gradient
          ctx.beginPath()
          ctx.roundRect(x - barWidth / 2, cy - barHeight, barWidth, barHeight * 2, 3)
          ctx.fill()
        }

        t += 0.06
        animFrameRef.current = requestAnimationFrame(render)
      }
      render()
    }

    start()

    return () => {
      cancelAnimationFrame(animFrameRef.current)
      streamRef.current?.getTracks().forEach((t) => t.stop())
      audioCtx?.close()
    }
  }, [])

  return (
    <canvas
      ref={canvasRef}
      width={200}
      height={48}
      style={{ imageRendering: 'pixelated' }}
    />
  )
}
