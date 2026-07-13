import { useState, useRef, useEffect, KeyboardEvent } from 'react'
import { Send, Terminal, Mic, MicOff } from 'lucide-react'
import { useSettingsStore } from '../../store/settingsStore'

// Add SpeechRecognition types
declare global {
  interface Window {
    SpeechRecognition: any;
    webkitSpeechRecognition: any;
  }
}

type Props = {
  onSend: (message: string) => void
  disabled?: boolean
  showSuggestions?: boolean
}

export default function PromptBar({ onSend, disabled }: Props) {
  const [value, setValue] = useState('')
  const [isFocused, setIsFocused] = useState(false)
  const [isListening, setIsListening] = useState(false)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const recognitionRef = useRef<any>(null)
  const finalTranscriptRef = useRef<string>('')
  const { sendOnEnter } = useSettingsStore()

  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 180)}px`
  }, [value])

  // Initialize Speech Recognition
  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (SpeechRecognition) {
      const recognition = new SpeechRecognition()
      recognition.continuous = false // Stop on silence to support auto-submit like Google Assistant
      recognition.interimResults = true
      recognition.lang = 'en-IN' // Optimized for Indian accent

      recognition.onresult = (event: any) => {
        let interimTranscript = ''
        let finalTranscript = ''
        for (let i = event.resultIndex; i < event.results.length; ++i) {
          const transcript = event.results[i][0].transcript
          if (event.results[i].isFinal) {
            finalTranscript += transcript
          } else {
            interimTranscript += transcript
          }
        }
        
        if (finalTranscript || interimTranscript) {
          setValue(finalTranscript + interimTranscript)
        }

        if (finalTranscript) {
          finalTranscriptRef.current = finalTranscript
        }
      }

      recognition.onerror = (event: any) => {
        console.error('Speech recognition error', event.error)
        setIsListening(false)
      }

      recognition.onend = () => {
        setIsListening(false)
        const finalTxt = finalTranscriptRef.current.trim()
        if (finalTxt) {
          onSend(finalTxt)
          setValue('')
          finalTranscriptRef.current = ''
        }
      }

      recognitionRef.current = recognition
    }
  }, [onSend])

  const toggleListen = () => {
    if (!recognitionRef.current) return
    if (isListening) {
      recognitionRef.current.stop()
    } else {
      finalTranscriptRef.current = '' // Reset final text before starting
      setValue('')
      recognitionRef.current.start()
      setIsListening(true)
    }
  }

  const handleSend = () => {
    if (!value.trim() || disabled) return
    
    // Stop listening if it was on
    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop()
      setIsListening(false)
    }

    onSend(value.trim())
    setValue('')
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (sendOnEnter && e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const hasContent = value.trim().length > 0

  return (
    <div style={{ padding: '16px 24px', flexShrink: 0 }}>
      <div
        style={{
          display: 'flex', alignItems: 'flex-end', gap: 8,
          background: '#111', border: isFocused ? '1px solid #555' : '1px solid #2a2a2a',
          borderRadius: 12, padding: '10px 14px', transition: 'border-color 0.15s',
        }}
      >
        <button 
          onClick={toggleListen}
          title={isListening ? "Stop listening" : "Start voice input"}
          style={{ 
            color: isListening ? '#ef4444' : '#555', paddingBottom: 4, flexShrink: 0,
            background: 'transparent', border: 'none', cursor: 'pointer' 
          }}
        >
          {isListening ? <MicOff size={16} /> : <Mic size={16} />}
        </button>

        <textarea
          ref={textareaRef}
          value={value}
          onChange={e => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          onFocus={() => setIsFocused(true)}
          onBlur={() => setIsFocused(false)}
          placeholder={isListening ? "Listening..." : "Command Luna..."}
          disabled={disabled}
          rows={1}
          style={{
            flex: 1, background: 'transparent', border: 'none', outline: 'none', resize: 'none',
            color: '#e0e0e0', fontSize: 13, lineHeight: '1.5', maxHeight: 180, fontFamily: 'Inter, sans-serif'
          }}
        />

        <button
          onClick={handleSend}
          disabled={!hasContent || disabled}
          style={{
            width: 28, height: 28, borderRadius: 6, display: 'flex', alignItems: 'center', justifyContent: 'center',
            background: hasContent && !disabled ? '#fff' : 'transparent',
            color: hasContent && !disabled ? '#000' : '#444',
            border: 'none', cursor: hasContent && !disabled ? 'pointer' : 'default', transition: 'all 0.15s'
          }}
        >
          <Send size={14} />
        </button>
      </div>

      <div style={{ textAlign: 'center', marginTop: 8, fontSize: 10, color: '#555' }}>
        {sendOnEnter ? 'Enter to send \u00B7 Shift+Enter for new line' : 'Click Send to submit'}
      </div>
    </div>
  )
}
