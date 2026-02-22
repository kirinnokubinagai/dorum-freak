import { RhythmGameState } from './types'

/** Maps judgment strings to display colors. */
const JUDGMENT_COLORS: Record<string, string> = {
  PERFECT: '#ffe066',
  GREAT: '#66d9ff',
  GOOD: '#88ff88',
  MISS: '#ff5555',
}

/** Maps rank letters to colors for the results screen. */
const RANK_COLORS: Record<string, string> = {
  S: '#ffe066',
  A: '#88ff88',
  B: '#66d9ff',
  C: '#ffaa44',
  D: '#ff5555',
  F: '#ff2222',
}

export class RhythmDisplay {
  private root: HTMLDivElement

  // READY sub-elements
  private readyPanel: HTMLDivElement
  private readyTitle: HTMLDivElement
  private readyBpm: HTMLDivElement
  private readyDifficulty: HTMLDivElement
  private readyNoteCount: HTMLDivElement
  private readyHint: HTMLDivElement

  // PLAYING sub-elements
  private playingPanel: HTMLDivElement
  private playingScore: HTMLDivElement
  private playingCombo: HTMLDivElement
  private playingJudgment: HTMLDivElement
  private judgmentTimer: ReturnType<typeof setTimeout> | null = null

  // FINISHED sub-elements
  private finishedPanel: HTMLDivElement
  private finishedScore: HTMLDivElement
  private finishedRank: HTMLDivElement
  private finishedBreakdown: HTMLDivElement
  private finishedMaxCombo: HTMLDivElement
  private finishedAccuracy: HTMLDivElement

  constructor(container: HTMLElement) {
    this.root = document.createElement('div')
    this.root.style.position = 'absolute'
    this.root.style.inset = '0'
    this.root.style.pointerEvents = 'none'
    this.root.style.fontFamily = 'monospace'
    this.root.style.color = 'white'
    this.root.style.userSelect = 'none'

    // ---- READY panel ----
    this.readyPanel = document.createElement('div')
    this.readyPanel.style.position = 'absolute'
    this.readyPanel.style.top = '50%'
    this.readyPanel.style.left = '50%'
    this.readyPanel.style.transform = 'translate(-50%, -50%)'
    this.readyPanel.style.background = 'rgba(0,0,0,0.72)'
    this.readyPanel.style.borderRadius = '10px'
    this.readyPanel.style.padding = '24px 40px'
    this.readyPanel.style.textAlign = 'center'
    this.readyPanel.style.minWidth = '280px'
    this.readyPanel.style.display = 'none'

    this.readyTitle = this._el('div', { fontSize: '22px', fontWeight: 'bold', marginBottom: '12px' })
    this.readyBpm = this._el('div', { fontSize: '14px', marginBottom: '4px', color: '#aaa' })
    this.readyDifficulty = this._el('div', { fontSize: '14px', marginBottom: '4px', color: '#aaa' })
    this.readyNoteCount = this._el('div', { fontSize: '14px', marginBottom: '16px', color: '#aaa' })
    this.readyHint = this._el('div', { fontSize: '13px', color: '#ffe066', letterSpacing: '0.04em' })
    this.readyHint.textContent = 'Press SPACE to start'

    this.readyPanel.append(this.readyTitle, this.readyBpm, this.readyDifficulty, this.readyNoteCount, this.readyHint)
    this.root.appendChild(this.readyPanel)

    // ---- PLAYING panel (top-center score/combo + center-screen judgment) ----
    this.playingPanel = document.createElement('div')
    this.playingPanel.style.position = 'absolute'
    this.playingPanel.style.inset = '0'
    this.playingPanel.style.display = 'none'

    // Score block (top-center)
    const scoreBlock = document.createElement('div')
    scoreBlock.style.position = 'absolute'
    scoreBlock.style.top = '8px'
    scoreBlock.style.left = '50%'
    scoreBlock.style.transform = 'translateX(-50%)'
    scoreBlock.style.background = 'rgba(0,0,0,0.55)'
    scoreBlock.style.borderRadius = '6px'
    scoreBlock.style.padding = '4px 20px'
    scoreBlock.style.textAlign = 'center'

    this.playingScore = this._el('div', { fontSize: '22px', fontWeight: 'bold' })
    this.playingScore.textContent = '0'

    this.playingCombo = this._el('div', { fontSize: '13px', color: '#66d9ff' })
    this.playingCombo.textContent = ''

    scoreBlock.append(this.playingScore, this.playingCombo)
    this.playingPanel.appendChild(scoreBlock)

    // Judgment text (center-screen, fades automatically)
    this.playingJudgment = this._el('div', {
      position: 'absolute',
      top: '42%',
      left: '50%',
      transform: 'translateX(-50%)',
      fontSize: '28px',
      fontWeight: 'bold',
      textShadow: '0 2px 8px rgba(0,0,0,0.7)',
      transition: 'opacity 0.2s',
      opacity: '0',
    })
    this.playingPanel.appendChild(this.playingJudgment)

    this.root.appendChild(this.playingPanel)

    // ---- FINISHED panel ----
    this.finishedPanel = document.createElement('div')
    this.finishedPanel.style.position = 'absolute'
    this.finishedPanel.style.inset = '0'
    this.finishedPanel.style.background = 'rgba(0,0,0,0.82)'
    this.finishedPanel.style.display = 'none'
    this.finishedPanel.style.flexDirection = 'column'
    this.finishedPanel.style.alignItems = 'center'
    this.finishedPanel.style.justifyContent = 'center'

    const resultCard = document.createElement('div')
    resultCard.style.background = 'rgba(255,255,255,0.06)'
    resultCard.style.border = '1px solid rgba(255,255,255,0.15)'
    resultCard.style.borderRadius = '12px'
    resultCard.style.padding = '30px 50px'
    resultCard.style.textAlign = 'center'
    resultCard.style.minWidth = '320px'

    const resultHeading = this._el('div', { fontSize: '18px', color: '#aaa', marginBottom: '8px' })
    resultHeading.textContent = 'RESULT'

    this.finishedRank = this._el('div', { fontSize: '64px', fontWeight: 'bold', lineHeight: '1', marginBottom: '8px' })
    this.finishedRank.textContent = '-'

    this.finishedScore = this._el('div', { fontSize: '28px', fontWeight: 'bold', marginBottom: '14px' })
    this.finishedScore.textContent = '0'

    this.finishedBreakdown = this._el('div', { fontSize: '13px', color: '#ccc', marginBottom: '10px', lineHeight: '1.7' })

    this.finishedMaxCombo = this._el('div', { fontSize: '13px', color: '#aaa', marginBottom: '4px' })
    this.finishedAccuracy = this._el('div', { fontSize: '13px', color: '#aaa', marginBottom: '18px' })

    const nextHint = this._el('div', { fontSize: '13px', color: '#ffe066' })
    nextHint.textContent = 'Press N for next chart  |  Q to quit'

    resultCard.append(
      resultHeading,
      this.finishedRank,
      this.finishedScore,
      this.finishedBreakdown,
      this.finishedMaxCombo,
      this.finishedAccuracy,
      nextHint,
    )
    this.finishedPanel.appendChild(resultCard)
    this.root.appendChild(this.finishedPanel)

    container.appendChild(this.root)
  }

  update(state: RhythmGameState): void {
    this._hideAll()

    switch (state.state) {
      case 'READY':
        this._showReady(state)
        break
      case 'PLAYING':
        this._showPlaying(state)
        break
      case 'FINISHED':
        this._showFinished(state)
        break
    }
  }

  hide(): void {
    this.root.style.display = 'none'
  }

  show(): void {
    this.root.style.display = ''
  }

  // -------------------------------------------------------------------------
  // Private state renderers
  // -------------------------------------------------------------------------

  private _showReady(state: RhythmGameState): void {
    const { chart_info } = state
    this.readyTitle.textContent = chart_info.title
    this.readyBpm.textContent = `BPM: ${chart_info.bpm}`
    this.readyDifficulty.textContent = `Difficulty: ${'★'.repeat(Math.min(chart_info.difficulty, 5))}${' ☆'.repeat(Math.max(0, 5 - chart_info.difficulty))}`
    this.readyNoteCount.textContent = `Notes: ${chart_info.total_notes}`
    this.readyPanel.style.display = 'block'
  }

  private _showPlaying(state: RhythmGameState): void {
    this.playingPanel.style.display = 'block'

    const score = state.score
    if (score) {
      this.playingScore.textContent = String(score.total_score).padStart(7, '0')

      if (score.combo > 1) {
        this.playingCombo.textContent = `${score.combo} COMBO`
        this.playingCombo.style.color = score.combo >= 10 ? '#ffe066' : '#66d9ff'
      } else {
        this.playingCombo.textContent = ''
      }

      if (score.last_judgment) {
        this._flashJudgment(score.last_judgment)
      }
    }
  }

  private _flashJudgment(judgment: string): void {
    const color = JUDGMENT_COLORS[judgment] ?? 'white'
    this.playingJudgment.textContent = judgment
    this.playingJudgment.style.color = color
    this.playingJudgment.style.opacity = '1'

    if (this.judgmentTimer !== null) {
      clearTimeout(this.judgmentTimer)
    }
    this.judgmentTimer = setTimeout(() => {
      this.playingJudgment.style.opacity = '0'
      this.judgmentTimer = null
    }, 400)
  }

  private _showFinished(state: RhythmGameState): void {
    this.finishedPanel.style.display = 'flex'

    const score = state.score
    if (!score) return

    const rank = score.rank ?? 'F'
    this.finishedRank.textContent = rank
    this.finishedRank.style.color = RANK_COLORS[rank] ?? 'white'

    this.finishedScore.textContent = String(score.total_score).padStart(7, '0')

    // Judgment breakdown lines.
    const lines = Object.entries(score.judgments)
      .map(([j, count]) => {
        const color = JUDGMENT_COLORS[j] ?? '#ccc'
        return `<span style="color:${color}">${j}</span>: ${count}`
      })
      .join('<br>')
    this.finishedBreakdown.innerHTML = lines

    this.finishedMaxCombo.textContent = `Max Combo: ${score.max_combo}`
    this.finishedAccuracy.textContent = `Accuracy: ${(score.accuracy * 100).toFixed(2)}%`
  }

  private _hideAll(): void {
    this.readyPanel.style.display = 'none'
    this.playingPanel.style.display = 'none'
    this.finishedPanel.style.display = 'none'
  }

  // -------------------------------------------------------------------------
  // Utility
  // -------------------------------------------------------------------------

  /** Creates a div/span with inline styles applied from a partial CSSStyleDeclaration-like object. */
  private _el<K extends keyof HTMLElementTagNameMap>(
    tag: K,
    styles: Partial<CSSStyleDeclaration>,
  ): HTMLElementTagNameMap[K] {
    const el = document.createElement(tag)
    Object.assign(el.style, styles)
    return el
  }
}
