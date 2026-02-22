import { CanvasRenderer } from './canvas-renderer'
import { DrumOverlay } from './drum-overlay'
import { DrumWebSocket } from './websocket'
import { HitEffects } from './hit-effects'
import { GameHud } from './game-hud'
import { RhythmDisplay } from './rhythm-display'
import { FrameMessage, RhythmGameState } from './types'

export class App {
  private ws: DrumWebSocket
  private canvas: CanvasRenderer
  private overlay: DrumOverlay
  private effects: HitEffects
  private hud: GameHud
  private rhythm: RhythmDisplay
  private container: HTMLElement
  private statusEl: HTMLElement

  constructor() {
    this.container = document.getElementById('camera-container')!
    this.statusEl = document.getElementById('connection-status')!

    // Canvas for camera frames
    this.canvas = new CanvasRenderer(this.container)

    // SVG overlay for draggable drum pads
    this.overlay = new DrumOverlay(this.container, (name, x, y) => {
      this.ws.send({ type: 'update_pad', pad_name: name, x, y })
    })

    // Hit effects layer
    this.effects = new HitEffects(this.container)

    // Game HUD
    this.hud = new GameHud(this.container)

    // Rhythm game display
    this.rhythm = new RhythmDisplay(this.container)

    // WebSocket
    this.ws = new DrumWebSocket(
      8765,
      (msg) => this.onFrame(msg),
      (connected) => this.onConnectionChange(connected)
    )

    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => this.onKeyDown(e))
  }

  start(): void {
    this.ws.connect()
  }

  private viewBoxSet = false

  private onFrame(msg: FrameMessage): void {
    // Draw camera frame
    this.canvas.drawFrame(msg.frame)

    // Sync SVG viewBox with canvas dimensions once known
    if (!this.viewBoxSet && this.canvas.width > 0 && this.canvas.height > 0) {
      this.overlay.setViewBox(this.canvas.width, this.canvas.height)
      this.viewBoxSet = true
    }

    // Update drum pads overlay
    this.overlay.updatePads(msg.drum_layout)

    // Update hi-hat visual state
    this.overlay.setHiHatOpen(msg.hihat_open)

    // Show hit effects with velocity
    for (const hit of msg.hits) {
      const pad = msg.drum_layout.find(p => p.name === hit.pad_name)
      if (pad) {
        this.effects.showHit(pad.x, pad.y, pad.color, hit.velocity)
        this.overlay.highlightPad(hit.pad_name, hit.velocity)
      }
    }

    // Update HUD
    this.hud.update(msg.game_state)

    // Update metronome display
    this.hud.updateMetronome(msg.metronome)

    // Update rhythm display
    if (msg.game_state.mode === 'rhythm_game') {
      this.rhythm.update(msg.game_state as RhythmGameState)
    } else {
      this.rhythm.hide()
    }
  }

  private onConnectionChange(connected: boolean): void {
    if (connected) {
      this.statusEl.classList.add('connected')
      const dot = this.statusEl.querySelector('.status-dot')
      dot?.classList.add('connected')
    } else {
      this.statusEl.classList.remove('connected')
      this.statusEl.innerHTML = '<span class="status-dot"></span>サーバーに再接続中...'
    }
  }

  private onKeyDown(e: KeyboardEvent): void {
    switch (e.key.toLowerCase()) {
      case 'q':
        window.close()
        break
      case 'r':
        this.ws.send({ type: 'toggle_recording' })
        break
      case 'm':
        this.ws.send({ type: 'switch_mode' })
        break
      case 'd':
        this.ws.send({ type: 'toggle_debug' })
        break
      case ' ':
        e.preventDefault()
        this.ws.send({ type: 'start_game' })
        break
      case 'n':
        this.ws.send({ type: 'next_chart' })
        break
      case 't':
        this.ws.send({ type: 'toggle_metronome' })
        break
      case 'k':
        this.ws.send({ type: 'toggle_double_kick' })
        break
      case '+':
      case '=':
        this.ws.send({ type: 'bpm_up' })
        break
      case '-':
        this.ws.send({ type: 'bpm_down' })
        break
    }
  }
}
