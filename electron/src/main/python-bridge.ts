import { spawn, ChildProcess, execSync } from 'child_process'
import path from 'path'

let pythonProcess: ChildProcess | null = null

/**
 * プロジェクトルートを取得する（electronディレクトリの親）
 */
function getProjectRoot(): string {
  // 開発時: electron/ の親ディレクトリ
  // パッケージ時: app.asar の親ディレクトリ
  return path.resolve(__dirname, '..', '..', '..')
}

/**
 * 利用可能なPython実行ファイルパスを検出する
 */
function findPython(projectRoot: string): string {
  // まずvenvのpythonを試す
  const venvPython = path.join(projectRoot, '.venv', 'bin', 'python')
  try {
    execSync(`"${venvPython}" --version`, { stdio: 'ignore' })
    return venvPython
  } catch { /* fallthrough */ }

  // システムのpython3を試す
  try {
    execSync('python3 --version', { stdio: 'ignore' })
    return 'python3'
  } catch { /* fallthrough */ }

  return 'python'
}

/**
 * Python WebSocketサーバーを起動する
 *
 * @param port - サーバーポート番号（デフォルト: 8765）
 * @returns サーバー準備完了時に解決するPromise
 */
export function launchPython(port: number = 8765): Promise<void> {
  return new Promise((resolve, reject) => {
    const projectRoot = getProjectRoot()
    const pythonPath = findPython(projectRoot)

    console.log(`[python-bridge] Project root: ${projectRoot}`)
    console.log(`[python-bridge] Python path: ${pythonPath}`)
    console.log(`[python-bridge] Starting Python server on port ${port}...`)

    pythonProcess = spawn(pythonPath, ['-m', 'dorum_freak.server', '--port', String(port)], {
      cwd: projectRoot,
      stdio: ['ignore', 'pipe', 'pipe'],
      env: { ...process.env },
    })

    const timeout = setTimeout(() => {
      reject(new Error('[python-bridge] Timeout: server did not become ready within 30s'))
    }, 30_000)

    pythonProcess.stdout?.on('data', (data: Buffer) => {
      const text = data.toString()
      console.log(`[python] ${text.trimEnd()}`)
      if (text.includes('DORUM_SERVER_READY:')) {
        clearTimeout(timeout)
        resolve()
      }
    })

    pythonProcess.stderr?.on('data', (data: Buffer) => {
      console.error(`[python:err] ${data.toString().trimEnd()}`)
    })

    pythonProcess.on('error', (err) => {
      clearTimeout(timeout)
      reject(new Error(`[python-bridge] Failed to start process: ${err.message}`))
    })

    pythonProcess.on('exit', (code) => {
      console.log(`[python-bridge] Process exited with code ${code}`)
      pythonProcess = null
    })
  })
}

/**
 * Python WebSocketサーバーを停止する
 *
 * SIGTERMを送信し、5秒以内に終了しない場合はSIGKILLを送信する
 */
export function stopPython(): void {
  if (!pythonProcess) {
    return
  }

  console.log('[python-bridge] Stopping Python server...')
  const proc = pythonProcess
  pythonProcess = null

  proc.kill('SIGTERM')

  const forceKillTimer = setTimeout(() => {
    if (!proc.killed) {
      console.warn('[python-bridge] Force killing Python process with SIGKILL')
      proc.kill('SIGKILL')
    }
  }, 5_000)

  proc.on('exit', () => {
    clearTimeout(forceKillTimer)
    console.log('[python-bridge] Python server stopped.')
  })
}
