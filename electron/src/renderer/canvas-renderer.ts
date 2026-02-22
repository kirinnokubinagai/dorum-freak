import { Detection } from './types'

export class CanvasRenderer {
  private canvas: HTMLCanvasElement
  private ctx: CanvasRenderingContext2D
  private img: HTMLImageElement
  private frameWidth = 0
  private frameHeight = 0

  constructor(container: HTMLElement) {
    this.canvas = document.createElement('canvas')
    this.canvas.style.width = '100%'
    this.canvas.style.height = '100%'
    this.canvas.style.objectFit = 'contain'
    this.canvas.style.position = 'absolute'
    this.canvas.style.top = '0'
    this.canvas.style.left = '0'
    container.appendChild(this.canvas)

    this.ctx = this.canvas.getContext('2d')!
    this.img = new Image()
  }

  get width(): number { return this.frameWidth }
  get height(): number { return this.frameHeight }
  get element(): HTMLCanvasElement { return this.canvas }

  drawFrame(base64: string): void {
    this.img.onload = () => {
      if (this.frameWidth !== this.img.width || this.frameHeight !== this.img.height) {
        this.frameWidth = this.img.width
        this.frameHeight = this.img.height
        this.canvas.width = this.frameWidth
        this.canvas.height = this.frameHeight
      }
      this.ctx.drawImage(this.img, 0, 0)
    }
    this.img.src = `data:image/jpeg;base64,${base64}`
  }

  drawDetections(detections: Detection[]): void {
    this.ctx.save()
    for (const det of detections) {
      const [x, y] = det.center
      this.ctx.beginPath()
      this.ctx.arc(x, y, 5, 0, Math.PI * 2)
      this.ctx.fillStyle = 'rgba(255, 0, 0, 0.8)'
      this.ctx.fill()

      this.ctx.font = '12px monospace'
      this.ctx.fillStyle = 'red'
      this.ctx.fillText(`${det.label} ${det.confidence.toFixed(2)}`, x + 10, y)
    }
    this.ctx.restore()
  }
}
