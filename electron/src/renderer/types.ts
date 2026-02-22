export interface Detection {
  label: string
  center: [number, number]
  confidence: number
}

export interface HitEvent {
  pad_name: string
  sound_name: string
  velocity: number
}

export interface MetronomeState {
  running: boolean
  bpm: number
  beat: number
  time_signature: number
  is_downbeat: boolean
}

export interface DrumPadData {
  name: string
  sound_name: string
  x: number
  y: number
  radius: number
  color: [number, number, number]
  input_type: string
}

export interface FreePlayState {
  mode: 'free_play'
  is_recording: boolean
  recent_hits: string[]
  fps: number
}

export interface NoteData {
  time: number
  pad_name: string
  hit: boolean
}

export interface ChartInfo {
  title: string
  artist: string
  bpm: number
  difficulty: number
  total_notes: number
  duration: number
}

export interface ScoreData {
  total_score: number
  combo: number
  max_combo: number
  accuracy: number
  rank: string
  judgments: Record<string, number>
  last_judgment: string | null
}

export interface RhythmGameState {
  mode: 'rhythm_game'
  state: 'READY' | 'PLAYING' | 'FINISHED'
  play_time: number
  chart_info: ChartInfo
  score: ScoreData | null
  notes_in_window: NoteData[]
  fps: number
}

export type GameState = FreePlayState | RhythmGameState

export interface FrameMessage {
  type: 'frame'
  frame: string  // base64 JPEG
  timestamp: number
  detections: Detection[]
  hits: HitEvent[]
  game_state: GameState
  drum_layout: DrumPadData[]
  hihat_open: boolean
  metronome: MetronomeState
}

export interface UpdatePadCommand {
  type: 'update_pad'
  pad_name: string
  x: number
  y: number
}

export interface SimpleCommand {
  type: 'switch_mode' | 'start_game' | 'next_chart' | 'toggle_recording' | 'toggle_debug' | 'toggle_metronome' | 'bpm_up' | 'bpm_down' | 'toggle_double_kick'
}

export type Command = UpdatePadCommand | SimpleCommand
