import { motion, AnimatePresence } from 'framer-motion'
import { useNavigate, useLocation } from 'react-router-dom'
import { Plus, MessageSquare, Settings, ChevronLeft, ChevronRight, Trash2, Layers, Star, Laptop, Gamepad2, Film, Briefcase, Tv, GraduationCap, Sliders, Home } from 'lucide-react'
import { useState } from 'react'
import { useUIStore } from '../../store/uiStore'
import { useChatStore } from '../../store/chatStore'
import { useWorkspaceStore } from '../../store/workspaceStore'

const S = {
  wrap: (open: boolean): React.CSSProperties => ({
    width: '100%', height: '100%',
    background: '#111',
    borderRight: '1px solid #1e1e1e',
    display: 'flex', flexDirection: 'column',
    overflow: 'hidden',
  }),
  header: (): React.CSSProperties => ({
    padding: '12px 10px 8px',
    display: 'flex', alignItems: 'center', gap: 8,
    flexShrink: 0,
  }),
  dot: (): React.CSSProperties => ({
    width: 22, height: 22, borderRadius: '50%', flexShrink: 0,
    background: 'radial-gradient(circle at 40% 35%, #fff, #888)',
  }),
  newBtn: (open: boolean): React.CSSProperties => ({
    display: 'flex', alignItems: 'center', gap: 7,
    padding: open ? '7px 10px' : '7px',
    margin: '0 8px 8px',
    background: '#1a1a1a', borderWidth: 1, borderStyle: 'solid', borderColor: '#2a2a2a',
    borderRadius: 8, cursor: 'pointer', color: '#ccc',
    fontSize: 12, fontWeight: 500, transition: 'all 0.15s',
    justifyContent: open ? 'flex-start' : 'center',
  }),
  listLabel: (): React.CSSProperties => ({
    padding: '2px 12px 4px',
    fontSize: 10, fontWeight: 600, color: '#444',
    textTransform: 'uppercase', letterSpacing: '0.08em',
  }),
  chatItem: (active: boolean): React.CSSProperties => ({
    display: 'flex', alignItems: 'center', gap: 8,
    padding: '7px 10px', margin: '0 6px 2px',
    borderRadius: 8, cursor: 'pointer',
    background: active ? '#1e1e1e' : 'transparent',
    borderWidth: 1, borderStyle: 'solid', borderColor: active ? '#2a2a2a' : 'transparent',
    transition: 'all 0.15s',
  }),
  chatTitle: (): React.CSSProperties => ({
    flex: 1, fontSize: 12, color: '#bbb',
    overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
    minWidth: 0,
  }),
  navItem: (active: boolean): React.CSSProperties => ({
    display: 'flex', alignItems: 'center', gap: 8,
    padding: '7px 10px', margin: '0 6px 2px',
    borderRadius: 8, cursor: 'pointer',
    background: 'transparent', borderWidth: 1, borderStyle: 'solid', borderColor: 'transparent',
    color: active ? '#ccc' : '#666',
    fontSize: 12, fontWeight: 500, transition: 'all 0.15s',
  }),
  toggleBtn: (): React.CSSProperties => ({
    width: 20, height: 20, borderRadius: 5,
    background: '#1a1a1a', borderWidth: 1, borderStyle: 'solid', borderColor: '#2a2a2a',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    cursor: 'pointer', color: '#666', flexShrink: 0,
  }),
}

export default function Sidebar() {
  const { sidebarOpen, toggleSidebar } = useUIStore()
  const { sessions, activeChatId, createSession, setActiveChat, deleteSession } = useChatStore()
  const [hovered, setHovered] = useState<string | null>(null)
  const navigate = useNavigate()
  const location = useLocation()

  const { workspaces, selectedWorkspaceId, selectWorkspace, createWorkspace } = useWorkspaceStore()
  const favorites = workspaces.filter(w => w.favorite)
  const recents = workspaces.filter(w => w.lastUsed).sort((a, b) => (b.lastUsed || 0) - (a.lastUsed || 0)).slice(0, 3)

  const getCategoryIcon = (category: string, size = 12) => {
    switch (category) {
      case 'Coding': return <Laptop size={size} />
      case 'Gaming': return <Gamepad2 size={size} />
      case 'Video Editing': return <Film size={size} />
      case 'Office': return <Briefcase size={size} />
      case 'Streaming': return <Tv size={size} />
      case 'Study': return <GraduationCap size={size} />
      default: return <Sliders size={size} />
    }
  }

  const handleNewChat = () => {
    const id = createSession()
    navigate(`/chat/${id}`)
  }

  return (
    <div style={S.wrap(sidebarOpen)}>
      {/* Header row */}
      <div style={{ ...S.header(), justifyContent: sidebarOpen ? 'flex-start' : 'center', padding: sidebarOpen ? '12px 10px 8px' : '12px 0 8px' }}>
        {/* Clickable Luna AI home button */}
        <div
          id="btn-home"
          onClick={() => { setActiveChat(null); navigate('/') }}
          onMouseEnter={e => { (e.currentTarget as HTMLDivElement).style.opacity = '0.8' }}
          onMouseLeave={e => { (e.currentTarget as HTMLDivElement).style.opacity = '1' }}
          style={{
            display: 'flex', alignItems: 'center', gap: 8,
            cursor: 'pointer', flex: sidebarOpen ? 1 : undefined,
            transition: 'opacity 0.15s',
          }}
          title="Go to Home"
        >
          {sidebarOpen ? (
            <>
              <div style={S.dot()} />
              <span style={{ fontSize: 13, fontWeight: 600, color: '#e0e0e0', whiteSpace: 'nowrap' }}>
                Luna AI
              </span>
            </>
          ) : (
            <Home size={16} color="#e0e0e0" style={{ flexShrink: 0 }} />
          )}
        </div>
        <button
          id="btn-sidebar-toggle"
          onClick={toggleSidebar}
          style={S.toggleBtn()}
          onMouseEnter={e => { (e.currentTarget as HTMLButtonElement).style.color = '#aaa' }}
          onMouseLeave={e => { (e.currentTarget as HTMLButtonElement).style.color = '#666' }}
          title={sidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
        >
          {sidebarOpen ? <ChevronLeft size={12} strokeWidth={2.5} /> : <ChevronRight size={12} strokeWidth={2.5} />}
        </button>
      </div>

      {/* New Chat */}
      <button
        id="btn-new-chat"
        onClick={handleNewChat}
        style={S.newBtn(sidebarOpen)}
        onMouseEnter={e => { (e.currentTarget as HTMLButtonElement).style.background = '#222'; (e.currentTarget as HTMLButtonElement).style.borderColor = '#333' }}
        onMouseLeave={e => { (e.currentTarget as HTMLButtonElement).style.background = '#1a1a1a'; (e.currentTarget as HTMLButtonElement).style.borderColor = '#2a2a2a' }}
      >
        <Plus size={14} strokeWidth={2.5} />
        {sidebarOpen && <span>New Chat</span>}
      </button>

      <div style={{ flex: 1, overflowY: 'auto', minHeight: 0 }}>
        {/* Chat history */}
        {sessions.length > 0 && sidebarOpen && (
          <div style={S.listLabel()}>Chats</div>
        )}

        {sessions.map(session => (
          <div
            key={session.id}
            style={{ position: 'relative' }}
            onMouseEnter={() => setHovered(session.id)}
            onMouseLeave={() => setHovered(null)}
          >
            <div
              onClick={() => { setActiveChat(session.id); navigate(`/chat/${session.id}`) }}
              style={{
                ...S.chatItem(activeChatId === session.id),
                ...(hovered === session.id && activeChatId !== session.id ? { background: '#181818', borderColor: '#252525' } : {}),
              }}
            >
              <MessageSquare size={13} style={{ color: '#555', flexShrink: 0 }} />
              {sidebarOpen && (
                <>
                  <span style={S.chatTitle()}>{session.title}</span>
                  {hovered === session.id && (
                    <button
                      onClick={e => { e.stopPropagation(); deleteSession(session.id); if (activeChatId === session.id) navigate('/') }}
                      style={{ padding: 3, borderRadius: 4, background: 'transparent', border: 'none', cursor: 'pointer', color: '#555', flexShrink: 0 }}
                      onMouseEnter={e => { (e.currentTarget as HTMLButtonElement).style.color = '#e55' }}
                      onMouseLeave={e => { (e.currentTarget as HTMLButtonElement).style.color = '#555' }}
                    >
                      <Trash2 size={11} />
                    </button>
                  )}
                </>
              )}
            </div>
          </div>
        ))}

        {sessions.length === 0 && sidebarOpen && (
          <div style={{ padding: '20px 14px', textAlign: 'center', color: '#3a3a3a', fontSize: 11 }}>
            No chats yet
          </div>
        )}

        {/* Workspaces Section */}
        <div style={{ marginTop: 16, borderTop: '1px solid #1a1a1a', paddingTop: 16 }}>
          {sidebarOpen ? (
            <>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 12px 6px' }}>
                <span style={{ fontSize: 10, fontWeight: 600, color: '#555', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Workspaces</span>
                <button
                  onClick={() => {
                    const newId = createWorkspace('New Workspace', 'Custom')
                    navigate('/workspaces')
                    selectWorkspace(newId)
                  }}
                  style={{
                    background: 'transparent', border: 'none', color: '#8b5cf6', cursor: 'pointer',
                    display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 2, borderRadius: 4,
                    transition: 'all 0.15s'
                  }}
                  onMouseEnter={e => { e.currentTarget.style.color = '#a78bfa'; e.currentTarget.style.background = '#221e2b' }}
                  onMouseLeave={e => { e.currentTarget.style.color = '#8b5cf6'; e.currentTarget.style.background = 'transparent' }}
                  title="Create Workspace"
                >
                  <Plus size={12} strokeWidth={2.5} />
                </button>
              </div>

              {/* Favorites list */}
              {favorites.length > 0 && (
                <div style={{ marginBottom: 10 }}>
                  <div style={{ padding: '2px 12px', fontSize: 9, fontWeight: 600, color: '#3c3c3c', textTransform: 'uppercase' }}>Favorites</div>
                  {favorites.map(ws => (
                    <div
                      key={ws.id}
                      onClick={() => { selectWorkspace(ws.id); navigate('/workspaces') }}
                      style={{
                        display: 'flex', alignItems: 'center', gap: 8, padding: '6px 10px', margin: '0 6px 2px', borderRadius: 8, cursor: 'pointer',
                        background: selectedWorkspaceId === ws.id ? '#1e1e1e' : 'transparent',
                        border: '1px solid', borderColor: selectedWorkspaceId === ws.id ? '#2a2a2a' : 'transparent',
                        transition: 'all 0.15s'
                      }}
                      onMouseEnter={e => { if (selectedWorkspaceId !== ws.id) e.currentTarget.style.background = '#151515' }}
                      onMouseLeave={e => { if (selectedWorkspaceId !== ws.id) e.currentTarget.style.background = 'transparent' }}
                    >
                      <span style={{ color: ws.theme === 'theme-matrix' ? '#00ff41' : ws.theme === 'theme-purple' ? '#a78bfa' : ws.theme === 'theme-midnight' ? '#60a5fa' : '#fff', flexShrink: 0, display: 'flex' }}>
                        {getCategoryIcon(ws.category, 12)}
                      </span>
                      <span style={{ flex: 1, fontSize: 11, color: '#aaa', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{ws.name}</span>
                      <Star size={9} fill="#eab308" stroke="none" />
                    </div>
                  ))}
                </div>
              )}

              {/* Recents list */}
              {recents.length > 0 && (
                <div>
                  <div style={{ padding: '2px 12px', fontSize: 9, fontWeight: 600, color: '#3c3c3c', textTransform: 'uppercase' }}>Recents</div>
                  {recents.map(ws => (
                    <div
                      key={ws.id}
                      onClick={() => { selectWorkspace(ws.id); navigate('/workspaces') }}
                      style={{
                        display: 'flex', alignItems: 'center', gap: 8, padding: '6px 10px', margin: '0 6px 2px', borderRadius: 8, cursor: 'pointer',
                        background: selectedWorkspaceId === ws.id ? '#1e1e1e' : 'transparent',
                        border: '1px solid', borderColor: selectedWorkspaceId === ws.id ? '#2a2a2a' : 'transparent',
                        transition: 'all 0.15s'
                      }}
                      onMouseEnter={e => { if (selectedWorkspaceId !== ws.id) e.currentTarget.style.background = '#151515' }}
                      onMouseLeave={e => { if (selectedWorkspaceId !== ws.id) e.currentTarget.style.background = 'transparent' }}
                    >
                      <span style={{ color: '#666', flexShrink: 0, display: 'flex' }}>
                        {getCategoryIcon(ws.category, 12)}
                      </span>
                      <span style={{ flex: 1, fontSize: 11, color: '#888', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{ws.name}</span>
                    </div>
                  ))}
                </div>
              )}

              {workspaces.length === 0 && (
                <div style={{ padding: '8px 12px', color: '#444', fontSize: 10, textAlign: 'center' }}>
                  No workspaces. Click the + to create one.
                </div>
              )}
            </>
          ) : (
            <div
              onClick={() => navigate('/workspaces')}
              style={{
                display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '10px 0', margin: '0 6px', borderRadius: 8, cursor: 'pointer',
                background: location.pathname === '/workspaces' ? '#1e1e1e' : 'transparent',
                border: '1px solid', borderColor: location.pathname === '/workspaces' ? '#2a2a2a' : 'transparent',
                color: location.pathname === '/workspaces' ? '#8b5cf6' : '#555', transition: 'all 0.15s'
              }}
              onMouseEnter={e => { if (location.pathname !== '/workspaces') e.currentTarget.style.color = '#8b5cf6' }}
              onMouseLeave={e => { if (location.pathname !== '/workspaces') e.currentTarget.style.color = '#555' }}
              title="Workspaces HUD"
            >
              <Layers size={16} />
            </div>
          )}
        </div>
      </div>

      {/* Bottom nav */}
      <div style={{ flexShrink: 0, borderTop: '1px solid #1e1e1e', padding: '6px 0' }}>
        <div
          id="nav-settings"
          onClick={() => navigate('/settings')}
          style={{
            ...S.navItem(location.pathname === '/settings'),
            ...(location.pathname === '/settings' ? { background: '#1a1a1a', borderColor: '#2a2a2a' } : {}),
          }}
          onMouseEnter={e => { if (location.pathname !== '/settings') (e.currentTarget as HTMLDivElement).style.background = '#181818' }}
          onMouseLeave={e => { if (location.pathname !== '/settings') (e.currentTarget as HTMLDivElement).style.background = 'transparent' }}
        >
          <Settings size={14} style={{ flexShrink: 0 }} />
          {sidebarOpen && <span>Settings</span>}
        </div>
      </div>
    </div>
  )
}
