import { useState, memo } from 'react'
import { Copy, Check } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import CodeBlock from '../CodeBlock/CodeBlock'
import type { ChatMessage } from '../../store/chatStore'
import { useSettingsStore } from '../../store/settingsStore'

function ChatBubbleInner({ message }: { message: ChatMessage }) {
  const [copied, setCopied] = useState(false)
  const isUser = message.role === 'user'
  const { fontSize } = useSettingsStore()
  const baseSize = fontSize === 'sm' ? 12 : fontSize === 'lg' ? 15 : 13

  const handleCopy = async () => {
    await navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div style={{
      display: 'flex', gap: 12, padding: '16px 24px',
      flexDirection: isUser ? 'row-reverse' : 'row',
    }}>
      {/* Simple Avatar */}
      <div style={{
        width: 28, height: 28, borderRadius: '50%', flexShrink: 0,
        background: isUser ? '#333' : '#fff', color: isUser ? '#888' : '#000',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: 10, fontWeight: 600,
      }}>
        {isUser ? 'U' : 'L'}
      </div>

      {/* Bubble Content */}
      <div style={{
        display: 'flex', flexDirection: 'column',
        alignItems: isUser ? 'flex-end' : 'flex-start',
        maxWidth: '75%', position: 'relative'
      }}>
        <div className="selectable prose" style={{
          background: isUser ? '#222' : 'transparent',
          border: isUser ? '1px solid #333' : 'none',
          padding: isUser ? '10px 14px' : '6px 0',
          borderRadius: 8, color: '#e0e0e0', fontSize: baseSize,
        }}>
          {isUser ? (
            <p style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{message.content}</p>
          ) : (
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '')
                  const isBlock = String(children).includes('\n')
                  return isBlock || match ? (
                    <CodeBlock language={match?.[1] || 'text'} code={String(children).replace(/\n$/, '')} />
                  ) : (
                    <code {...props} className={className}>{children}</code>
                  )
                },
              }}
            >
              {message.content}
            </ReactMarkdown>
          )}
        </div>
        
        {/* Timestamp and Copy action */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4, flexDirection: isUser ? 'row-reverse' : 'row' }}>
          <span style={{ fontSize: 10, color: '#555' }}>
            {new Date(message.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </span>
          <button onClick={handleCopy} style={{
            background: 'transparent', border: 'none', color: '#666', cursor: 'pointer',
            display: 'flex', alignItems: 'center', padding: 2
          }} title="Copy">
            {copied ? <Check size={11} /> : <Copy size={11} />}
          </button>
        </div>
      </div>
    </div>
  )
}

export default memo(ChatBubbleInner, (prev, next) => {
  return prev.message.id === next.message.id
    && prev.message.content === next.message.content
    && prev.message.isStreaming === next.message.isStreaming
})
