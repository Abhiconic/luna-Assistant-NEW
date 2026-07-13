import { ChildProcess, spawn } from 'child_process'
import { app, BrowserWindow, ipcMain } from 'electron'
import http from 'http'
import path from 'path'

let pythonProcess: ChildProcess | null = null
let backendUrl = 'http://127.0.0.1:5000'  // dashboard.py port
let backendReady = false
let intentionalKill = false  // Set true when we deliberately kill the process
let respawnCount = 0
const MAX_RESPAWNS = 5
let lastSpawnTime = 0

/**
 * Spawns the Python Flask backend server as a child process.
 * Resolves when the server is ready to accept connections.
 */
export async function spawnPythonBackend(): Promise<void> {
  // Register IPC handler for backend URL (safely remove previous handler if auto-respawning)
  try {
    ipcMain.removeHandler('backend:getUrl')
  } catch (err) {}
  ipcMain.handle('backend:getUrl', () => backendUrl)

  // Determine path to backend_server.py
  const isDev = process.env.NODE_ENV === 'development'
  const projectRoot = isDev
    ? app.getAppPath() // In dev: major project 1/
    : path.join(process.resourcesPath, 'backend')

  const fs = require('fs')
  let resolvedProjectRoot = projectRoot

  // If main.py is not in projectRoot but is in the parent directory (Vite dev shift), adjust root
  if (isDev && !fs.existsSync(path.join(resolvedProjectRoot, 'main.py')) && fs.existsSync(path.join(resolvedProjectRoot, '..', 'main.py'))) {
    resolvedProjectRoot = path.join(resolvedProjectRoot, '..')
    console.log(`[PythonBridge] Adjusted project root to parent directory: ${resolvedProjectRoot}`)
  }

  let executablePath = ''
  let spawnArgs: string[] = []

  if (isDev) {
    const serverScript = path.join(resolvedProjectRoot, 'main.py')
    let pythonExecutable = 'python'
    const venvPythonPath = path.join(resolvedProjectRoot, '.venv', 'Scripts', 'python.exe')
    if (fs.existsSync(venvPythonPath)) {
      pythonExecutable = venvPythonPath
      console.log(`[PythonBridge] Using virtual environment python: ${pythonExecutable}`)
    } else {
      console.log(`[PythonBridge] No .venv found at ${venvPythonPath}, using global python`)
    }
    executablePath = pythonExecutable
    spawnArgs = [serverScript]
    console.log(`[PythonBridge] Starting dev backend: ${executablePath} ${serverScript}`)
  } else {
    executablePath = path.join(resolvedProjectRoot, 'main.exe')
    spawnArgs = []
    console.log(`[PythonBridge] Starting prod backend executable: ${executablePath}`)
    if (!fs.existsSync(executablePath)) {
      console.error(`[PythonBridge] FATAL: Backend executable not found at: ${executablePath}`)
      console.error(`[PythonBridge] resourcesPath: ${process.resourcesPath}`)
      console.error(`[PythonBridge] Contents: ${fs.existsSync(resolvedProjectRoot) ? fs.readdirSync(resolvedProjectRoot).join(', ') : 'DIR NOT FOUND'}`)
      broadcastStatus('error')
      return
    }
  }

  try {
    intentionalKill = false
    lastSpawnTime = Date.now()
    pythonProcess = spawn(executablePath, spawnArgs, {
      cwd: resolvedProjectRoot,
      env: { 
        ...process.env,
        KMP_DUPLICATE_LIB_OK: 'TRUE'
      },  // Don't override port — dashboard.py uses 5000, main.py reads voice_config etc.
      stdio: ['pipe', 'pipe', 'pipe'],
    })

    // Create a log stream to record python backend stdout/stderr
    // In production, write to user's AppData (Program Files is read-only)
    const logDir = isDev ? resolvedProjectRoot : app.getPath('userData')
    const logPath = path.join(logDir, 'luna_backend.log')
    const logStream = fs.createWriteStream(logPath, { flags: 'a' })
    logStream.write(`\n--- Backend Spawned at ${new Date().toISOString()} ---\n`)

    // Broadcast status to renderer
    broadcastStatus('starting')

    pythonProcess.stdout?.on('data', (data: Buffer) => {
      const output = data.toString()
      logStream.write(`[STDOUT] ${output}`)
      console.log(`[Python] ${output.trim()}`)

      // Detect when Dashboard is ready
      if (output.includes('Ready!') || output.includes('Dashboard')) {
        backendReady = true
        broadcastStatus('ready')
        console.log('[PythonBridge] Backend ready ✓')
      }
    })

    pythonProcess.stderr?.on('data', (data: Buffer) => {
      const output = data.toString()
      logStream.write(`[STDERR] ${output}`)
      if (output.includes('Running on') || output.includes('* Running')) {
        backendReady = true
        broadcastStatus('ready')
      }
      console.error(`[Python STDERR] ${output.trim()}`)
    })

    pythonProcess.on('exit', (code) => {
      logStream.write(`[EXIT] Backend exited with code ${code}\n`)
      logStream.end()
      console.log(`[PythonBridge] Backend exited with code ${code}`)
      backendReady = false
      if (code !== 0) {
        broadcastStatus('error')
      }
      // Auto-respawn if the process crashed unexpectedly
      if (!intentionalKill && code !== 0 && respawnCount < MAX_RESPAWNS) {
        const timeSinceLastSpawn = Date.now() - lastSpawnTime
        // Only respawn if at least 30 seconds have passed (prevents crash loops)
        if (timeSinceLastSpawn > 30000) {
          respawnCount++
          console.log(`[PythonBridge] Auto-respawning backend (attempt ${respawnCount}/${MAX_RESPAWNS})...`)
          setTimeout(() => {
            spawnPythonBackend().catch(err => {
              console.error('[PythonBridge] Auto-respawn failed:', err)
            })
          }, 3000)
        } else {
          console.warn(`[PythonBridge] Backend crashed too quickly (${timeSinceLastSpawn}ms), not respawning to prevent loop.`)
        }
      }
    })

    // Non-blocking backend readiness check — don't freeze the main process
    waitForBackend(5000, 6000).then(() => {
      backendReady = true
      broadcastStatus('ready')
      // Start persistent SSE listener for workspace commands from voice
      startPersistentSSE()
    })

  } catch (error) {
    console.warn('[PythonBridge] Could not start Python backend:', error)
    // App continues in offline mode — UI handles this gracefully
    broadcastStatus('error')
  }
}

/** Terminate the Python backend process and its entire process tree (widget, etc.) */
export function killPythonBackend(): void {
  intentionalKill = true
  if (pythonProcess && !pythonProcess.killed) {
    const pid = pythonProcess.pid
    try {
      // Send UDP quit signal synchronously to widget just in case
      try {
        const { execSync } = require('child_process')
        execSync(`python -c "import socket; socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b'quit:0', ('127.0.0.1', 5555))"`, { stdio: 'ignore' })
      } catch (err) {}

      // On Windows, kill the entire process tree so child processes (widget.py) also die
      if (process.platform === 'win32' && pid) {
        const { execSync } = require('child_process')
        execSync(`taskkill /F /T /PID ${pid}`, { stdio: 'ignore' })
      } else {
        pythonProcess.kill()
      }
    } catch (e) {
      // Fallback: try regular kill if taskkill fails
      try { pythonProcess.kill() } catch {}
    }
    pythonProcess = null
    backendReady = false
    console.log('[PythonBridge] Backend terminated.')
  }
}

/** Make a plain HTTP request to the Flask backend */
export function lunaAPIRequest(
  endpoint: string,
  method: 'GET' | 'POST' | 'DELETE',
  body?: object
): Promise<any> {
  return new Promise((resolve, reject) => {
    const bodyStr = body ? JSON.stringify(body) : ''
    const url = new URL(endpoint, backendUrl)

    const options: http.RequestOptions = {
      hostname: url.hostname,
      port: Number(url.port) || 5001,
      path: url.pathname,
      method,
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(bodyStr),
      },
    }

    const req = http.request(options, (res) => {
      let data = ''
      res.on('data', (chunk) => (data += chunk))
      res.on('end', () => {
        try {
          resolve(JSON.parse(data))
        } catch {
          resolve(data)
        }
      })
    })

    req.on('error', reject)
    req.setTimeout(15000, () => {
      req.destroy()
      reject(new Error('Request timeout'))
    })

    if (bodyStr) req.write(bodyStr)
    req.end()
  })
}

/**
 * Send a message to the backend, streaming response chunks.
 * Falls back to mock response if backend is not available.
 */
export async function lunaAPIStream(
  message: string,
  _sessionId: string,
  onChunk: (chunk: string) => void
): Promise<string> {
  if (!backendReady) {
    return simulateStreamResponse(message, onChunk)
  }

  return new Promise((resolve, reject) => {
    let fullResponse = ''
    let buffer = ''
    let resolved = false

    const safeResolve = (value: string) => {
      if (resolved) return
      resolved = true
      clearTimeout(safetyTimer)
      resolve(value)
    }

    // Safety timeout: if no chat_done arrives in 15s, fall back to Groq direct
    const safetyTimer = setTimeout(() => {
      if (!resolved) {
        console.warn('[PythonBridge] SSE timeout (15s), falling back to Groq direct')
        try { sseReq.destroy() } catch {}
        if (fullResponse) {
          // We got partial response — resolve with what we have
          safeResolve(fullResponse)
        } else {
          // No response at all — try Groq direct
          simulateStreamResponse(message, onChunk).then(safeResolve).catch(() => safeResolve(''))
        }
      }
    }, 15000)

    // 1. Establish SSE connection FIRST to avoid missing fast responses
    const sseOptions: http.RequestOptions = {
      hostname: '127.0.0.1',
      port: 5000,
      path: '/api/stream',
      method: 'GET',
      headers: {
        Accept: 'text/event-stream',
      },
    }
    
    const sseReq = http.request(sseOptions, (sseRes) => {
      // Stream connected, now send the POST request
      const bodyStr = JSON.stringify({ text: message })
      const postOptions: http.RequestOptions = {
        hostname: '127.0.0.1',
        port: 5000,
        path: '/api/chat',
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Content-Length': Buffer.byteLength(bodyStr),
        },
      }

      const req = http.request(postOptions, (res) => {
        if (res.statusCode !== 200) {
          try { sseReq.destroy() } catch {}
          if (!resolved) {
            resolved = true
            clearTimeout(safetyTimer)
            reject(new Error('Failed to send command'))
          }
        }
      })
      
      req.on('error', () => {
        try { sseReq.destroy() } catch {}
        clearTimeout(safetyTimer)
        if (!resolved) {
          resolved = true
          simulateStreamResponse(message, onChunk).then(resolve).catch(reject)
        }
      })
      
      if (bodyStr) req.write(bodyStr)
      req.end()

      // Handle incoming SSE data
      sseRes.on('data', (chunk: Buffer) => {
        buffer += chunk.toString()
        
        let boundary = buffer.indexOf('\n\n')
        while (boundary !== -1) {
          const message = buffer.slice(0, boundary)
          buffer = buffer.slice(boundary + 2)
          
          let currentEvent = ''
          const lines = message.split('\n')
          for (const line of lines) {
            if (line.startsWith('event: ')) {
              currentEvent = line.slice(7).trim()
            } else if (line.startsWith('data: ')) {
              const dataStr = line.slice(6).trim()
              try {
                const parsed = JSON.parse(dataStr)
                if (currentEvent === 'chat_token') {
                  const token = parsed.text || ''
                  fullResponse += token
                  onChunk(token)
                } else if (currentEvent === 'chat_done') {
                  try { sseReq.destroy() } catch {}
                  safeResolve(fullResponse)
                }
              } catch (e) {
                // Ignore parse errors
              }
            }
          }
          boundary = buffer.indexOf('\n\n')
        }
      })
      
      sseRes.on('end', () => safeResolve(fullResponse))
      sseRes.on('error', () => safeResolve(fullResponse))
    })
    
    sseReq.on('error', () => {
      console.warn('[PythonBridge] SSE connection failed, using Groq direct fallback')
      clearTimeout(safetyTimer)
      if (!resolved) {
        resolved = true
        simulateStreamResponse(message, onChunk).then(resolve).catch(reject)
      }
    })
    sseReq.end()
  })
}

/** Persistent SSE listener for workspace_launch events from Python voice assistant */
let persistentSSEReq: ReturnType<typeof http.request> | null = null

function startPersistentSSE(): void {
  if (persistentSSEReq) {
    try { persistentSSEReq.destroy() } catch {}
  }

  const sseOptions: http.RequestOptions = {
    hostname: '127.0.0.1',
    port: 5000,
    path: '/api/stream',
    method: 'GET',
    headers: { Accept: 'text/event-stream' },
  }

  let buffer = ''

  persistentSSEReq = http.request(sseOptions, (res) => {
    console.log('[PythonBridge] Persistent SSE listener connected')

    res.on('data', (chunk: Buffer) => {
      buffer += chunk.toString()
      let boundary = buffer.indexOf('\n\n')
      while (boundary !== -1) {
        const message = buffer.slice(0, boundary)
        buffer = buffer.slice(boundary + 2)

        let currentEvent = ''
        const lines = message.split('\n')
        for (const line of lines) {
          if (line.startsWith('event: ')) {
            currentEvent = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            const dataStr = line.slice(6).trim()
            try {
              const parsed = JSON.parse(dataStr)
              if (currentEvent === 'workspace_launch') {
                console.log('[PythonBridge] Workspace launch event:', parsed.name)
                // Relay to all renderer windows
                BrowserWindow.getAllWindows().forEach((win) => {
                  win.webContents.send('workspace:launch', parsed.name)
                })
              } else if (currentEvent === 'stt_partial') {
                BrowserWindow.getAllWindows().forEach((win) => {
                  win.webContents.send('stt:partial', parsed.text)
                })
              } else if (currentEvent === 'stt_final') {
                BrowserWindow.getAllWindows().forEach((win) => {
                  win.webContents.send('stt:final', parsed.text)
                })
              }
            } catch (e) {
              // Ignore parse errors
            }
          }
        }
        boundary = buffer.indexOf('\n\n')
      }
    })

    res.on('end', () => {
      console.log('[PythonBridge] Persistent SSE ended, reconnecting in 3s...')
      setTimeout(() => {
        if (backendReady) startPersistentSSE()
      }, 3000)
    })

    res.on('error', () => {
      setTimeout(() => {
        if (backendReady) startPersistentSSE()
      }, 5000)
    })
  })

  persistentSSEReq.on('error', () => {
    console.warn('[PythonBridge] Persistent SSE connection failed, retrying in 5s...')
    setTimeout(() => {
      if (backendReady) startPersistentSSE()
    }, 5000)
  })

  persistentSSEReq.end()
}

/** Simulate a streaming AI response for offline/demo mode — tries Groq direct if API key available */
async function simulateStreamResponse(
  message: string,
  onChunk: (chunk: string) => void
): Promise<string> {
  const fs = require('fs')
  let groqKey = ''
  
  // Try loading from multiple paths:
  // 1. AppData directory (userData)
  // 2. Executable parent directory (next to Luna AI.exe)
  // 3. Project root (dev mode)
  const envPaths = [
    path.join(app.getPath('userData'), '.env'),
    path.join(process.resourcesPath, '../.env'),
    path.join(app.getAppPath(), '.env'),
  ]

  for (const envPath of envPaths) {
    try {
      if (fs.existsSync(envPath)) {
        const envContent = fs.readFileSync(envPath, 'utf-8')
        const match = envContent.match(/GROQ_API_KEY\s*=\s*["']?([^"'\n]+)["']?/)
        if (match) {
          groqKey = match[1].trim()
          console.log(`[PythonBridge] Loaded GROQ_API_KEY from: ${envPath}`)
          break
        }
      }
    } catch {}
  }

  // Also check hardcoded fallback from main.py patterns
  if (!groqKey) {
    const mainPyPath = path.join(app.getAppPath(), 'main.py')
    try {
      if (fs.existsSync(mainPyPath)) {
        const mainContent = fs.readFileSync(mainPyPath, 'utf-8')
        const match = mainContent.match(/GROQ_API_KEY\s*=\s*(?:os\.getenv\([^,]+,\s*)?["']([^"']+)["']/)
        if (match) groqKey = match[1].trim()
      }
    } catch {}
  }

  if (groqKey) {
    // Use Groq API directly from Electron (no Python needed)
    try {
      const https = require('https')

      // Check if this is a weather query — fetch real weather data to give Groq context
      let weatherContext = ''
      const msgLower = message.toLowerCase()
      if (msgLower.includes('weather') || msgLower.includes('temperature') || msgLower.includes('mausam')) {
        try {
          // Read API key and default city from main.py
          let weatherKey = ''
          let defaultCity = 'New Delhi'
          const mainPyPath2 = path.join(app.getAppPath(), 'main.py')
          if (fs.existsSync(mainPyPath2)) {
            const mainContent = fs.readFileSync(mainPyPath2, 'utf-8')
            const keyMatch = mainContent.match(/WEATHER_API_KEY\s*=\s*["']([^"']+)["']/)
            if (keyMatch) weatherKey = keyMatch[1].trim()
            const cityMatch = mainContent.match(/DEFAULT_CITY\s*=\s*["']([^"']+)["']/)
            if (cityMatch) defaultCity = cityMatch[1].trim()
          }

          if (weatherKey) {
            // Extract city from query or use default
            let city = defaultCity
            const cityPatterns = [
              /weather\s+(?:in|at|for|of)\s+([a-zA-Z\s]+)/i,
              /([a-zA-Z]+)\s+(?:weather|mausam)/i,
            ]
            for (const p of cityPatterns) {
              const m = msgLower.match(p)
              if (m && !['the','what','how','is','whats','today','tell','me','about'].includes(m[1].trim())) {
                city = m[1].trim()
                break
              }
            }

            const weatherData = await new Promise<string>((res) => {
              const wReq = http.request({
                hostname: 'api.openweathermap.org',
                path: `/data/2.5/weather?q=${encodeURIComponent(city)}&appid=${weatherKey}&units=metric`,
                method: 'GET',
              }, (wRes) => {
                let data = ''
                wRes.on('data', (c: Buffer) => data += c.toString())
                wRes.on('end', () => {
                  try {
                    const d = JSON.parse(data)
                    if (d.main) {
                      res(`LIVE WEATHER DATA for ${d.name || city}: Temperature: ${Math.round(d.main.temp)}°C, Feels like: ${Math.round(d.main.feels_like)}°C, Humidity: ${d.main.humidity}%, Weather: ${d.weather?.[0]?.description || 'unknown'}, Wind: ${Math.round((d.wind?.speed || 0) * 3.6)} km/h`)
                    } else {
                      res('')
                    }
                  } catch { res('') }
                })
              })
              wReq.on('error', () => res(''))
              wReq.setTimeout(4000, () => { wReq.destroy(); res('') })
              wReq.end()
            })
            weatherContext = weatherData
          }
        } catch (e) {
          console.warn('[PythonBridge] Weather fetch failed:', e)
        }
      }

      // Check if this is a news query — fetch real news headlines
      let newsContext = ''
      if (msgLower.includes('news') || msgLower.includes('headlines') || msgLower.includes('khabar')) {
        try {
          let newsKey = ''
          const mainPyPath3 = path.join(app.getAppPath(), 'main.py')
          if (fs.existsSync(mainPyPath3)) {
            const mainContent = fs.readFileSync(mainPyPath3, 'utf-8')
            const keyMatch = mainContent.match(/NEWS_API_KEY\s*=\s*["']([^"']+)["']/)
            if (keyMatch) newsKey = keyMatch[1].trim()
          }

          if (newsKey) {
            // Extract topic from query
            let topic = ''
            const topicMatch = msgLower.match(/news\s+(?:about|on|for|of|related to)\s+([a-z\s]+)/i)
            if (topicMatch) topic = topicMatch[1].trim()

            const newsUrl = topic
              ? `/v2/everything?q=${encodeURIComponent(topic)}&sortBy=relevancy&pageSize=5&language=en&apiKey=${newsKey}`
              : `/v2/top-headlines?country=in&pageSize=5&apiKey=${newsKey}`

            const newsData = await new Promise<string>((res) => {
              const nReq = http.request({
                hostname: 'newsapi.org',
                port: 80,
                path: newsUrl,
                method: 'GET',
              }, (nRes) => {
                let data = ''
                nRes.on('data', (c: Buffer) => data += c.toString())
                nRes.on('end', () => {
                  try {
                    const d = JSON.parse(data)
                    const articles = d.articles || []
                    if (articles.length > 0) {
                      const headlines = articles.slice(0, 4).map((a: any, i: number) => {
                        const title = (a.title || '').replace(/ - .*$/, '')
                        const desc = a.description || ''
                        return `${i + 1}. ${title}${desc ? ' — ' + desc.split('.')[0] + '.' : ''}`
                      }).join('\n')
                      res(`LIVE NEWS HEADLINES:\n${headlines}`)
                    } else {
                      res('')
                    }
                  } catch { res('') }
                })
              })
              nReq.on('error', () => res(''))
              nReq.setTimeout(4000, () => { nReq.destroy(); res('') })
              nReq.end()
            })
            newsContext = newsData
          }
        } catch (e) {
          console.warn('[PythonBridge] News fetch failed:', e)
        }
      }

      // Build system prompt with any available context
      let extraContext = ''
      if (weatherContext) extraContext += `\n\nREAL WEATHER DATA: ${weatherContext}\nReport this data naturally as if you know it.`
      if (newsContext) extraContext += `\n\n${newsContext}\nSummarize these headlines naturally and conversationally.`

      const systemPrompt = extraContext
        ? `You are Luna, a warm and witty AI assistant. Keep answers SHORT and natural. Sound human, use contractions. Never use markdown, lists, bullets, numbers, or emojis.${extraContext}`
        : 'You are Luna, a warm and witty AI assistant. Keep answers SHORT, 1-2 sentences for simple questions. Sound human, use contractions. Never use markdown, lists, bullets, or emojis.'

      const result = await new Promise<string>((resolve, reject) => {
        const bodyStr = JSON.stringify({
          model: 'llama-3.3-70b-versatile',
          messages: [
            { role: 'system', content: systemPrompt },
            { role: 'user', content: message }
          ],
          temperature: 0.6,
          max_tokens: 300,
          stream: true
        })

        const options = {
          hostname: 'api.groq.com',
          path: '/openai/v1/chat/completions',
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${groqKey}`,
            'Content-Length': Buffer.byteLength(bodyStr)
          }
        }

        let fullResponse = ''
        let sseBuffer = ''

        const req = https.request(options, (res: any) => {
          if (res.statusCode !== 200) {
            let errData = ''
            res.on('data', (c: Buffer) => errData += c.toString())
            res.on('end', () => reject(new Error(`Groq API ${res.statusCode}: ${errData}`)))
            return
          }

          res.on('data', (chunk: Buffer) => {
            sseBuffer += chunk.toString()
            const lines = sseBuffer.split('\n')
            sseBuffer = lines.pop() || ''

            for (const line of lines) {
              if (line.startsWith('data: ')) {
                const data = line.slice(6).trim()
                if (data === '[DONE]') continue
                try {
                  const parsed = JSON.parse(data)
                  const token = parsed.choices?.[0]?.delta?.content || ''
                  if (token) {
                    const cleanToken = token.replace(/\*/g, '').replace(/#/g, '')
                    fullResponse += cleanToken
                    onChunk(cleanToken)
                  }
                } catch {}
              }
            }
          })

          res.on('end', () => resolve(fullResponse))
          res.on('error', reject)
        })

        req.on('error', reject)
        req.setTimeout(15000, () => { req.destroy(); reject(new Error('Groq timeout')) })
        req.write(bodyStr)
        req.end()
      })

      return result
    } catch (err) {
      console.warn('[PythonBridge] Groq direct fallback failed:', err)
    }
  }

  // Ultimate fallback — show offline message
  const response = `I'm currently in offline mode — the Python backend isn't connected. But I'm still here! Start the Luna AI voice assistant from the Settings page, and I'll be fully operational with AI responses, system control, and more.`

  const words = response.split(' ')
  let full = ''
  for (const word of words) {
    const token = word + ' '
    full += token
    onChunk(token)
    await delay(30 + Math.random() * 40)
  }

  return full.trim()
}

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

/** Wait until the backend HTTP server is accepting connections */
function waitForBackend(port: number, timeoutMs: number): Promise<void> {
  return new Promise((resolve) => {
    const start = Date.now()
    const check = () => {
      const req = http.request({ hostname: '127.0.0.1', port, path: '/health', method: 'GET' }, () => {
        resolve()
      })
      req.on('error', () => {
        if (Date.now() - start < timeoutMs) {
          setTimeout(check, 500)
        } else {
          resolve() // Timeout — continue anyway
        }
      })
      req.end()
    }
    check()
  })
}

/** Broadcast backend status to all renderer windows */
function broadcastStatus(status: 'starting' | 'ready' | 'error'): void {
  BrowserWindow.getAllWindows().forEach((win) => {
    win.webContents.send('backend:status', status)
  })
}
