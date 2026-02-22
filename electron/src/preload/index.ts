import { contextBridge } from 'electron'

contextBridge.exposeInMainWorld('dorumAPI', {
  platform: process.platform,
})
