import { Minus, Maximize2, Minimize2, X } from 'lucide-react'
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useChatStore } from '../../store/chatStore'

export default function TitleBar() {
  const [isMax, setIsMax] = useState(false)
  const navigate = useNavigate()
  const { setActiveChat } = useChatStore()

  const checkMax = async () => {
    if (window.electronAPI?.isMaximized) {
      setIsMax(await window.electronAPI.isMaximized())
    }
  }

  useEffect(() => { checkMax() }, [])

  const handleMaximize = () => {
    window.electronAPI?.maximize()
    setTimeout(checkMax, 120)
  }

  return (
    <div
      className="drag-region"
      style={{
        height: 38,
        display: 'flex',
        alignItems: 'center',
        background: '#0a0a0a',
        borderBottom: '1px solid #1e1e1e',
        flexShrink: 0,
        paddingLeft: 14,
        paddingRight: 6,
      }}
    >
      {/* App name */}
      <div 
        className="no-drag" 
        onClick={() => { setActiveChat(null); navigate('/') }}
        title="Go to Home"
        style={{ 
          display: 'flex', 
          alignItems: 'center', 
          gap: 8, 
          cursor: 'pointer',
          padding: '4px 6px',
          borderRadius: 6,
          transition: 'background 0.15s'
        }}
        onMouseEnter={e => { e.currentTarget.style.background = '#1a1a1a' }}
        onMouseLeave={e => { e.currentTarget.style.background = 'transparent' }}
      >
        {/* Sleek Luna AI logo */}
        <img 
          src="./LunaAI.png" 
          alt="Luna AI Logo" 
          draggable={false}
          style={{
            width: 18, 
            height: 18, 
            objectFit: 'contain',
            flexShrink: 0,
            userSelect: 'none',
            WebkitUserDrag: 'none'
          } as any} 
        />
        <span style={{ fontSize: 12, fontWeight: 600, color: '#e0e0e0', letterSpacing: '0.02em' }}>
          Luna AI
        </span>
      </div>

      {/* Spacer */}
      <div style={{ flex: 1 }} />

      {/* Window controls */}
      <div className="no-drag" style={{ display: 'flex', gap: 2 }}>
        {[
          { id: 'min', icon: <Minus size={11} strokeWidth={2} />, fn: () => window.electronAPI?.minimize() },
          { id: 'max', icon: isMax ? <Minimize2 size={11} strokeWidth={2} /> : <Maximize2 size={11} strokeWidth={2} />, fn: handleMaximize },
          { id: 'close', icon: <X size={11} strokeWidth={2} />, fn: () => window.electronAPI?.close(), danger: true },
        ].map(btn => (
          <button
            key={btn.id}
            id={`btn-${btn.id}`}
            onClick={btn.fn}
            style={{
              width: 32, height: 28,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              background: 'transparent', border: 'none', borderRadius: 6,
              color: '#666', cursor: 'pointer', transition: 'background 0.15s, color 0.15s',
            }}
            onMouseEnter={e => {
              (e.currentTarget as HTMLButtonElement).style.background = (btn as any).danger ? 'rgba(220,50,50,0.15)' : '#1e1e1e'
              ;(e.currentTarget as HTMLButtonElement).style.color = (btn as any).danger ? '#e55' : '#ccc'
            }}
            onMouseLeave={e => {
              (e.currentTarget as HTMLButtonElement).style.background = 'transparent'
              ;(e.currentTarget as HTMLButtonElement).style.color = '#666'
            }}
          >
            {btn.icon}
          </button>
        ))}
      </div>
    </div>
  )
}
