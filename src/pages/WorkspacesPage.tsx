import React, { useEffect, useState, useRef, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Plus,
  Trash2,
  Star,
  Play,
  Layers,
  Laptop,
  Gamepad2,
  Film,
  Briefcase,
  Tv,
  GraduationCap,
  Sliders,
  FolderOpen,
  Globe,
  FileCode,
  ArrowUp,
  ArrowDown,
  Sparkles,
  RefreshCw,
  X,
  VolumeX,
  CheckCircle,
  Activity,
  PlusCircle,
  Pencil,
  Copy,
  ExternalLink,
  Volume2,
  ChevronUp,
  ChevronDown,
  Link,
  Trash
} from 'lucide-react'
import { useWorkspaceStore, Workspace, WorkspaceApp, WorkspaceCategory } from '../store/workspaceStore'

export default function WorkspacesPage() {
  const {
    workspaces,
    activeWorkspaceId,
    selectedWorkspaceId,
    isLaunching,
    launchStep,
    launchLogs,
    launchingWorkspaceId,
    detectedApps,
    createWorkspace,
    deleteWorkspace,
    updateWorkspace,
    toggleFavorite,
    selectWorkspace,
    addAppToWorkspace,
    removeAppFromWorkspace,
    reorderApps,
    scanSystemApps,
    launchWorkspace,
    closeLaunchOverlay,
    getSuggestedWorkspace
  } = useWorkspaceStore()

  // Input states for adding items
  const [activeTab, setActiveTab] = useState<'app' | 'web' | 'file' | 'folder'>('app')
  const [webName, setWebName] = useState('')
  const [webUrl, setWebUrl] = useState('')
  const [customPathName, setCustomPathName] = useState('')
  const [customPath, setCustomPath] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const [isScanning, setIsScanning] = useState(false)

  // Context menu state
  const [ctxMenu, setCtxMenu] = useState<{ x: number; y: number; appId: string; appIndex: number } | null>(null)
  const ctxMenuRef = useRef<HTMLDivElement>(null)

  // Inline rename state
  const [renamingAppId, setRenamingAppId] = useState<string | null>(null)
  const [renameValue, setRenameValue] = useState('')
  const renameInputRef = useRef<HTMLInputElement>(null)

  // Inline path edit state
  const [editingPathAppId, setEditingPathAppId] = useState<string | null>(null)
  const [editPathValue, setEditPathValue] = useState('')
  const editPathInputRef = useRef<HTMLInputElement>(null)

  // Suggestion for current time
  const [suggestion, setSuggestion] = useState<Workspace | null>(null)

  // Derive selected workspace (must be before useCallbacks that reference it)
  const selectedWorkspace = workspaces.find((w) => w.id === selectedWorkspaceId) || workspaces[0]

  useEffect(() => {
    // Initial scanning of local apps
    handleScan()
    setSuggestion(getSuggestedWorkspace())
  }, [])

  // Close context menu on outside click or Escape
  useEffect(() => {
    if (!ctxMenu) return
    const handleClick = (e: MouseEvent) => {
      if (ctxMenuRef.current && !ctxMenuRef.current.contains(e.target as Node)) {
        setCtxMenu(null)
      }
    }
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setCtxMenu(null)
    }
    document.addEventListener('mousedown', handleClick)
    document.addEventListener('keydown', handleKey)
    return () => {
      document.removeEventListener('mousedown', handleClick)
      document.removeEventListener('keydown', handleKey)
    }
  }, [ctxMenu])

  // Auto-focus rename input
  useEffect(() => {
    if (renamingAppId && renameInputRef.current) renameInputRef.current.focus()
  }, [renamingAppId])

  // Auto-focus path edit input
  useEffect(() => {
    if (editingPathAppId && editPathInputRef.current) editPathInputRef.current.focus()
  }, [editingPathAppId])

  const handleContextMenu = useCallback((e: React.MouseEvent, appId: string, appIndex: number) => {
    e.preventDefault()
    e.stopPropagation()
    setCtxMenu({ x: e.clientX, y: e.clientY, appId, appIndex })
  }, [])

  const closeCtxMenu = useCallback(() => setCtxMenu(null), [])

  const handleRenameStart = useCallback((app: WorkspaceApp) => {
    setRenamingAppId(app.id)
    setRenameValue(app.name)
    closeCtxMenu()
  }, [closeCtxMenu])

  const handleRenameSubmit = useCallback((appId: string) => {
    if (!selectedWorkspace || !renameValue.trim()) {
      setRenamingAppId(null)
      return
    }
    const updated = selectedWorkspace.apps.map(a =>
      a.id === appId ? { ...a, name: renameValue.trim() } : a
    )
    updateWorkspace(selectedWorkspace.id, { apps: updated })
    setRenamingAppId(null)
  }, [selectedWorkspace, renameValue, updateWorkspace])

  const handleEditPathStart = useCallback((app: WorkspaceApp) => {
    setEditingPathAppId(app.id)
    setEditPathValue(app.path)
    closeCtxMenu()
  }, [closeCtxMenu])

  const handleEditPathSubmit = useCallback((appId: string) => {
    if (!selectedWorkspace || !editPathValue.trim()) {
      setEditingPathAppId(null)
      return
    }
    const updated = selectedWorkspace.apps.map(a =>
      a.id === appId ? { ...a, path: editPathValue.trim() } : a
    )
    updateWorkspace(selectedWorkspace.id, { apps: updated })
    setEditingPathAppId(null)
  }, [selectedWorkspace, editPathValue, updateWorkspace])

  const handleDuplicate = useCallback((app: WorkspaceApp) => {
    if (!selectedWorkspace) return
    addAppToWorkspace(selectedWorkspace.id, app.name + ' (Copy)', app.path, app.type)
    closeCtxMenu()
  }, [selectedWorkspace, addAppToWorkspace, closeCtxMenu])

  const handleLaunchSingle = useCallback(async (app: WorkspaceApp) => {
    closeCtxMenu()
    if (app.type === 'web' || app.path.startsWith('http://') || app.path.startsWith('https://')) {
      if (window.electronAPI?.openUrl) {
        window.electronAPI.openUrl(app.path)
      } else {
        window.open(app.path, '_blank')
      }
    } else if (window.electronAPI?.launchApp) {
      window.electronAPI.launchApp(app.name)
    } else if (window.electronAPI?.openPath) {
      window.electronAPI.openPath(app.path)
    } else if (window.electronAPI?.openApp) {
      window.electronAPI.openApp(app.path)
    }
  }, [closeCtxMenu])

  const handleToggleSilent = useCallback((app: WorkspaceApp) => {
    if (!selectedWorkspace) return
    const updated = selectedWorkspace.apps.map(a =>
      a.id === app.id ? { ...a, silentLaunch: !a.silentLaunch } : a
    )
    updateWorkspace(selectedWorkspace.id, { apps: updated })
    closeCtxMenu()
  }, [selectedWorkspace, updateWorkspace, closeCtxMenu])

  const handleCtxRemove = useCallback((appId: string) => {
    if (!selectedWorkspace) return
    removeAppFromWorkspace(selectedWorkspace.id, appId)
    closeCtxMenu()
  }, [selectedWorkspace, removeAppFromWorkspace, closeCtxMenu])

  const handleCtxMoveUp = useCallback((index: number) => {
    moveApp(index, 'up')
    closeCtxMenu()
  }, [closeCtxMenu])

  const handleCtxMoveDown = useCallback((index: number) => {
    moveApp(index, 'down')
    closeCtxMenu()
  }, [closeCtxMenu])

  const handleScan = async () => {
    setIsScanning(true)
    await scanSystemApps()
    setIsScanning(false)
  }


  const handleBrowsePath = async (type: 'file' | 'folder') => {
    if (window.electronAPI?.browsePath) {
      const path = await window.electronAPI.browsePath(type)
      if (path) {
        setCustomPath(path)
        // Auto extract file/folder name from path
        const separator = path.includes('/') ? '/' : '\\'
        const parts = path.split(separator)
        const name = parts[parts.length - 1] || (type === 'file' ? 'Custom File' : 'Custom Folder')
        setCustomPathName(name)
      }
    }
  }

  const handleAddCustomApp = () => {
    if (!selectedWorkspace) return
    if (activeTab === 'web') {
      if (!webName || !webUrl) return
      addAppToWorkspace(selectedWorkspace.id, webName, webUrl, 'web')
      setWebName('')
      setWebUrl('')
    } else {
      if (!customPathName || !customPath) return
      addAppToWorkspace(selectedWorkspace.id, customPathName, customPath, activeTab)
      setCustomPathName('')
      setCustomPath('')
    }
  }

  const moveApp = (index: number, direction: 'up' | 'down') => {
    if (!selectedWorkspace) return
    const newApps = [...selectedWorkspace.apps]
    const targetIndex = direction === 'up' ? index - 1 : index + 1
    if (targetIndex < 0 || targetIndex >= newApps.length) return

    // Swap
    const temp = newApps[index]
    newApps[index] = newApps[targetIndex]
    newApps[targetIndex] = temp

    reorderApps(selectedWorkspace.id, newApps)
  }

  const getCategoryIcon = (category: WorkspaceCategory, size = 18) => {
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

  // Filter scanned apps by query
  const filteredDetectedApps = detectedApps.filter(app => 
    app.name.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const launchingWorkspace = workspaces.find(w => w.id === launchingWorkspaceId)

  return (
    <div style={{ display: 'flex', flex: 1, height: '100%', overflow: 'hidden', background: '#070708', position: 'relative' }}>
      
      {/* 1. Category / Workspace list Sidebar */}
      <div style={{ width: 260, borderRight: '1px solid #141416', display: 'flex', flexDirection: 'column', background: '#0a0a0c', flexShrink: 0 }}>
        
        {/* Suggestion HUD */}
        {suggestion && (
          <div style={{ padding: 12, margin: '12px 12px 6px', background: 'linear-gradient(135deg, rgba(139,92,246,0.15) 0%, rgba(67,56,202,0.05) 100%)', border: '1px solid rgba(139,92,246,0.25)', borderRadius: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#a78bfa', fontSize: 10, fontWeight: 600, textTransform: 'uppercase', marginBottom: 4 }}>
              <Sparkles size={10} /> Smart Suggestion
            </div>
            <div style={{ fontSize: 12, fontWeight: 500, color: '#fff', marginBottom: 2 }}>{suggestion.name}</div>
            <div style={{ fontSize: 10, color: '#777', marginBottom: 8 }}>Recommended for your current day & time.</div>
            <button
              onClick={() => launchWorkspace(suggestion.id)}
              style={{
                width: '100%', background: '#8b5cf6', color: '#fff', border: 'none', borderRadius: 8, padding: '6px 12px',
                fontSize: 11, fontWeight: 500, cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
                boxShadow: '0 0 10px rgba(139, 92, 246, 0.4)', transition: 'all 0.2s'
              }}
              onMouseEnter={e => { e.currentTarget.style.background = '#a78bfa'; e.currentTarget.style.boxShadow = '0 0 14px rgba(139, 92, 246, 0.6)' }}
              onMouseLeave={e => { e.currentTarget.style.background = '#8b5cf6'; e.currentTarget.style.boxShadow = '0 0 10px rgba(139, 92, 246, 0.4)' }}
            >
              <Play size={10} fill="#fff" /> Quick Launch
            </button>
          </div>
        )}

        <div style={{ padding: '12px 16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid #141416' }}>
          <span style={{ fontSize: 12, fontWeight: 600, color: '#888', textTransform: 'uppercase', letterSpacing: '0.05em' }}>My Workspaces</span>
          <button
            onClick={() => {
              const newId = createWorkspace('New Workspace', 'Custom')
              selectWorkspace(newId)
            }}
            style={{
              background: '#1a1a1f', border: '1px solid #2a2a35', color: '#a78bfa', padding: '4px 8px', borderRadius: 6,
              fontSize: 11, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4, transition: 'all 0.2s'
            }}
            onMouseEnter={e => { e.currentTarget.style.borderColor = '#8b5cf6'; e.currentTarget.style.background = '#221d2b' }}
            onMouseLeave={e => { e.currentTarget.style.borderColor = '#2a2a35'; e.currentTarget.style.background = '#1a1a1f' }}
          >
            <Plus size={10} strokeWidth={2.5} /> Create
          </button>
        </div>

        {/* Workspaces list */}
        <div style={{ flex: 1, overflowY: 'auto', padding: 8 }}>
          {workspaces.map((ws) => {
            const isSelected = selectedWorkspaceId === ws.id
            const isActive = activeWorkspaceId === ws.id
            return (
              <div
                key={ws.id}
                onClick={() => selectWorkspace(ws.id)}
                style={{
                  display: 'flex', alignItems: 'center', gap: 10, padding: '10px 12px', borderRadius: 10, cursor: 'pointer',
                  background: isSelected ? 'linear-gradient(135deg, rgba(26,26,30,0.8) 0%, rgba(20,20,24,0.8) 100%)' : 'transparent',
                  border: '1px solid', borderColor: isSelected ? 'rgba(139,92,246,0.3)' : 'transparent',
                  marginBottom: 4, transition: 'all 0.2s', position: 'relative'
                }}
                onMouseEnter={e => { if (!isSelected) e.currentTarget.style.background = '#111115' }}
                onMouseLeave={e => { if (!isSelected) e.currentTarget.style.background = 'transparent' }}
              >
                {isActive && (
                  <div style={{ position: 'absolute', left: 4, top: '50%', transform: 'translateY(-50%)', width: 4, height: 16, background: '#22c55e', borderRadius: 2, boxShadow: '0 0 8px #22c55e' }} />
                )}
                <div style={{
                  color: ws.theme === 'theme-matrix' ? '#00ff41' : ws.theme === 'theme-purple' ? '#a78bfa' : ws.theme === 'theme-midnight' ? '#60a5fa' : '#fff',
                  background: 'rgba(255,255,255,0.02)', padding: 6, borderRadius: 8, display: 'flex'
                }}>
                  {getCategoryIcon(ws.category, 14)}
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: 12, fontWeight: 500, color: isSelected ? '#fff' : '#aaa', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{ws.name}</div>
                  <div style={{ fontSize: 10, color: '#555' }}>{ws.apps.length} {ws.apps.length === 1 ? 'item' : 'items'}</div>
                </div>
                {ws.favorite && (
                  <Star size={10} fill="#eab308" stroke="none" />
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* 2. Main Config Workspace HUD */}
      {selectedWorkspace ? (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          
          {/* HUD Header */}
          <div style={{ padding: '16px 24px', borderBottom: '1px solid #141416', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: '#0a0a0c' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{
                color: selectedWorkspace.theme === 'theme-matrix' ? '#00ff41' : selectedWorkspace.theme === 'theme-purple' ? '#a78bfa' : selectedWorkspace.theme === 'theme-midnight' ? '#60a5fa' : '#fff',
                background: 'rgba(255,255,255,0.03)', padding: 10, borderRadius: 12, display: 'flex',
                boxShadow: selectedWorkspace.theme === 'theme-purple' ? '0 0 12px rgba(139,92,246,0.1)' : 'none'
              }}>
                {getCategoryIcon(selectedWorkspace.category, 20)}
              </div>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <input
                    value={selectedWorkspace.name}
                    onChange={(e) => updateWorkspace(selectedWorkspace.id, { name: e.target.value })}
                    style={{ background: 'transparent', border: 'none', color: '#fff', fontSize: 16, fontWeight: 600, outline: 'none', width: 'auto', borderBottom: '1px solid transparent' }}
                    onFocus={e => e.currentTarget.style.borderBottom = '1px solid #333'}
                    onBlur={e => e.currentTarget.style.borderBottom = '1px solid transparent'}
                  />
                  <button
                    onClick={() => toggleFavorite(selectedWorkspace.id)}
                    style={{ background: 'transparent', border: 'none', cursor: 'pointer', display: 'flex' }}
                  >
                    <Star size={14} fill={selectedWorkspace.favorite ? '#eab308' : 'none'} stroke={selectedWorkspace.favorite ? '#eab308' : '#444'} />
                  </button>
                </div>
                <div style={{ display: 'flex', gap: 10, marginTop: 4 }}>
                  <select
                    value={selectedWorkspace.category}
                    onChange={(e) => updateWorkspace(selectedWorkspace.id, { category: e.target.value as WorkspaceCategory })}
                    style={{ background: '#111', border: '1px solid #222', borderRadius: 4, color: '#888', fontSize: 10, padding: '2px 4px', outline: 'none' }}
                  >
                    {['Coding', 'Gaming', 'Video Editing', 'Office', 'Streaming', 'Study', 'Custom'].map(cat => (
                      <option key={cat} value={cat}>{cat}</option>
                    ))}
                  </select>
                  <select
                    value={selectedWorkspace.theme}
                    onChange={(e) => updateWorkspace(selectedWorkspace.id, { theme: e.target.value })}
                    style={{ background: '#111', border: '1px solid #222', borderRadius: 4, color: '#888', fontSize: 10, padding: '2px 4px', outline: 'none' }}
                  >
                    <option value="default">Default Dark</option>
                    <option value="theme-midnight">Sleek Midnight</option>
                    <option value="theme-purple">Luna Violet</option>
                    <option value="theme-matrix">Matrix Green</option>
                  </select>
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', gap: 12 }}>
              <button
                onClick={() => deleteWorkspace(selectedWorkspace.id)}
                style={{
                  background: '#1a1215', border: '1px solid #3d1b22', color: '#ff6b6b', borderRadius: 8, padding: '8px 14px',
                  fontSize: 12, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6, transition: 'all 0.2s'
                }}
                onMouseEnter={e => { e.currentTarget.style.background = '#2d1418'; e.currentTarget.style.borderColor = '#ff4444' }}
                onMouseLeave={e => { e.currentTarget.style.background = '#1a1215'; e.currentTarget.style.borderColor = '#3d1b22' }}
              >
                <Trash2 size={12} /> Delete Workspace
              </button>
              <button
                onClick={() => launchWorkspace(selectedWorkspace.id)}
                style={{
                  background: 'linear-gradient(135deg, #8b5cf6 0%, #6366f1 100%)', color: '#fff', border: 'none', borderRadius: 8, padding: '8px 20px',
                  fontSize: 12, fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 8,
                  boxShadow: '0 0 16px rgba(139, 92, 246, 0.4)', transition: 'all 0.2s'
                }}
                onMouseEnter={e => { e.currentTarget.style.boxShadow = '0 0 22px rgba(139, 92, 246, 0.6)'; e.currentTarget.style.transform = 'translateY(-1px)' }}
                onMouseLeave={e => { e.currentTarget.style.boxShadow = '0 0 16px rgba(139, 92, 246, 0.4)'; e.currentTarget.style.transform = 'translateY(0)' }}
              >
                <Play size={12} fill="#fff" /> Deploy Workspace
              </button>
            </div>
          </div>

          {/* Config HUD Grid split (Left: Drag & drop launch order list, Right: Local app scan & custom items) */}
          <div style={{ flex: 1, display: 'flex', overflow: 'hidden', padding: 24, gap: 24 }}>
            
            {/* Left Box: Active items sequence */}
            <div style={{ flex: 1, display: 'flex', flexDirection: 'column', background: '#0a0a0c', border: '1px solid #141416', borderRadius: 16, padding: 18, overflow: 'hidden' }}>
              <h3 style={{ fontSize: 13, fontWeight: 600, color: '#eee', marginBottom: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
                <Layers size={13} style={{ color: '#8b5cf6' }} /> Startup Sequence & Actions
              </h3>
              
              <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 6, paddingRight: 4 }}>
                {selectedWorkspace.apps.length === 0 ? (
                  <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: '#444', textAlign: 'center', padding: 20 }}>
                    <Layers size={36} strokeWidth={1.5} style={{ marginBottom: 12, color: '#222' }} />
                    <p style={{ fontSize: 12, fontWeight: 500, color: '#555' }}>No startup sequences defined.</p>
                    <p style={{ fontSize: 10, color: '#444', marginTop: 4 }}>Drag-and-drop or select detected apps from the right side panel to add.</p>
                  </div>
                ) : (
                  [...selectedWorkspace.apps].sort((a,b)=>a.startupOrder-b.startupOrder).map((app, index, arr) => (
                    <div
                      key={app.id}
                      onContextMenu={(e) => handleContextMenu(e, app.id, index)}
                      style={{
                        display: 'flex', alignItems: 'center', gap: 12, padding: '10px 14px',
                        background: ctxMenu?.appId === app.id ? '#16161f' : '#111115',
                        border: '1px solid',
                        borderColor: ctxMenu?.appId === app.id ? 'rgba(139,92,246,0.3)' : '#1a1a24',
                        borderRadius: 10, transition: 'all 0.2s', cursor: 'default',
                        userSelect: 'none'
                      }}
                    >
                      {/* Position indicator */}
                      <span style={{ fontSize: 11, fontWeight: 600, color: '#444', width: 14 }}>{index + 1}</span>
                      
                      <div style={{ color: app.type === 'web' ? '#60a5fa' : app.type === 'folder' ? '#fbbf24' : '#a78bfa', display: 'flex' }}>
                        {app.type === 'web' ? <Globe size={14} /> : app.type === 'folder' ? <FolderOpen size={14} /> : <FileCode size={14} />}
                      </div>

                      <div style={{ flex: 1, minWidth: 0 }}>
                        {/* Inline rename input */}
                        {renamingAppId === app.id ? (
                          <input
                            ref={renameInputRef}
                            value={renameValue}
                            onChange={(e) => setRenameValue(e.target.value)}
                            onBlur={() => handleRenameSubmit(app.id)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') handleRenameSubmit(app.id)
                              if (e.key === 'Escape') setRenamingAppId(null)
                            }}
                            style={{
                              fontSize: 12, fontWeight: 500, color: '#fff', background: '#1a1a28',
                              border: '1px solid #8b5cf6', borderRadius: 4, padding: '2px 6px',
                              outline: 'none', width: '100%',
                              boxShadow: '0 0 8px rgba(139,92,246,0.2)'
                            }}
                          />
                        ) : (
                          <div
                            style={{ fontSize: 12, fontWeight: 500, color: '#fff', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', cursor: 'default' }}
                            onDoubleClick={() => handleRenameStart(app)}
                            title="Double-click to rename"
                          >
                            {app.name}
                          </div>
                        )}
                        {/* Inline path edit input */}
                        {editingPathAppId === app.id ? (
                          <input
                            ref={editPathInputRef}
                            value={editPathValue}
                            onChange={(e) => setEditPathValue(e.target.value)}
                            onBlur={() => handleEditPathSubmit(app.id)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') handleEditPathSubmit(app.id)
                              if (e.key === 'Escape') setEditingPathAppId(null)
                            }}
                            style={{
                              fontSize: 9, color: '#aaa', background: '#1a1a28',
                              border: '1px solid #555', borderRadius: 3, padding: '1px 4px',
                              outline: 'none', width: '100%', marginTop: 2
                            }}
                          />
                        ) : (
                          <div style={{ fontSize: 9, color: '#555', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{app.path}</div>
                        )}
                      </div>

                      {/* Silent launch toggle */}
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginRight: 8 }}>
                        <span style={{ fontSize: 10, color: app.silentLaunch ? '#ffb703' : '#444' }}>Silent</span>
                        <label className="toggle">
                          <input
                            type="checkbox"
                            checked={app.silentLaunch}
                            onChange={(e) => {
                              const updated = selectedWorkspace.apps.map(a => a.id === app.id ? { ...a, silentLaunch: e.target.checked } : a)
                              updateWorkspace(selectedWorkspace.id, { apps: updated })
                            }}
                          />
                          <span className="toggle-slider" />
                        </label>
                      </div>

                      {/* Ordering Arrows */}
                      <div style={{ display: 'flex', gap: 2 }}>
                        <button
                          disabled={index === 0}
                          onClick={() => moveApp(index, 'up')}
                          style={{ background: 'transparent', border: 'none', color: index === 0 ? '#222' : '#555', cursor: index === 0 ? 'default' : 'pointer', padding: 2 }}
                        >
                          <ArrowUp size={12} />
                        </button>
                        <button
                          disabled={index === arr.length - 1}
                          onClick={() => moveApp(index, 'down')}
                          style={{ background: 'transparent', border: 'none', color: index === arr.length - 1 ? '#222' : '#555', cursor: index === arr.length - 1 ? 'default' : 'pointer', padding: 2 }}
                        >
                          <ArrowDown size={12} />
                        </button>
                      </div>

                      <button
                        onClick={() => removeAppFromWorkspace(selectedWorkspace.id, app.id)}
                        style={{ background: 'transparent', border: 'none', color: '#444', cursor: 'pointer', transition: 'all 0.15s', padding: 4 }}
                        onMouseEnter={e => e.currentTarget.style.color = '#ff6b6b'}
                        onMouseLeave={e => e.currentTarget.style.color = '#444'}
                      >
                        <X size={12} />
                      </button>
                    </div>
                  ))
                )}
              </div>

              {/* ── Right-click Context Menu ─────────────────────────────── */}
              <AnimatePresence>
                {ctxMenu && selectedWorkspace && (() => {
                  const ctxApp = selectedWorkspace.apps.find(a => a.id === ctxMenu.appId)
                  if (!ctxApp) return null
                  const sortedApps = [...selectedWorkspace.apps].sort((a,b) => a.startupOrder - b.startupOrder)
                  const ctxIndex = sortedApps.findIndex(a => a.id === ctxMenu.appId)
                  const canMoveUp = ctxIndex > 0
                  const canMoveDown = ctxIndex < sortedApps.length - 1

                  const menuItems: Array<{ label: string; icon: React.ReactNode; action: () => void; color?: string; divider?: boolean; disabled?: boolean }> = [
                    { label: 'Rename', icon: <Pencil size={12} />, action: () => handleRenameStart(ctxApp) },
                    { label: 'Edit Path', icon: <Link size={12} />, action: () => handleEditPathStart(ctxApp) },
                    { label: 'Launch Now', icon: <ExternalLink size={12} />, action: () => handleLaunchSingle(ctxApp), color: '#22c55e' },
                    { label: 'Duplicate', icon: <Copy size={12} />, action: () => handleDuplicate(ctxApp), divider: true },
                    { label: 'Move Up', icon: <ChevronUp size={12} />, action: () => handleCtxMoveUp(ctxIndex), disabled: !canMoveUp },
                    { label: 'Move Down', icon: <ChevronDown size={12} />, action: () => handleCtxMoveDown(ctxIndex), disabled: !canMoveDown },
                    { label: ctxApp.silentLaunch ? 'Set Foreground' : 'Set Silent', icon: ctxApp.silentLaunch ? <Volume2 size={12} /> : <VolumeX size={12} />, action: () => handleToggleSilent(ctxApp), divider: true },
                    { label: 'Remove', icon: <Trash size={12} />, action: () => handleCtxRemove(ctxApp.id), color: '#ef4444' },
                  ]

                  return (
                    <motion.div
                      ref={ctxMenuRef}
                      initial={{ opacity: 0, scale: 0.92, y: -4 }}
                      animate={{ opacity: 1, scale: 1, y: 0 }}
                      exit={{ opacity: 0, scale: 0.92, y: -4 }}
                      transition={{ duration: 0.12, ease: 'easeOut' }}
                      style={{
                        position: 'fixed',
                        top: ctxMenu.y,
                        left: ctxMenu.x,
                        zIndex: 99999,
                        background: '#151519',
                        border: '1px solid #2a2a35',
                        borderRadius: 12,
                        padding: '6px 0',
                        minWidth: 185,
                        boxShadow: '0 8px 32px rgba(0,0,0,0.6), 0 0 0 1px rgba(139,92,246,0.08)',
                        backdropFilter: 'blur(12px)',
                        overflow: 'hidden'
                      }}
                    >
                      {/* Header */}
                      <div style={{ padding: '6px 14px 8px', borderBottom: '1px solid #1e1e28', marginBottom: 4 }}>
                        <div style={{ fontSize: 11, fontWeight: 600, color: '#ccc', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{ctxApp.name}</div>
                        <div style={{ fontSize: 9, color: '#555', marginTop: 1 }}>{ctxApp.type.toUpperCase()} · Order #{ctxIndex + 1}</div>
                      </div>

                      {menuItems.map((item, idx) => (
                        <React.Fragment key={idx}>
                          {item.divider && idx > 0 && <div style={{ height: 1, background: '#1e1e28', margin: '4px 0' }} />}
                          <button
                            onClick={item.action}
                            disabled={item.disabled}
                            style={{
                              display: 'flex', alignItems: 'center', gap: 10, width: '100%',
                              padding: '7px 14px', background: 'transparent', border: 'none',
                              color: item.disabled ? '#333' : item.color || '#bbb',
                              fontSize: 11, fontWeight: 500, cursor: item.disabled ? 'default' : 'pointer',
                              textAlign: 'left', transition: 'all 0.12s',
                              opacity: item.disabled ? 0.4 : 1
                            }}
                            onMouseEnter={e => {
                              if (!item.disabled) {
                                e.currentTarget.style.background = '#1c1c26'
                                e.currentTarget.style.color = item.color || '#fff'
                              }
                            }}
                            onMouseLeave={e => {
                              e.currentTarget.style.background = 'transparent'
                              e.currentTarget.style.color = item.disabled ? '#333' : item.color || '#bbb'
                            }}
                          >
                            <span style={{ display: 'flex', opacity: 0.8 }}>{item.icon}</span>
                            {item.label}
                          </button>
                        </React.Fragment>
                      ))}
                    </motion.div>
                  )
                })()}
              </AnimatePresence>

            </div>

            {/* Right Box: App scanning list / Add Custom Tab forms */}
            <div style={{ width: 340, display: 'flex', flexDirection: 'column', background: '#0a0a0c', border: '1px solid #141416', borderRadius: 16, padding: 18, overflow: 'hidden', flexShrink: 0 }}>
              
              <div style={{ display: 'flex', background: '#111', padding: 4, borderRadius: 8, marginBottom: 12 }}>
                {(['app', 'web', 'file', 'folder'] as const).map(tab => (
                  <button
                    key={tab}
                    onClick={() => setActiveTab(tab)}
                    style={{
                      flex: 1, background: activeTab === tab ? '#1a1a24' : 'transparent', border: 'none', color: activeTab === tab ? '#fff' : '#666',
                      borderRadius: 6, padding: '6px 0', fontSize: 11, fontWeight: 500, cursor: 'pointer', textTransform: 'capitalize', transition: 'all 0.15s'
                    }}
                  >
                    {tab}
                  </button>
                ))}
              </div>

              {/* Form rendering by Tab */}
              {activeTab === 'app' ? (
                <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 10 }}>
                    <input
                      placeholder="Search detected applications..."
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      style={{
                        flex: 1, background: '#111', border: '1px solid #222', borderRadius: 8, color: '#fff',
                        fontSize: 12, padding: '6px 10px', outline: 'none'
                      }}
                    />
                    <button
                      onClick={handleScan}
                      disabled={isScanning}
                      style={{
                        background: '#111', border: '1px solid #222', color: '#888', borderRadius: 8, padding: 6,
                        cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center'
                      }}
                      title="Rescan Windows Software"
                    >
                      <RefreshCw size={12} className={isScanning ? 'animate-spin' : ''} />
                    </button>
                  </div>

                  {/* Scanned Apps List */}
                  <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 4, paddingRight: 2 }}>
                    {filteredDetectedApps.length === 0 ? (
                      <div style={{ padding: '20px 10px', textAlign: 'center', color: '#444', fontSize: 11 }}>
                        No matching installed apps found.
                      </div>
                    ) : (
                      filteredDetectedApps.map(app => (
                        <div
                          key={app.name}
                          onClick={() => addAppToWorkspace(selectedWorkspace.id, app.name, app.path, 'app')}
                          style={{
                            display: 'flex', alignItems: 'center', justifySelf: 'stretch', gap: 10, padding: '8px 10px', background: '#111115',
                            border: '1px solid #14141c', borderRadius: 8, cursor: 'pointer', transition: 'all 0.15s'
                          }}
                          onMouseEnter={e => { e.currentTarget.style.borderColor = '#8b5cf6'; e.currentTarget.style.background = '#151520' }}
                          onMouseLeave={e => { e.currentTarget.style.borderColor = '#14141c'; e.currentTarget.style.background = '#111115' }}
                        >
                          <div style={{ background: 'rgba(139,92,246,0.1)', color: '#a78bfa', padding: 4, borderRadius: 6, display: 'flex' }}>
                            <FileCode size={11} />
                          </div>
                          <span style={{ fontSize: 11, fontWeight: 500, color: '#ccc', flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{app.name}</span>
                          <PlusCircle size={12} style={{ color: '#555' }} />
                        </div>
                      ))
                    )}
                  </div>
                </div>
              ) : activeTab === 'web' ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  <div>
                    <label style={{ fontSize: 10, color: '#555', display: 'block', marginBottom: 4 }}>Website Tab Name</label>
                    <input
                      placeholder="e.g. YouTube Dashboard, GitHub"
                      value={webName}
                      onChange={(e) => setWebName(e.target.value)}
                      style={{ width: '100%', background: '#111', border: '1px solid #222', borderRadius: 8, color: '#fff', fontSize: 12, padding: '8px 10px', outline: 'none' }}
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: 10, color: '#555', display: 'block', marginBottom: 4 }}>HTTP URL Link</label>
                    <input
                      placeholder="e.g. https://youtube.com"
                      value={webUrl}
                      onChange={(e) => setWebUrl(e.target.value)}
                      style={{ width: '100%', background: '#111', border: '1px solid #222', borderRadius: 8, color: '#fff', fontSize: 12, padding: '8px 10px', outline: 'none' }}
                    />
                  </div>
                  <button
                    onClick={handleAddCustomApp}
                    style={{
                      background: '#8b5cf6', color: '#fff', border: 'none', borderRadius: 8, padding: '8px 0',
                      fontSize: 12, fontWeight: 600, cursor: 'pointer', transition: 'all 0.15s', marginTop: 6
                    }}
                    onMouseEnter={e => e.currentTarget.style.background = '#a78bfa'}
                    onMouseLeave={e => e.currentTarget.style.background = '#8b5cf6'}
                  >
                    Add Browser Tab
                  </button>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 6, padding: '16px 12px', background: '#111', border: '1px solid #222', borderRadius: 10, alignItems: 'center', textAlign: 'center' }}>
                    <FolderOpen size={24} style={{ color: activeTab === 'folder' ? '#fbbf24' : '#a78bfa', marginBottom: 4 }} />
                    <span style={{ fontSize: 11, color: '#888' }}>
                      Select a local {activeTab} using a native system dialog.
                    </span>
                    <button
                      onClick={() => handleBrowsePath(activeTab as 'file' | 'folder')}
                      style={{
                        background: '#1a1a24', border: '1px solid #2a2a38', color: '#ccc', borderRadius: 6, padding: '6px 14px',
                        fontSize: 11, fontWeight: 500, cursor: 'pointer', transition: 'all 0.2s', marginTop: 8
                      }}
                      onMouseEnter={e => { e.currentTarget.style.borderColor = '#8b5cf6'; e.currentTarget.style.background = '#221d2b' }}
                      onMouseLeave={e => { e.currentTarget.style.borderColor = '#2a2a38'; e.currentTarget.style.background = '#1a1a24' }}
                    >
                      Browse {activeTab === 'file' ? 'Files' : 'Folders'}...
                    </button>
                  </div>

                  {customPath && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 8 }}>
                      <div>
                        <label style={{ fontSize: 10, color: '#555', display: 'block', marginBottom: 4 }}>Custom Name</label>
                        <input
                          value={customPathName}
                          onChange={(e) => setCustomPathName(e.target.value)}
                          style={{ width: '100%', background: '#111', border: '1px solid #222', borderRadius: 8, color: '#fff', fontSize: 12, padding: '8px 10px', outline: 'none' }}
                        />
                      </div>
                      <div>
                        <label style={{ fontSize: 10, color: '#555', display: 'block', marginBottom: 4 }}>System Path</label>
                        <input
                          readOnly
                          value={customPath}
                          style={{ width: '100%', background: '#111', border: '1px solid #222', borderRadius: 8, color: '#666', fontSize: 11, padding: '8px 10px', outline: 'none' }}
                        />
                      </div>
                      <button
                        onClick={handleAddCustomApp}
                        style={{
                          background: '#8b5cf6', color: '#fff', border: 'none', borderRadius: 8, padding: '8px 0',
                          fontSize: 12, fontWeight: 600, cursor: 'pointer', transition: 'all 0.15s'
                        }}
                        onMouseEnter={e => e.currentTarget.style.background = '#a78bfa'}
                        onMouseLeave={e => e.currentTarget.style.background = '#8b5cf6'}
                      >
                        Add {activeTab} to Sequence
                      </button>
                    </div>
                  )}
                </div>
              )}

            </div>

          </div>

        </div>
      ) : (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: '#444' }}>
          <Layers size={48} strokeWidth={1.5} style={{ marginBottom: 16 }} />
          <p style={{ fontSize: 14, fontWeight: 500, color: '#555' }}>No workspaces configured.</p>
          <p style={{ fontSize: 12, color: '#444', marginTop: 4 }}>Click create to start building a space.</p>
        </div>
      )}

      {/* 3. Launching Sequences HUD Fullscreen Overlay (Framer Motion) */}
      <AnimatePresence>
        {isLaunching && launchingWorkspace && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            style={{
              position: 'absolute', inset: 0, background: 'rgba(4, 4, 6, 0.95)', backdropFilter: 'blur(16px)',
              zIndex: 9999, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
              padding: 40
            }}
          >
            
            {/* Pulsing LUNA AI Logo Core breathing aura */}
            <div style={{ position: 'relative', width: 140, height: 140, display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 24 }}>
              
              {/* Pulsing breathing aura gradient */}
              <motion.div
                animate={{
                  scale: [0.95, 1.25, 1.0, 1.3, 0.95],
                  opacity: [0.2, 0.45, 0.3, 0.5, 0.2]
                }}
                transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut' }}
                style={{
                  position: 'absolute', inset: 0, borderRadius: '50%',
                  background: launchingWorkspace.theme === 'theme-matrix' 
                    ? 'radial-gradient(circle, rgba(0, 255, 65, 0.8) 0%, rgba(0,0,0,0) 70%)'
                    : launchingWorkspace.theme === 'theme-purple'
                      ? 'radial-gradient(circle, rgba(139, 92, 246, 0.85) 0%, rgba(0,0,0,0) 70%)'
                      : 'radial-gradient(circle, rgba(96, 165, 250, 0.85) 0%, rgba(0,0,0,0) 70%)',
                  filter: 'blur(24px)'
                }}
              />

              <motion.div
                animate={{
                  rotate: 360
                }}
                transition={{ duration: 12, repeat: Infinity, ease: 'linear' }}
                style={{
                  position: 'absolute', inset: -15, borderRadius: '50%', border: '1px dashed',
                  borderColor: launchingWorkspace.theme === 'theme-matrix' ? '#00ff41' : launchingWorkspace.theme === 'theme-purple' ? '#a78bfa' : '#60a5fa',
                  opacity: 0.15
                }}
              />

              <img
                src="./LunaAI.png"
                alt="Luna Logo"
                style={{ width: 110, height: 110, objectFit: 'contain', zIndex: 1 }}
              />
            </div>

            {/* Sequenced app launch flying symbols HUD */}
            <div style={{ width: '100%', maxWidth: 440, display: 'flex', justifyContent: 'space-around', position: 'relative', height: 48, marginBottom: 12 }}>
              {launchingWorkspace.apps.map((app, index) => {
                const isActive = launchStep === index
                const isPassed = launchStep > index
                return (
                  <motion.div
                    key={app.id}
                    initial={{ scale: 0.8, opacity: 0.3 }}
                    animate={{
                      scale: isActive ? 1.3 : isPassed ? 1.0 : 0.8,
                      opacity: isActive ? 1.0 : isPassed ? 0.8 : 0.3,
                      y: isActive ? -8 : 0
                    }}
                    transition={{ type: 'spring', stiffness: 300, damping: 20 }}
                    style={{
                      background: isPassed ? 'rgba(34, 197, 94, 0.1)' : isActive ? 'rgba(139, 92, 246, 0.2)' : 'rgba(255,255,255,0.02)',
                      border: '1px solid',
                      borderColor: isPassed ? '#22c55e' : isActive ? '#8b5cf6' : '#222',
                      padding: 10, borderRadius: 12, display: 'flex', color: isPassed ? '#22c55e' : isActive ? '#a78bfa' : '#444'
                    }}
                  >
                    {app.type === 'web' ? <Globe size={16} /> : app.type === 'folder' ? <FolderOpen size={16} /> : <FileCode size={16} />}
                  </motion.div>
                )
              })}
            </div>

            <h2 style={{ fontSize: 18, fontWeight: 600, color: '#fff', marginBottom: 4, letterSpacing: '-0.02em', textAlign: 'center' }}>
              Preparing your {launchingWorkspace.category} Workspace...
            </h2>
            <p style={{ fontSize: 12, color: '#666', marginBottom: 28, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Activity size={12} className="animate-pulse" /> Customizing {launchingWorkspace.apps.length} local pipelines
            </p>

            {/* Launch Console logs terminal */}
            <div style={{
              width: '100%', maxWidth: 540, background: '#070709', border: '1px solid #14141b', borderRadius: 16,
              padding: '16px 20px', fontFamily: 'JetBrains Mono, monospace', fontSize: 10, color: '#888',
              height: 180, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 4,
              boxShadow: 'inset 0 0 12px rgba(0,0,0,0.8)'
            }}>
              {launchLogs.map((log, idx) => (
                <div
                  key={idx}
                  style={{
                    color: log.includes('✓') || log.startsWith('🟢') ? '#4ade80' 
                         : log.includes('✗') ? '#f87171'
                         : log.startsWith('⚡') ? '#60a5fa' 
                         : log.startsWith('▸') ? '#fbbf24'
                         : log.startsWith('⚙') ? '#a78bfa'
                         : '#888',
                    display: 'flex', alignItems: 'flex-start', gap: 6, lineBreak: 'anywhere'
                  }}
                >
                  <span style={{ color: '#333' }}>[{idx + 1}]</span>
                  <span>{log}</span>
                </div>
              ))}
              <div style={{ height: 1 }} />
            </div>

            {/* Completion Screen active details */}
            {launchStep > launchingWorkspace.apps.length && (
              <motion.div
                initial={{ y: 20, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', marginTop: 24 }}
              >
                <div style={{ display: 'flex', gap: 20, marginBottom: 24, flexWrap: 'wrap', justifyContent: 'center' }}>
                  <div style={{ background: '#0b1610', border: '1px solid #143220', borderRadius: 10, padding: '8px 16px', display: 'flex', alignItems: 'center', gap: 8 }}>
                    <CheckCircle size={14} style={{ color: '#22c55e' }} />
                    <span style={{ fontSize: 11, color: '#88f0a0', fontWeight: 500 }}>Active Status: Connected</span>
                  </div>
                  <div style={{ background: '#0b121c', border: '1px solid #12243d', borderRadius: 10, padding: '8px 16px', display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Activity size={14} style={{ color: '#60a5fa' }} />
                    <span style={{ fontSize: 11, color: '#90c0f8', fontWeight: 500 }}>Launch Time: Sequential</span>
                  </div>
                </div>

                <button
                  onClick={closeLaunchOverlay}
                  style={{
                    background: 'linear-gradient(135deg, #111 0%, #1c1c24 100%)', color: '#fff', border: '1px solid #333',
                    borderRadius: 10, padding: '10px 32px', fontSize: 12, fontWeight: 600, cursor: 'pointer',
                    boxShadow: '0 4px 12px rgba(0,0,0,0.4)', transition: 'all 0.2s'
                  }}
                  onMouseEnter={e => { e.currentTarget.style.borderColor = '#8b5cf6'; e.currentTarget.style.boxShadow = '0 4px 20px rgba(139, 92, 246, 0.2)' }}
                  onMouseLeave={e => { e.currentTarget.style.borderColor = '#333'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(0,0,0,0.4)' }}
                >
                  Enter Workspace HUD
                </button>
              </motion.div>
            )}

          </motion.div>
        )}
      </AnimatePresence>

    </div>
  )
}
