import { motion, AnimatePresence } from 'framer-motion'
import { useState, useEffect, useRef } from 'react'
import { Brain, Trash2, RefreshCw, X, Plus, Sparkles } from 'lucide-react'

type MemoryItem = { id: string; content: string; timestamp: number }

export default function MemoryPage() {
  const [memories, setMemories] = useState<MemoryItem[]>([])
  const [loading, setLoading] = useState(true)
  const [adding, setAdding] = useState(false)
  const [newFact, setNewFact] = useState('')
  const inputRef = useRef<HTMLInputElement>(null)

  const loadMemories = async () => {
    setLoading(true)
    try {
      const result = await window.electronAPI?.getMemory()
      setMemories(result?.data || [])
    } catch {
      setMemories([])
    }
    setLoading(false)
  }

  useEffect(() => { loadMemories() }, [])

  useEffect(() => {
    if (adding) inputRef.current?.focus()
  }, [adding])

  const handleDelete = async (id: string) => {
    await window.electronAPI?.deleteMemory(id)
    setMemories((m) => m.filter((item) => item.id !== id))
  }

  const handleClear = async () => {
    if (!window.confirm('Clear all memories? Luna will forget everything.')) return
    await window.electronAPI?.clearMemory()
    setMemories([])
  }

  const handleAddFact = async () => {
    const trimmed = newFact.trim()
    if (!trimmed) return
    const result = await window.electronAPI?.addMemory?.(trimmed)
    if (result?.success && result?.data) {
      setMemories((m) => [...m, result.data as MemoryItem])
    } else {
      // Optimistic fallback
      setMemories((m) => [...m, { id: `fact-${Date.now()}`, content: trimmed, timestamp: Date.now() }])
    }
    setNewFact('')
    setAdding(false)
  }

  return (
    <motion.div key="memory" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
      style={{ height: '100%', overflowY: 'auto', padding: '24px 32px' }}>
      <div style={{ maxWidth: 640, margin: '0 auto' }}>

        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24 }}>
          <div>
            <h1 style={{ fontSize: 20, fontWeight: 600, color: '#fff', display: 'flex', alignItems: 'center', gap: 8 }}>
              <Brain size={20} style={{ color: '#a855f7' }} /> Luna's Memory
            </h1>
            <p style={{ color: '#888', fontSize: 12, marginTop: 4 }}>
              {memories.length} thing{memories.length !== 1 ? 's' : ''} remembered · stored in ~/Luna_Memory/
            </p>
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            <button
              onClick={() => { setAdding(true) }}
              style={{ display: 'flex', alignItems: 'center', gap: 5, background: '#1a0a3a', color: '#c084fc',
                border: '1px solid #7c3aed', borderRadius: 8, padding: '6px 12px', fontSize: 12, cursor: 'pointer' }}
            >
              <Plus size={13} /> Add
            </button>
            <button
              onClick={loadMemories}
              style={{ display: 'flex', alignItems: 'center', gap: 5, background: '#111', color: '#888',
                border: '1px solid #2a2a2a', borderRadius: 8, padding: '6px 12px', fontSize: 12, cursor: 'pointer' }}
            >
              <RefreshCw size={13} /> Refresh
            </button>
            {memories.length > 0 && (
              <button
                onClick={handleClear}
                style={{ display: 'flex', alignItems: 'center', gap: 5, background: '#1a0a0a', color: '#ef4444',
                  border: '1px solid #7f1d1d', borderRadius: 8, padding: '6px 12px', fontSize: 12, cursor: 'pointer' }}
              >
                <Trash2 size={13} /> Clear All
              </button>
            )}
          </div>
        </div>

        {/* Add new fact panel */}
        <AnimatePresence>
          {adding && (
            <motion.div
              initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}
              style={{ marginBottom: 16, overflow: 'hidden' }}
            >
              <div style={{ background: '#111', border: '1px solid #7c3aed', borderRadius: 10, padding: '12px 14px',
                display: 'flex', gap: 8, alignItems: 'center' }}>
                <Sparkles size={14} style={{ color: '#a855f7', flexShrink: 0 }} />
                <input
                  ref={inputRef}
                  value={newFact}
                  onChange={(e) => setNewFact(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter') handleAddFact(); if (e.key === 'Escape') setAdding(false) }}
                  placeholder="e.g. User's name is Abhishek, prefers dark mode..."
                  style={{ flex: 1, background: 'transparent', border: 'none', outline: 'none', color: '#fff',
                    fontSize: 13 }}
                />
                <button
                  onClick={handleAddFact}
                  style={{ background: '#7c3aed', color: '#fff', border: 'none', borderRadius: 6,
                    padding: '5px 12px', fontSize: 12, cursor: 'pointer' }}
                >
                  Save
                </button>
                <button
                  onClick={() => { setAdding(false); setNewFact('') }}
                  style={{ background: 'transparent', border: 'none', color: '#666', cursor: 'pointer', padding: 4 }}
                >
                  <X size={14} />
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Content */}
        {loading ? (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: 200 }}>
            <div style={{ width: 28, height: 28, borderRadius: '50%', border: '2px solid #7c3aed',
              borderTopColor: 'transparent', animation: 'spin 0.8s linear infinite' }} />
          </div>
        ) : memories.length === 0 ? (
          <div style={{ background: '#111', border: '1px solid #1e1e1e', borderRadius: 12,
            padding: '48px 24px', display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center' }}>
            <Brain size={40} style={{ color: '#2a2a2a', marginBottom: 16 }} />
            <p style={{ color: '#666', fontSize: 14 }}>No memories stored yet.</p>
            <p style={{ color: '#444', fontSize: 12, marginTop: 6 }}>
              Luna learns from your conversations and remembers important facts.
            </p>
            <button
              onClick={() => setAdding(true)}
              style={{ marginTop: 16, background: '#1a0a3a', color: '#c084fc', border: '1px solid #7c3aed',
                borderRadius: 8, padding: '8px 16px', fontSize: 13, cursor: 'pointer' }}
            >
              Add a memory manually
            </button>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <AnimatePresence>
              {memories.map((item, idx) => (
                <motion.div
                  key={item.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, x: -20 }}
                  transition={{ delay: idx * 0.03 }}
                  style={{ background: '#111', border: '1px solid #1e1e1e', borderRadius: 10,
                    padding: '10px 14px', display: 'flex', alignItems: 'flex-start', gap: 10 }}
                  onMouseEnter={e => (e.currentTarget as HTMLElement).style.borderColor = '#2a2a2a'}
                  onMouseLeave={e => (e.currentTarget as HTMLElement).style.borderColor = '#1e1e1e'}
                >
                  <div style={{ width: 6, height: 6, borderRadius: '50%', background: '#7c3aed',
                    marginTop: 6, flexShrink: 0 }} />
                  <p style={{ flex: 1, fontSize: 13, color: '#e0e0e0', lineHeight: 1.5 }}>{item.content}</p>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0 }}>
                    <span style={{ fontSize: 10, color: '#555' }}>
                      {item.timestamp ? new Date(item.timestamp).toLocaleDateString('en-IN', {
                        day: 'numeric', month: 'short', year: '2-digit'
                      }) : ''}
                    </span>
                    <button
                      onClick={() => handleDelete(item.id)}
                      style={{ background: 'transparent', border: 'none', color: '#444', cursor: 'pointer',
                        padding: 4, borderRadius: 4, transition: 'color 0.15s' }}
                      onMouseEnter={e => (e.currentTarget as HTMLButtonElement).style.color = '#ef4444'}
                      onMouseLeave={e => (e.currentTarget as HTMLButtonElement).style.color = '#444'}
                    >
                      <X size={13} />
                    </button>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        )}

        <style>{`
          @keyframes spin { to { transform: rotate(360deg) } }
        `}</style>
      </div>
    </motion.div>
  )
}

