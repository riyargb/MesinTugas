'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { toast } from 'sonner'
import {
  loadHistory,
  removeLocalHistory,
  deleteSupabaseHistory,
  downloadTextFile,
  type HistoryEntry,
} from '@/lib/history'

function formatTanggal(iso: string) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleString('id-ID', {
    day: 'numeric', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

export default function HistoryPage() {
  const [entries, setEntries] = useState<HistoryEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [openId, setOpenId] = useState<string | null>(null)

  useEffect(() => {
    loadHistory()
      .then(setEntries)
      .finally(() => setLoading(false))
  }, [])

  const handleDelete = async (entry: HistoryEntry) => {
    removeLocalHistory(entry.id)
    if (entry.source === 'supabase') await deleteSupabaseHistory(entry.id)
    setEntries(prev => prev.filter(e => e.id !== entry.id))
    toast.success('Riwayat dihapus')
  }

  const handleCopy = async (entry: HistoryEntry) => {
    try {
      await navigator.clipboard.writeText(entry.jawaban)
      toast.success('Jawaban disalin')
    } catch {
      toast.error('Gagal menyalin. Buka jawabannya lalu salin manual.')
    }
  }

  return (
    <div className="w-full bg-slate-50 min-h-screen">
      <div className="px-4 pt-4 pb-2">
        <h1 className="text-base font-semibold text-slate-900">Riwayat Tugas</h1>
        <p className="text-xs text-slate-500">Tugas yang pernah digenerate, bisa dibuka dan diunduh lagi</p>
      </div>

      <div className="px-4 pb-8 space-y-3 mt-2">
        {loading ? (
          <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
            <p className="text-slate-500 text-sm">Memuat riwayat...</p>
          </div>
        ) : entries.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
            <p className="text-slate-500 text-sm">Belum ada riwayat tugas</p>
            <p className="text-slate-400 text-xs mt-1">
              Tugas yang sudah digenerate akan muncul di sini.{' '}
              <Link href="/generate" className="text-blue-700 underline">Generate tugas pertama</Link>
            </p>
          </div>
        ) : (
          entries.map(entry => (
            <div key={entry.id} className="bg-white border border-slate-200 rounded-xl overflow-hidden">
              <div className="p-4">
                <div className="flex items-start justify-between gap-3 flex-wrap">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-900">
                      {entry.kode_matkul ? `${entry.kode_matkul} — ` : ''}{entry.nama_matkul || 'Mata kuliah'}
                    </p>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Tugas {entry.nomor_tugas} • {entry.format.toUpperCase()} • {formatTanggal(entry.created_at)}
                      {entry.source === 'local' ? ' • tersimpan di perangkat ini' : ''}
                    </p>
                  </div>
                  <div className="flex gap-2 shrink-0 flex-wrap">
                    <button
                      type="button"
                      onClick={() => setOpenId(openId === entry.id ? null : entry.id)}
                      className="h-8 px-3 rounded-lg bg-blue-900 hover:bg-blue-800 text-white text-xs font-medium transition-colors"
                    >
                      {openId === entry.id ? 'Tutup' : 'Lihat Jawaban'}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleCopy(entry)}
                      className="h-8 px-3 rounded-lg border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs font-medium transition-colors"
                    >
                      Salin
                    </button>
                    <button
                      type="button"
                      onClick={() => downloadTextFile(
                        `Tugas_${entry.kode_matkul || 'UT'}_${entry.nomor_tugas}.txt`,
                        entry.jawaban,
                      )}
                      className="h-8 px-3 rounded-lg border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs font-medium transition-colors"
                    >
                      Unduh TXT
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(entry)}
                      className="h-8 px-3 rounded-lg border border-red-200 hover:bg-red-50 text-red-600 text-xs font-medium transition-colors"
                    >
                      Hapus
                    </button>
                  </div>
                </div>
                {openId === entry.id && (
                  <div className="mt-3 max-h-[480px] overflow-y-auto rounded-lg border border-slate-100 bg-slate-50 p-4">
                    <pre className="whitespace-pre-wrap break-words text-sm leading-relaxed text-slate-800 font-sans">{entry.jawaban}</pre>
                  </div>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
