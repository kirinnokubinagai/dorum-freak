import { DrumPadData } from './types'

const SVG_NS = 'http://www.w3.org/2000/svg'

type DrumType = 'cymbal' | 'hihat' | 'snare' | 'tom' | 'kick'

function getDrumType(soundName: string): DrumType {
  if (soundName.startsWith('hihat')) return 'hihat'
  if (soundName === 'crash' || soundName === 'ride') return 'cymbal'
  if (soundName === 'snare') return 'snare'
  if (soundName === 'kick') return 'kick'
  return 'tom'
}

export class DrumOverlay {
  private svg: SVGSVGElement
  private defs: SVGDefsElement
  private padGroups: Map<string, SVGGElement> = new Map()
  private onDragEnd: (name: string, x: number, y: number) => void
  private dragging: { name: string; offsetX: number; offsetY: number } | null = null
  private defsInitialized = false
  private hihatOpen = false

  constructor(
    container: HTMLElement,
    onDragEnd: (name: string, x: number, y: number) => void,
  ) {
    this.onDragEnd = onDragEnd

    this.svg = document.createElementNS(SVG_NS, 'svg')
    this.svg.style.position = 'absolute'
    this.svg.style.top = '0'
    this.svg.style.left = '0'
    this.svg.style.width = '100%'
    this.svg.style.height = '100%'
    this.svg.style.pointerEvents = 'all'
    container.appendChild(this.svg)

    this.defs = document.createElementNS(SVG_NS, 'defs')
    this.svg.appendChild(this.defs)

    this.svg.addEventListener('pointermove', (e) => this._onPointerMove(e))
    this.svg.addEventListener('pointerup', (e) => this._onPointerUp(e))
  }

  setViewBox(width: number, height: number): void {
    this.svg.setAttribute('viewBox', `0 0 ${width} ${height}`)
    this.svg.setAttribute('preserveAspectRatio', 'xMidYMid meet')
  }

  updatePads(pads: DrumPadData[]): void {
    if (!this.defsInitialized) {
      this._initGradients()
      this.defsInitialized = true
    }

    const incoming = new Set(pads.map((p) => p.name))

    for (const [name, g] of this.padGroups) {
      if (!incoming.has(name)) {
        g.remove()
        this.padGroups.delete(name)
      }
    }

    for (const pad of pads) {
      if (this.padGroups.has(pad.name)) {
        this._updatePadPosition(this.padGroups.get(pad.name)!, pad)
      } else {
        const g = this._createPadGroup(pad)
        this.svg.appendChild(g)
        this.padGroups.set(pad.name, g)
      }
    }
  }

  highlightPad(padName: string, velocity: number = 100): void {
    const g = this.padGroups.get(padName)
    if (!g) return

    const intensity = Math.min(1.0, velocity / 127)
    const scale = 1.05 + intensity * 0.15
    const cx = parseFloat(g.getAttribute('data-cx') ?? '0')
    const cy = parseFloat(g.getAttribute('data-cy') ?? '0')

    const tx = cx * (1 - scale)
    const ty = cy * (1 - scale)
    g.style.transform = `translate(${tx}px, ${ty}px) scale(${scale})`
    g.style.filter = `brightness(${1.3 + intensity * 0.7})`
    g.style.transition = 'transform 0.05s ease-out, filter 0.05s ease-out'

    setTimeout(() => {
      g.style.transform = ''
      g.style.filter = ''
      g.style.transition = 'transform 0.15s ease-in, filter 0.15s ease-in'
    }, 80)
  }

  setHiHatOpen(open: boolean): void {
    if (this.hihatOpen === open) return
    this.hihatOpen = open

    const g = this.padGroups.get('HiHat')
    if (!g) return

    // Find the top cymbal (second ellipse in the group, after stand line and bottom cymbal)
    const ellipses = g.querySelectorAll('ellipse')
    if (ellipses.length < 2) return

    const topCymbal = ellipses[1] as SVGEllipseElement
    const cy = parseFloat(g.getAttribute('data-cy') ?? '0')

    if (open) {
      // Open: move top cymbal higher (12px gap) and slight tilt
      topCymbal.setAttribute('cy', String(cy - 12))
      topCymbal.setAttribute('transform', `rotate(-3, ${parseFloat(g.getAttribute('data-cx') ?? '0')}, ${cy - 12})`)
    } else {
      // Closed: tight gap (3px)
      topCymbal.setAttribute('cy', String(cy - 3))
      topCymbal.removeAttribute('transform')
    }
  }

  // -------------------------------------------------------------------------
  // Gradient definitions
  // -------------------------------------------------------------------------

  private _initGradients(): void {
    this.defs.innerHTML = `
      <!-- Cymbal metallic gold -->
      <radialGradient id="drum-cymbal-grad" cx="40%" cy="35%">
        <stop offset="0%" stop-color="#FFE066" stop-opacity="0.95"/>
        <stop offset="30%" stop-color="#FFD700"/>
        <stop offset="60%" stop-color="#DAA520"/>
        <stop offset="100%" stop-color="#B8860B" stop-opacity="0.6"/>
      </radialGradient>
      <radialGradient id="drum-cymbal-bell" cx="50%" cy="50%">
        <stop offset="0%" stop-color="#FFF8DC"/>
        <stop offset="100%" stop-color="#DAA520"/>
      </radialGradient>

      <!-- Snare head -->
      <radialGradient id="drum-snare-head" cx="50%" cy="45%">
        <stop offset="0%" stop-color="#FAFAFA"/>
        <stop offset="70%" stop-color="#E8E8E8"/>
        <stop offset="100%" stop-color="#BDBDBD"/>
      </radialGradient>

      <!-- Tom head -->
      <radialGradient id="drum-tom-head" cx="50%" cy="45%">
        <stop offset="0%" stop-color="#F0F0F0"/>
        <stop offset="60%" stop-color="#E0E0E0"/>
        <stop offset="100%" stop-color="#B0B0B0"/>
      </radialGradient>

      <!-- Kick drum front -->
      <radialGradient id="drum-kick-front" cx="50%" cy="50%">
        <stop offset="0%" stop-color="#2C2C2C"/>
        <stop offset="50%" stop-color="#1A1A1A"/>
        <stop offset="100%" stop-color="#111111"/>
      </radialGradient>

      <!-- HiHat metallic -->
      <radialGradient id="drum-hihat-grad" cx="45%" cy="40%">
        <stop offset="0%" stop-color="#E8E8A0" stop-opacity="0.95"/>
        <stop offset="40%" stop-color="#C8B860"/>
        <stop offset="100%" stop-color="#8B7D3C" stop-opacity="0.65"/>
      </radialGradient>

      <!-- Metallic rim highlight -->
      <linearGradient id="drum-rim-grad" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#E0E0E0"/>
        <stop offset="50%" stop-color="#808080"/>
        <stop offset="100%" stop-color="#505050"/>
      </linearGradient>

      <!-- Shell gradients -->
      <linearGradient id="drum-shell-red" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#CC3333"/>
        <stop offset="100%" stop-color="#801010"/>
      </linearGradient>
      <linearGradient id="drum-shell-blue" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#3366AA"/>
        <stop offset="100%" stop-color="#1A3366"/>
      </linearGradient>
      <linearGradient id="drum-shell-orange" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#CC6600"/>
        <stop offset="100%" stop-color="#804000"/>
      </linearGradient>
    `
  }

  // -------------------------------------------------------------------------
  // Pad creation — instrument-specific rendering
  // -------------------------------------------------------------------------

  private _createPadGroup(pad: DrumPadData): SVGGElement {
    const g = document.createElementNS(SVG_NS, 'g')
    g.setAttribute('data-pad', pad.name)
    g.setAttribute('data-cx', String(pad.x))
    g.setAttribute('data-cy', String(pad.y))
    g.style.cursor = 'grab'
    g.style.pointerEvents = 'all'
    g.style.transformOrigin = `${pad.x}px ${pad.y}px`

    const drumType = getDrumType(pad.sound_name)
    switch (drumType) {
      case 'cymbal':
        this._renderCymbal(g, pad)
        break
      case 'hihat':
        this._renderHiHat(g, pad)
        break
      case 'snare':
        this._renderSnare(g, pad)
        break
      case 'kick':
        this._renderKick(g, pad)
        break
      case 'tom':
        this._renderTom(g, pad)
        break
    }

    this._addLabel(g, pad)
    g.addEventListener('pointerdown', (e) => this._onPointerDown(e, pad.name))

    return g
  }

  private _renderCymbal(g: SVGGElement, pad: DrumPadData): void {
    const { x, y, radius: r } = pad
    const ry = r * 0.4

    // Stand line
    const stand = document.createElementNS(SVG_NS, 'line')
    stand.setAttribute('x1', String(x))
    stand.setAttribute('y1', String(y))
    stand.setAttribute('x2', String(x))
    stand.setAttribute('y2', String(y + r * 1.5))
    stand.setAttribute('stroke', '#666')
    stand.setAttribute('stroke-width', '2')
    g.appendChild(stand)

    // Main cymbal body
    const body = document.createElementNS(SVG_NS, 'ellipse')
    body.setAttribute('cx', String(x))
    body.setAttribute('cy', String(y))
    body.setAttribute('rx', String(r))
    body.setAttribute('ry', String(ry))
    body.setAttribute('fill', 'url(#drum-cymbal-grad)')
    body.setAttribute('stroke', '#997711')
    body.setAttribute('stroke-width', '1.5')
    g.appendChild(body)

    // Edge groove lines
    for (let i = 1; i <= 2; i++) {
      const groove = document.createElementNS(SVG_NS, 'ellipse')
      const factor = 1 - i * 0.25
      groove.setAttribute('cx', String(x))
      groove.setAttribute('cy', String(y))
      groove.setAttribute('rx', String(r * factor))
      groove.setAttribute('ry', String(ry * factor))
      groove.setAttribute('fill', 'none')
      groove.setAttribute('stroke', '#AA8822')
      groove.setAttribute('stroke-width', '0.5')
      groove.setAttribute('stroke-opacity', '0.4')
      g.appendChild(groove)
    }

    // Bell (center dome)
    const bell = document.createElementNS(SVG_NS, 'ellipse')
    bell.setAttribute('cx', String(x))
    bell.setAttribute('cy', String(y))
    bell.setAttribute('rx', String(r * 0.15))
    bell.setAttribute('ry', String(ry * 0.15))
    bell.setAttribute('fill', 'url(#drum-cymbal-bell)')
    bell.setAttribute('stroke', '#B8960B')
    bell.setAttribute('stroke-width', '1')
    g.appendChild(bell)
  }

  private _renderHiHat(g: SVGGElement, pad: DrumPadData): void {
    const { x, y, radius: r } = pad
    const ry = r * 0.35

    // Stand
    const stand = document.createElementNS(SVG_NS, 'line')
    stand.setAttribute('x1', String(x))
    stand.setAttribute('y1', String(y - 3))
    stand.setAttribute('x2', String(x))
    stand.setAttribute('y2', String(y + r * 1.5))
    stand.setAttribute('stroke', '#666')
    stand.setAttribute('stroke-width', '2')
    g.appendChild(stand)

    // Bottom cymbal
    const bottom = document.createElementNS(SVG_NS, 'ellipse')
    bottom.setAttribute('cx', String(x))
    bottom.setAttribute('cy', String(y + 3))
    bottom.setAttribute('rx', String(r))
    bottom.setAttribute('ry', String(ry))
    bottom.setAttribute('fill', 'url(#drum-hihat-grad)')
    bottom.setAttribute('stroke', '#7B6D2E')
    bottom.setAttribute('stroke-width', '1.5')
    g.appendChild(bottom)

    // Top cymbal (slightly above)
    const top = document.createElementNS(SVG_NS, 'ellipse')
    top.setAttribute('cx', String(x))
    top.setAttribute('cy', String(y - 3))
    top.setAttribute('rx', String(r * 0.95))
    top.setAttribute('ry', String(ry * 0.95))
    top.setAttribute('fill', 'url(#drum-hihat-grad)')
    top.setAttribute('stroke', '#7B6D2E')
    top.setAttribute('stroke-width', '1.5')
    g.appendChild(top)

    // Center bell
    const bell = document.createElementNS(SVG_NS, 'ellipse')
    bell.setAttribute('cx', String(x))
    bell.setAttribute('cy', String(y - 3))
    bell.setAttribute('rx', String(r * 0.12))
    bell.setAttribute('ry', String(ry * 0.12))
    bell.setAttribute('fill', '#C0A830')
    bell.setAttribute('stroke', '#8B7D3C')
    bell.setAttribute('stroke-width', '1')
    g.appendChild(bell)
  }

  private _renderSnare(g: SVGGElement, pad: DrumPadData): void {
    const { x, y, radius: r } = pad
    const ry = r * 0.4
    const shellHeight = r * 0.35

    // Shell side (visible below the head)
    const shell = document.createElementNS(SVG_NS, 'path')
    const shellPath = `M ${x - r} ${y}
      Q ${x - r} ${y + shellHeight}, ${x} ${y + shellHeight + ry * 0.5}
      Q ${x + r} ${y + shellHeight}, ${x + r} ${y} Z`
    shell.setAttribute('d', shellPath)
    shell.setAttribute('fill', 'url(#drum-shell-blue)')
    shell.setAttribute('stroke', '#555')
    shell.setAttribute('stroke-width', '0.5')
    g.appendChild(shell)

    // Lug hardware on shell
    for (const lx of [x - r * 0.6, x + r * 0.6]) {
      const lug = document.createElementNS(SVG_NS, 'rect')
      lug.setAttribute('x', String(lx - 3))
      lug.setAttribute('y', String(y + 2))
      lug.setAttribute('width', '6')
      lug.setAttribute('height', String(shellHeight * 0.7))
      lug.setAttribute('rx', '1')
      lug.setAttribute('fill', '#999')
      lug.setAttribute('stroke', '#666')
      lug.setAttribute('stroke-width', '0.5')
      g.appendChild(lug)
    }

    // Drum head (top surface)
    const head = document.createElementNS(SVG_NS, 'ellipse')
    head.setAttribute('cx', String(x))
    head.setAttribute('cy', String(y))
    head.setAttribute('rx', String(r))
    head.setAttribute('ry', String(ry))
    head.setAttribute('fill', 'url(#drum-snare-head)')
    head.setAttribute('stroke', 'url(#drum-rim-grad)')
    head.setAttribute('stroke-width', '3')
    g.appendChild(head)

    // Snare wire hint (visible on head edge)
    const wire = document.createElementNS(SVG_NS, 'line')
    wire.setAttribute('x1', String(x - r * 0.5))
    wire.setAttribute('y1', String(y + ry * 0.8))
    wire.setAttribute('x2', String(x + r * 0.5))
    wire.setAttribute('y2', String(y + ry * 0.8))
    wire.setAttribute('stroke', '#AAA')
    wire.setAttribute('stroke-width', '1')
    wire.setAttribute('stroke-dasharray', '3,2')
    wire.setAttribute('stroke-opacity', '0.5')
    g.appendChild(wire)
  }

  private _renderTom(g: SVGGElement, pad: DrumPadData): void {
    const { x, y, radius: r } = pad
    const ry = r * 0.4
    const shellHeight = r * 0.45

    // Shell side
    const shell = document.createElementNS(SVG_NS, 'path')
    const shellPath = `M ${x - r} ${y}
      Q ${x - r} ${y + shellHeight}, ${x} ${y + shellHeight + ry * 0.5}
      Q ${x + r} ${y + shellHeight}, ${x + r} ${y} Z`
    shell.setAttribute('d', shellPath)
    shell.setAttribute('fill', 'url(#drum-shell-orange)')
    shell.setAttribute('stroke', '#555')
    shell.setAttribute('stroke-width', '0.5')
    g.appendChild(shell)

    // Lugs
    for (const lx of [x - r * 0.5, x + r * 0.5]) {
      const lug = document.createElementNS(SVG_NS, 'rect')
      lug.setAttribute('x', String(lx - 2))
      lug.setAttribute('y', String(y + 3))
      lug.setAttribute('width', '4')
      lug.setAttribute('height', String(shellHeight * 0.6))
      lug.setAttribute('rx', '1')
      lug.setAttribute('fill', '#999')
      lug.setAttribute('stroke', '#666')
      lug.setAttribute('stroke-width', '0.5')
      g.appendChild(lug)
    }

    // Drum head
    const head = document.createElementNS(SVG_NS, 'ellipse')
    head.setAttribute('cx', String(x))
    head.setAttribute('cy', String(y))
    head.setAttribute('rx', String(r))
    head.setAttribute('ry', String(ry))
    head.setAttribute('fill', 'url(#drum-tom-head)')
    head.setAttribute('stroke', 'url(#drum-rim-grad)')
    head.setAttribute('stroke-width', '2.5')
    g.appendChild(head)
  }

  private _renderKick(g: SVGGElement, pad: DrumPadData): void {
    const { x, y, radius: r } = pad

    // Kick drum shell (viewed from front)
    const shell = document.createElementNS(SVG_NS, 'circle')
    shell.setAttribute('cx', String(x))
    shell.setAttribute('cy', String(y))
    shell.setAttribute('r', String(r))
    shell.setAttribute('fill', 'url(#drum-shell-red)')
    shell.setAttribute('stroke', '#333')
    shell.setAttribute('stroke-width', '3')
    g.appendChild(shell)

    // Front head
    const head = document.createElementNS(SVG_NS, 'circle')
    head.setAttribute('cx', String(x))
    head.setAttribute('cy', String(y))
    head.setAttribute('r', String(r * 0.88))
    head.setAttribute('fill', 'url(#drum-kick-front)')
    head.setAttribute('stroke', '#555')
    head.setAttribute('stroke-width', '2')
    g.appendChild(head)

    // Sound hole
    const hole = document.createElementNS(SVG_NS, 'circle')
    hole.setAttribute('cx', String(x + r * 0.25))
    hole.setAttribute('cy', String(y - r * 0.15))
    hole.setAttribute('r', String(r * 0.18))
    hole.setAttribute('fill', '#080808')
    hole.setAttribute('stroke', '#222')
    hole.setAttribute('stroke-width', '1')
    g.appendChild(hole)

    // Decorative ring on head
    const ring = document.createElementNS(SVG_NS, 'circle')
    ring.setAttribute('cx', String(x))
    ring.setAttribute('cy', String(y))
    ring.setAttribute('r', String(r * 0.6))
    ring.setAttribute('fill', 'none')
    ring.setAttribute('stroke', '#333')
    ring.setAttribute('stroke-width', '1')
    ring.setAttribute('stroke-opacity', '0.4')
    g.appendChild(ring)

    // Legs
    for (const dx of [-r * 0.7, r * 0.7]) {
      const leg = document.createElementNS(SVG_NS, 'line')
      leg.setAttribute('x1', String(x + dx))
      leg.setAttribute('y1', String(y + r))
      leg.setAttribute('x2', String(x + dx * 1.1))
      leg.setAttribute('y2', String(y + r * 1.4))
      leg.setAttribute('stroke', '#666')
      leg.setAttribute('stroke-width', '2')
      g.appendChild(leg)
    }
  }

  private _addLabel(g: SVGGElement, pad: DrumPadData): void {
    const drumType = getDrumType(pad.sound_name)
    const fontSize = Math.max(9, pad.radius * 0.3)

    // Label position depends on drum type
    let labelY = pad.y
    if (drumType === 'kick') {
      labelY = pad.y + pad.radius * 0.35
    } else if (drumType === 'cymbal' || drumType === 'hihat') {
      labelY = pad.y
    }

    const label = document.createElementNS(SVG_NS, 'text')
    label.setAttribute('x', String(pad.x))
    label.setAttribute('y', String(labelY))
    label.setAttribute('text-anchor', 'middle')
    label.setAttribute('dominant-baseline', 'middle')
    label.setAttribute('fill', drumType === 'kick' ? '#888' : '#FFF')
    label.setAttribute('font-size', String(fontSize))
    label.setAttribute('font-family', "'Segoe UI', sans-serif")
    label.setAttribute('font-weight', '600')
    label.setAttribute('pointer-events', 'none')
    label.setAttribute('paint-order', 'stroke')
    label.setAttribute('stroke', 'rgba(0,0,0,0.6)')
    label.setAttribute('stroke-width', '2')
    label.setAttribute('stroke-linecap', 'round')
    label.setAttribute('stroke-linejoin', 'round')
    label.textContent = pad.name
    g.appendChild(label)
  }

  // -------------------------------------------------------------------------
  // Position updates (drag moves)
  // -------------------------------------------------------------------------

  private _updatePadPosition(g: SVGGElement, pad: DrumPadData): void {
    const currentCx = parseFloat(g.getAttribute('data-cx') ?? '0')
    const currentCy = parseFloat(g.getAttribute('data-cy') ?? '0')

    if (Math.abs(currentCx - pad.x) < 1 && Math.abs(currentCy - pad.y) < 1) {
      return
    }

    // Full re-render on position change
    g.innerHTML = ''
    g.setAttribute('data-cx', String(pad.x))
    g.setAttribute('data-cy', String(pad.y))
    g.style.transformOrigin = `${pad.x}px ${pad.y}px`

    const drumType = getDrumType(pad.sound_name)
    switch (drumType) {
      case 'cymbal':  this._renderCymbal(g, pad); break
      case 'hihat':   this._renderHiHat(g, pad); break
      case 'snare':   this._renderSnare(g, pad); break
      case 'kick':    this._renderKick(g, pad); break
      case 'tom':     this._renderTom(g, pad); break
    }
    this._addLabel(g, pad)
  }

  // -------------------------------------------------------------------------
  // Drag handling
  // -------------------------------------------------------------------------

  private _clientToSvg(clientX: number, clientY: number): { x: number; y: number } {
    const pt = this.svg.createSVGPoint()
    pt.x = clientX
    pt.y = clientY
    const ctm = this.svg.getScreenCTM()
    if (!ctm) return { x: clientX, y: clientY }
    const svgPt = pt.matrixTransform(ctm.inverse())
    return { x: svgPt.x, y: svgPt.y }
  }

  private _onPointerDown(e: PointerEvent, padName: string): void {
    e.stopPropagation()
    const g = this.padGroups.get(padName)
    if (!g) return

    const cx = parseFloat(g.getAttribute('data-cx') ?? '0')
    const cy = parseFloat(g.getAttribute('data-cy') ?? '0')
    const svgPos = this._clientToSvg(e.clientX, e.clientY)

    this.dragging = {
      name: padName,
      offsetX: svgPos.x - cx,
      offsetY: svgPos.y - cy,
    }

    this.svg.setPointerCapture(e.pointerId)
    g.style.opacity = '0.7'
    g.style.cursor = 'grabbing'
  }

  private _onPointerMove(e: PointerEvent): void {
    if (!this.dragging) return

    const g = this.padGroups.get(this.dragging.name)
    if (!g) return

    const svgPos = this._clientToSvg(e.clientX, e.clientY)
    const newCx = svgPos.x - this.dragging.offsetX
    const newCy = svgPos.y - this.dragging.offsetY

    // Use CSS transform for smooth drag preview
    const origCx = parseFloat(g.getAttribute('data-cx') ?? '0')
    const origCy = parseFloat(g.getAttribute('data-cy') ?? '0')
    const dx = newCx - origCx
    const dy = newCy - origCy
    g.style.transform = `translate(${dx}px, ${dy}px)`
  }

  private _onPointerUp(e: PointerEvent): void {
    if (!this.dragging) return

    const { name } = this.dragging
    this.dragging = null

    this.svg.releasePointerCapture(e.pointerId)

    const g = this.padGroups.get(name)
    if (!g) return

    const origCx = parseFloat(g.getAttribute('data-cx') ?? '0')
    const origCy = parseFloat(g.getAttribute('data-cy') ?? '0')

    // Parse transform to get final position
    const transform = g.style.transform
    let dx = 0, dy = 0
    const match = transform.match(/translate\(([-\d.]+)px,\s*([-\d.]+)px\)/)
    if (match) {
      dx = parseFloat(match[1])
      dy = parseFloat(match[2])
    }

    const finalX = origCx + dx
    const finalY = origCy + dy

    g.style.transform = ''
    g.style.opacity = '1'
    g.style.cursor = 'grab'

    this.onDragEnd(name, finalX, finalY)
  }
}
