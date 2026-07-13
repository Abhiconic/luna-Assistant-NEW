import { useState } from 'react'
import { Copy, Check } from 'lucide-react'

type Props = {
  code: string
  language: string
}

export default function CodeBlock({ code, language }: Props) {
  const [copied, setCopied] = useState(false)

  const handleCopy = async () => {
    await navigator.clipboard.writeText(code)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div style={{ margin: '12px 0', border: '1px solid #333', borderRadius: 6, overflow: 'hidden', background: '#111' }}>
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '6px 12px', background: '#1a1a1a', borderBottom: '1px solid #333'
      }}>
        <span style={{ fontSize: 11, fontFamily: 'monospace', color: '#888' }}>{language}</span>
        <button
          onClick={handleCopy}
          style={{
            display: 'flex', alignItems: 'center', gap: 4, background: 'transparent',
            border: 'none', color: copied ? '#fff' : '#666', cursor: 'pointer', fontSize: 11
          }}
        >
          {copied ? <Check size={12} /> : <Copy size={12} />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre style={{ margin: 0, padding: 12, overflowX: 'auto' }}>
        <code style={{ fontFamily: 'monospace', fontSize: 12, color: '#ccc' }}>
          {code}
        </code>
      </pre>
    </div>
  )
}
