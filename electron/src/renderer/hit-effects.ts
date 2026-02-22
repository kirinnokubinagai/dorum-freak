export class HitEffects {
  private container: HTMLElement
  private styleInjected = false

  constructor(container: HTMLElement) {
    this.container = container
    this._injectStyles()
  }

  showHit(x: number, y: number, color: [number, number, number], velocity: number = 100): void {
    const r = color[2]
    const g = color[1]
    const b = color[0]

    const intensity = Math.min(1.0, velocity / 127)

    // Ring size and duration scale with velocity
    const ringSize = 40 + intensity * 60
    const ringDuration = 0.2 + intensity * 0.2

    const ring = document.createElement('div')
    ring.style.position = 'absolute'
    ring.style.left = `${x}px`
    ring.style.top = `${y}px`
    ring.style.width = `${ringSize}px`
    ring.style.height = `${ringSize}px`
    ring.style.marginLeft = `${-ringSize / 2}px`
    ring.style.marginTop = `${-ringSize / 2}px`
    ring.style.borderRadius = '50%'
    ring.style.border = `${2 + intensity * 3}px solid rgba(${r}, ${g}, ${b}, ${0.6 + intensity * 0.4})`
    ring.style.pointerEvents = 'none'
    ring.style.animation = `hit-ring ${ringDuration}s ease-out forwards`
    this.container.appendChild(ring)
    ring.addEventListener('animationend', () => ring.remove())

    // Flash circle
    const flashSize = 10 + intensity * 20
    const flash = document.createElement('div')
    flash.style.position = 'absolute'
    flash.style.left = `${x}px`
    flash.style.top = `${y}px`
    flash.style.width = `${flashSize}px`
    flash.style.height = `${flashSize}px`
    flash.style.marginLeft = `${-flashSize / 2}px`
    flash.style.marginTop = `${-flashSize / 2}px`
    flash.style.borderRadius = '50%'
    flash.style.background = `rgba(${r}, ${g}, ${b}, ${0.5 + intensity * 0.5})`
    flash.style.pointerEvents = 'none'
    flash.style.animation = `hit-flash ${0.1 + intensity * 0.1}s ease-out forwards`
    this.container.appendChild(flash)
    flash.addEventListener('animationend', () => flash.remove())

    // Strong hits get a second outer ring
    if (intensity > 0.7) {
      const outerSize = ringSize * 1.5
      const outer = document.createElement('div')
      outer.style.position = 'absolute'
      outer.style.left = `${x}px`
      outer.style.top = `${y}px`
      outer.style.width = `${outerSize}px`
      outer.style.height = `${outerSize}px`
      outer.style.marginLeft = `${-outerSize / 2}px`
      outer.style.marginTop = `${-outerSize / 2}px`
      outer.style.borderRadius = '50%'
      outer.style.border = `1px solid rgba(255, 255, 255, ${(intensity - 0.7) * 2})`
      outer.style.pointerEvents = 'none'
      outer.style.animation = `hit-ring ${ringDuration * 1.3}s ease-out forwards`
      this.container.appendChild(outer)
      outer.addEventListener('animationend', () => outer.remove())
    }
  }

  // -------------------------------------------------------------------------
  // Private helpers
  // -------------------------------------------------------------------------

  private _injectStyles(): void {
    if (this.styleInjected) return
    this.styleInjected = true

    const style = document.createElement('style')
    style.textContent = `
      @keyframes hit-ring {
        0%   { transform: scale(0.3); opacity: 1; }
        100% { transform: scale(1.5); opacity: 0; }
      }
      @keyframes hit-flash {
        0%   { transform: scale(1); opacity: 1; }
        100% { transform: scale(0); opacity: 0; }
      }
    `
    document.head.appendChild(style)
  }
}
