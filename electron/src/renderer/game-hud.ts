import { GameState, MetronomeState } from './types'

/** Keyboard shortcut hints displayed at the bottom of the screen. */
const SHORTCUT_HINTS = 'Q:Quit  R:Rec  M:Mode  D:Debug  Space:Start  N:Next  T:Metro  K:DblKick  +/-:BPM'

export class GameHud {
  private container: HTMLElement
  private root: HTMLDivElement

  private fpsEl: HTMLSpanElement
  private modeEl: HTMLSpanElement
  private recEl: HTMLSpanElement
  private shortcutsEl: HTMLDivElement
  private metroEl: HTMLDivElement
  private beatDots: HTMLSpanElement[] = []
  private bpmEl: HTMLSpanElement

  constructor(container: HTMLElement) {
    this.container = container

    this.root = document.createElement('div')
    this.root.style.position = 'absolute'
    this.root.style.inset = '0'
    this.root.style.pointerEvents = 'none'
    this.root.style.fontFamily = 'monospace'
    this.root.style.color = 'white'
    this.root.style.userSelect = 'none'

    // ---- Top-left panel (FPS + recording indicator) ----
    const topLeft = document.createElement('div')
    topLeft.style.position = 'absolute'
    topLeft.style.top = '8px'
    topLeft.style.left = '8px'
    topLeft.style.display = 'flex'
    topLeft.style.alignItems = 'center'
    topLeft.style.gap = '10px'

    this.fpsEl = document.createElement('span')
    this.fpsEl.style.fontSize = '13px'
    this.fpsEl.style.background = 'rgba(0,0,0,0.55)'
    this.fpsEl.style.padding = '2px 7px'
    this.fpsEl.style.borderRadius = '4px'
    this.fpsEl.textContent = 'FPS: --'
    topLeft.appendChild(this.fpsEl)

    this.recEl = document.createElement('span')
    this.recEl.style.fontSize = '13px'
    this.recEl.style.background = 'rgba(180,0,0,0.75)'
    this.recEl.style.padding = '2px 8px'
    this.recEl.style.borderRadius = '4px'
    this.recEl.style.fontWeight = 'bold'
    this.recEl.style.display = 'none'
    this.recEl.textContent = 'REC'
    topLeft.appendChild(this.recEl)

    this.root.appendChild(topLeft)

    // ---- Top-right panel (mode name) ----
    const topRight = document.createElement('div')
    topRight.style.position = 'absolute'
    topRight.style.top = '8px'
    topRight.style.right = '8px'

    this.modeEl = document.createElement('span')
    this.modeEl.style.fontSize = '13px'
    this.modeEl.style.background = 'rgba(0,0,0,0.55)'
    this.modeEl.style.padding = '2px 9px'
    this.modeEl.style.borderRadius = '4px'
    this.modeEl.textContent = ''
    topRight.appendChild(this.modeEl)

    this.root.appendChild(topRight)

    // ---- Top-center panel (Metronome) ----
    this.metroEl = document.createElement('div')
    this.metroEl.style.position = 'absolute'
    this.metroEl.style.top = '8px'
    this.metroEl.style.left = '50%'
    this.metroEl.style.transform = 'translateX(-50%)'
    this.metroEl.style.display = 'none'
    this.metroEl.style.alignItems = 'center'
    this.metroEl.style.gap = '6px'
    this.metroEl.style.background = 'rgba(0,0,0,0.55)'
    this.metroEl.style.padding = '3px 10px'
    this.metroEl.style.borderRadius = '4px'
    this.metroEl.style.fontSize = '13px'

    this.bpmEl = document.createElement('span')
    this.bpmEl.textContent = '120 BPM'
    this.metroEl.appendChild(this.bpmEl)

    const sep = document.createElement('span')
    sep.textContent = ' '
    sep.style.marginLeft = '6px'
    this.metroEl.appendChild(sep)

    for (let i = 0; i < 4; i++) {
      const dot = document.createElement('span')
      dot.style.display = 'inline-block'
      dot.style.width = '10px'
      dot.style.height = '10px'
      dot.style.borderRadius = '50%'
      dot.style.background = 'rgba(255,255,255,0.3)'
      dot.style.margin = '0 2px'
      dot.style.transition = 'background 0.1s'
      this.metroEl.appendChild(dot)
      this.beatDots.push(dot)
    }

    this.root.appendChild(this.metroEl)

    // ---- Bottom keyboard shortcuts bar ----
    this.shortcutsEl = document.createElement('div')
    this.shortcutsEl.style.position = 'absolute'
    this.shortcutsEl.style.bottom = '8px'
    this.shortcutsEl.style.left = '50%'
    this.shortcutsEl.style.transform = 'translateX(-50%)'
    this.shortcutsEl.style.fontSize = '12px'
    this.shortcutsEl.style.background = 'rgba(0,0,0,0.5)'
    this.shortcutsEl.style.padding = '3px 12px'
    this.shortcutsEl.style.borderRadius = '4px'
    this.shortcutsEl.style.whiteSpace = 'nowrap'
    this.shortcutsEl.style.letterSpacing = '0.04em'
    this.shortcutsEl.textContent = SHORTCUT_HINTS

    this.root.appendChild(this.shortcutsEl)

    this.container.appendChild(this.root)
  }

  update(state: GameState): void {
    // FPS
    this.fpsEl.textContent = `FPS: ${Math.round(state.fps)}`

    if (state.mode === 'free_play') {
      this.modeEl.textContent = 'Free Play'
      this.recEl.style.display = state.is_recording ? 'inline' : 'none'
    } else {
      // rhythm_game
      this.modeEl.textContent = `Rhythm Game [${state.state}]`
      this.recEl.style.display = 'none'
    }
  }

  updateMetronome(metro: MetronomeState): void {
    if (!metro.running) {
      this.metroEl.style.display = 'none'
      return
    }

    this.metroEl.style.display = 'flex'
    this.bpmEl.textContent = `${metro.bpm} BPM`

    // Update beat dots - rebuild if time signature changed
    while (this.beatDots.length < metro.time_signature) {
      const dot = document.createElement('span')
      dot.style.display = 'inline-block'
      dot.style.width = '10px'
      dot.style.height = '10px'
      dot.style.borderRadius = '50%'
      dot.style.background = 'rgba(255,255,255,0.3)'
      dot.style.margin = '0 2px'
      this.metroEl.appendChild(dot)
      this.beatDots.push(dot)
    }

    for (let i = 0; i < this.beatDots.length; i++) {
      if (i >= metro.time_signature) {
        this.beatDots[i].style.display = 'none'
        continue
      }
      this.beatDots[i].style.display = 'inline-block'
      if (i === metro.beat) {
        this.beatDots[i].style.background = metro.is_downbeat ? '#FF4444' : '#44FF44'
      } else {
        this.beatDots[i].style.background = 'rgba(255,255,255,0.3)'
      }
    }
  }
}
