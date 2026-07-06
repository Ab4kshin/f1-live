export interface SessionInfo {
  date?: string | null
  time?: string | null
}

export interface Race {
  round?: string
  race_name: string
  circuit: string
  locality?: string
  country?: string
  date?: string
  time?: string
  sessions?: Record<string, SessionInfo>
}

export interface ResultRow {
  position: string
  driver: string
  code?: string
  team: string
  time?: string
  points: string
  status?: string
}

export interface RaceResults {
  race_name: string
  circuit: string
  date: string
  results: ResultRow[]
}

export interface DriverStanding {
  position: string
  points: string
  wins: string
  driver: string
  code?: string
  team?: string
}

export interface ConstructorStanding {
  position: string
  points: string
  wins: string
  team: string
  nationality?: string
}

export interface LivePosition {
  position: number
  driver_number: number
  code?: string
  name?: string
  team?: string
  team_color?: string
  gap?: string | number
  status?: string
}

export interface LivePoint {
  driver_number: number
  code?: string
  s?: number
  team_color?: string
  x: number
  y: number
}

export interface LiveStatus {
  is_live: boolean
  race_finished?: boolean
  session?: {
    session_name?: string
    session_type?: string
    country_name?: string
    circuit_short_name?: string
    date_start?: string
    lap?: number
    total_laps?: number
  } | null
}
