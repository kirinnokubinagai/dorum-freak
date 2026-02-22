import { FrameMessage, Command } from './types'

type MessageHandler = (msg: FrameMessage) => void
type StatusHandler = (connected: boolean) => void

export class DrumWebSocket {
  private ws: WebSocket | null = null
  private url: string
  private onMessage: MessageHandler
  private onStatus: StatusHandler
  private reconnectDelay = 1000
  private maxReconnectDelay = 10000
  private shouldReconnect = true

  constructor(port: number, onMessage: MessageHandler, onStatus: StatusHandler) {
    this.url = `ws://localhost:${port}`
    this.onMessage = onMessage
    this.onStatus = onStatus
  }

  connect(): void {
    this.shouldReconnect = true
    this._connect()
  }

  private _connect(): void {
    this.ws = new WebSocket(this.url)

    this.ws.onopen = () => {
      this.reconnectDelay = 1000
      this.onStatus(true)
    }

    this.ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data) as FrameMessage
        if (msg.type === 'frame') {
          this.onMessage(msg)
        }
      } catch { /* ignore parse errors */ }
    }

    this.ws.onclose = () => {
      this.onStatus(false)
      if (this.shouldReconnect) {
        setTimeout(() => this._connect(), this.reconnectDelay)
        this.reconnectDelay = Math.min(this.reconnectDelay * 2, this.maxReconnectDelay)
      }
    }

    this.ws.onerror = () => {
      this.ws?.close()
    }
  }

  send(command: Command): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(command))
    }
  }

  disconnect(): void {
    this.shouldReconnect = false
    this.ws?.close()
  }
}
