import { supabase } from '@/lib/supabase'

export interface HistoryEntry {
  id: string
  created_at: string
  kode_matkul: string
  nama_matkul: string
  nomor_tugas: number
  format: string
  jawaban: string
  source: 'local' | 'supabase'
}

const LOCAL_KEY = 'mesintugas:history:v1'
const LOCAL_LIMIT = 50
export const HISTORY_TABLE = 'tugas_history'

export function readLocalHistory(): HistoryEntry[] {
  try {
    const raw = window.localStorage.getItem(LOCAL_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.filter(
      (e): e is HistoryEntry =>
        e && typeof e.id === 'string' && typeof e.jawaban === 'string',
    )
  } catch {
    return []
  }
}

function writeLocalHistory(entries: HistoryEntry[]) {
  try {
    window.localStorage.setItem(
      LOCAL_KEY,
      JSON.stringify(entries.slice(0, LOCAL_LIMIT)),
    )
  } catch {
    // localStorage penuh/diblokir: riwayat lokal dilewati, jangan gagalkan generate.
  }
}

export function addLocalHistory(entry: Omit<HistoryEntry, 'source'>): HistoryEntry {
  const full: HistoryEntry = { ...entry, source: 'local' }
  const existing = readLocalHistory().filter(e => e.id !== full.id)
  writeLocalHistory([full, ...existing])
  return full
}

export function removeLocalHistory(id: string) {
  writeLocalHistory(readLocalHistory().filter(e => e.id !== id))
}

/**
 * Simpan ke Supabase bila tabel tugas_history sudah dibuat
 * (lihat supabase/tugas_history.sql). Gagal = diam saja,
 * riwayat lokal tetap menjadi cadangan.
 */
export async function saveHistoryToSupabase(
  entry: Omit<HistoryEntry, 'source'>,
): Promise<boolean> {
  try {
    const { data: { user } } = await supabase.auth.getUser()
    if (!user) return false
    const { error } = await supabase.from(HISTORY_TABLE).insert({
      id: entry.id,
      user_id: user.id,
      kode_matkul: entry.kode_matkul,
      nama_matkul: entry.nama_matkul,
      nomor_tugas: entry.nomor_tugas,
      format: entry.format,
      jawaban: entry.jawaban,
      created_at: entry.created_at,
    })
    return !error
  } catch {
    return false
  }
}

export async function fetchSupabaseHistory(): Promise<HistoryEntry[]> {
  try {
    const { data, error } = await supabase
      .from(HISTORY_TABLE)
      .select('id, created_at, kode_matkul, nama_matkul, nomor_tugas, format, jawaban')
      .order('created_at', { ascending: false })
      .limit(LOCAL_LIMIT)
    if (error || !data) return []
    return data.map(row => ({ ...row, source: 'supabase' as const }))
  } catch {
    return []
  }
}

export async function deleteSupabaseHistory(id: string): Promise<boolean> {
  try {
    const { error } = await supabase.from(HISTORY_TABLE).delete().eq('id', id)
    return !error
  } catch {
    return false
  }
}

/** Gabung riwayat lokal + Supabase, deduplikasi per id, terbaru dulu. */
export async function loadHistory(): Promise<HistoryEntry[]> {
  const local = readLocalHistory()
  const remote = await fetchSupabaseHistory()
  const byId = new Map<string, HistoryEntry>()
  for (const entry of [...remote, ...local]) {
    if (!byId.has(entry.id)) byId.set(entry.id, entry)
  }
  return [...byId.values()].sort((a, b) =>
    b.created_at.localeCompare(a.created_at),
  )
}

export function downloadTextFile(filename: string, text: string) {
  const blob = new Blob([text], { type: 'text/plain;charset=utf-8' })
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  window.URL.revokeObjectURL(url)
  document.body.removeChild(a)
}
