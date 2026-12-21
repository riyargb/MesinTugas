'use client'

import { useState, useRef, useEffect } from 'react'
import { supabase } from '@/lib/supabase'
import {
  addLocalHistory,
  saveHistoryToSupabase,
  downloadTextFile,
} from '@/lib/history'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Separator } from '@/components/ui/separator'
import { toast } from 'sonner'

const API_URL = process.env.NEXT_PUBLIC_API_URL

const MATA_KULIAH = [
  { kode: 'EKMA4116', nama: 'Pengantar Manajemen' },
  { kode: 'EMBS4321', nama: 'Sistem Informasi Manajemen' },
  { kode: 'MSIM4201', nama: 'Sistem Operasi' },
  { kode: 'MSIM4202', nama: 'Struktur Data' },
  { kode: 'STSI4102', nama: 'Algoritma dan Pemrograman' },
  { kode: 'STSI4105', nama: 'Basis Data' },
  { kode: 'STSI4205', nama: 'Jaringan Komputer' },
  { kode: 'STSI4206', nama: 'Proses Bisnis' },
  { kode: 'MATA4101', nama: 'Pengantar Matematika' },
  { kode: 'MKKI4201', nama: 'Pengantar Statistika' },
  { kode: 'STMA4113', nama: 'Aljabar Linear Elementer' },
  { kode: 'MKWN4108', nama: 'Bahasa Indonesia' },
  { kode: 'MKDI4201', nama: 'Bahasa Inggris' },
  { kode: 'MKWN4110', nama: 'Pancasila' },
  { kode: 'Lainnya', nama: 'Lainnya (ketik manual)' },
]

const FAKULTAS = [
  { value: 'Fakultas Hukum, Ilmu Sosial dan Ilmu Politik', label: 'FHISIP — Fakultas Hukum, Ilmu Sosial dan Ilmu Politik' },
  { value: 'Fakultas Keguruan dan Ilmu Pendidikan', label: 'FKIP — Fakultas Keguruan dan Ilmu Pendidikan' },
  { value: 'Fakultas Ekonomi dan Bisnis', label: 'FEB — Fakultas Ekonomi dan Bisnis' },
  { value: 'Fakultas Sains dan Teknologi', label: 'FST — Fakultas Sains dan Teknologi' },
]

const IDENTITY_KEY = 'mesintugas:identity:v1'
const USAGE_KEY = 'mesintugas:usage:v1'
const FREE_LIMIT = 3
const LIFETIME_PRICE = 'Rp25.000'

interface GenerateResult {
  filename: string
  format: string
  jawaban: string
  referensi: { type?: string; title?: string; link?: string }[]
  fileBlob: Blob | null
}

const UPBJJ = [
  'Jakarta Barat', 'Jakarta Timur', 'Jakarta Selatan',
  'Jakarta Utara', 'Bandung', 'Surabaya', 'Medan',
  'Makassar', 'Yogyakarta', 'Semarang', 'Malang', 'Lainnya',
]

async function extractPdfText(file: File, accessToken: string): Promise<string> {
  return new Promise((resolve, reject) => {
    const doExtract = async () => {
      try {
        const pdfjsLib = (window as any).pdfjsLib
        pdfjsLib.GlobalWorkerOptions.workerSrc =
          'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js'
        const arrayBuffer = await file.arrayBuffer()
        const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise
        if (pdf.numPages > 25) throw new Error('PDF maksimal 25 halaman untuk mencegah proses terlalu lama.')
        let text = ''
        for (let i = 1; i <= pdf.numPages; i++) {
          const page = await pdf.getPage(i)
          const content = await page.getTextContent()
          const pageText = content.items.map((s: any) => s.str).join(' ').trim()
          if (pageText.length > 20) {
            text += pageText + '\n'
            continue
          }

          // Scanned page fallback: render the page to a compressed image and use OCR.
          const viewport = page.getViewport({ scale: 1.35 })
          const canvas = document.createElement('canvas')
          canvas.width = Math.ceil(viewport.width)
          canvas.height = Math.ceil(viewport.height)
          const context = canvas.getContext('2d')
          if (!context) throw new Error('Tidak dapat menyiapkan canvas untuk OCR PDF.')
          await page.render({ canvasContext: context, viewport }).promise
          const blob = await new Promise<Blob>((resolveBlob, rejectBlob) => {
            canvas.toBlob(
              value => value ? resolveBlob(value) : rejectBlob(new Error('Gagal merender halaman PDF.')),
              'image/jpeg',
              0.78,
            )
          })
          const pageFile = new File([blob], `pdf-page-${i}.jpg`, { type: 'image/jpeg' })
          text += (await extractImageText(pageFile, accessToken)) + '\n'
          canvas.width = 0
          canvas.height = 0
        }
        resolve(text.trim())
      } catch (e) {
        reject(e)
      }
    }
    if ((window as any).pdfjsLib) {
      doExtract()
    } else {
      const script = document.createElement('script')
      script.src = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js'
      script.onload = () => doExtract()
      script.onerror = () => reject(new Error('Gagal load PDF.js'))
      document.head.appendChild(script)
    }
  })
}

async function extractDocxText(file: File): Promise<string> {
  const mammoth = await import('mammoth')
  const arrayBuffer = await file.arrayBuffer()
  const result = await mammoth.extractRawText({ arrayBuffer })
  return result.value
}

async function extractXlsxText(file: File): Promise<string> {
  const XLSX = await import('xlsx')
  const arrayBuffer = await file.arrayBuffer()
  const workbook = XLSX.read(arrayBuffer, { type: 'array' })
  let text = ''
  workbook.SheetNames.forEach((sheetName: string) => {
    const sheet = workbook.Sheets[sheetName]
    text += XLSX.utils.sheet_to_csv(sheet) + '\n'
  })
  return text.trim()
}

async function extractImageText(file: File, accessToken: string): Promise<string> {
  const formData = new FormData()
  formData.append('image', file)

  const res = await fetch('/api/ocr', {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: formData,
  })

  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.error || `OCR gagal (HTTP ${res.status})`)
  }
  if (typeof data.text !== 'string' || !data.text.trim()) {
    throw new Error('OCR tidak mengembalikan teks')
  }
  return data.text
}

async function extractFileContent(file: File, accessToken: string): Promise<string> {
  const type = file.type
  if (type === 'application/pdf') return extractPdfText(file, accessToken)
  if (type === 'text/plain' || type === 'text/csv') return file.text()
  if (type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document') return extractDocxText(file)
  if (type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet') return extractXlsxText(file)
  return ''
}

function readSavedIdentity(): Record<string, string> {
  if (typeof window === 'undefined') return {}
  try {
    return JSON.parse(window.localStorage.getItem(IDENTITY_KEY) || '{}')
  } catch {
    return {}
  }
}

export default function GeneratePage() {
  // Dashboard hanya me-render halaman ini setelah cek login di client,
  // jadi membaca localStorage saat inisialisasi state aman dari hydration.
  const [savedIdentity] = useState(readSavedIdentity)
  const [loading, setLoading] = useState(false)
  const [extracting, setExtracting] = useState(false)
  const [fakultas, setFakultas] = useState<string>(savedIdentity.fakultas || '')
  const [upbjj, setUpbjj] = useState<string>(savedIdentity.upbjj || '')
  const [kodeMatkul, setKodeMatkul] = useState<string>('')
  const [namaMatkul, setNamaMatkul] = useState<string>('')
  const [nomorTugas, setNomorTugas] = useState<string>('1')
  const [format, setFormat] = useState<string>('pdf')
  const [withExplanation, setWithExplanation] = useState(true)
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [extractedText, setExtractedText] = useState('')
  const [isImage, setIsImage] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [nama, setNama] = useState(savedIdentity.nama || '')
  const [nim, setNim] = useState(savedIdentity.nim || '')
  const [prodi, setProdi] = useState(savedIdentity.prodi || '')
  const [kodeKelas, setKodeKelas] = useState(savedIdentity.kodeKelas || '')
  const [soalManual, setSoalManual] = useState('')
  const [telegramId, setTelegramId] = useState(savedIdentity.telegramId || '')
  const [matkulCustom, setMatkulCustom] = useState('')
  const [result, setResult] = useState<GenerateResult | null>(null)
  const [usageCount, setUsageCount] = useState(0)
  const [isLifetime, setIsLifetime] = useState(false)
  const [showPaywall, setShowPaywall] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const resultRef = useRef<HTMLDivElement>(null)

  // Nama diisi dari akun bila belum pernah tersimpan.
  useEffect(() => {
    if (savedIdentity.nama) return
    supabase.auth.getUser().then(({ data: { user } }) => {
      const namaAkun = user?.user_metadata?.nama_lengkap
      if (namaAkun) setNama(namaAkun)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Kuota: 3x generate gratis per akun, sesudah itu Lifetime.
  useEffect(() => {
    const local = parseInt(window.localStorage.getItem(USAGE_KEY) || '0') || 0
    setUsageCount(local)
    supabase.auth.getUser().then(async ({ data: { user } }) => {
      if (!user) return
      const { data } = await supabase.from('generate_usage')
        .select('usage_count,is_lifetime').eq('user_id', user.id).maybeSingle()
      if (data) {
        setUsageCount(Math.max(local, data.usage_count || 0))
        setIsLifetime(!!data.is_lifetime)
      }
    })
  }, [])

  // Simpan identitas tiap berubah agar tidak ketik ulang.
  useEffect(() => {
    try {
      window.localStorage.setItem(IDENTITY_KEY, JSON.stringify({
        nama, nim, prodi, fakultas, upbjj, kodeKelas, telegramId,
      }))
    } catch { /* abaikan */ }
  }, [nama, nim, prodi, fakultas, upbjj, kodeKelas, telegramId])

  const handleMatkulChange = (value: string) => {
    const selected = MATA_KULIAH.find(m => m.kode === value)
    if (selected) {
      setKodeMatkul(selected.kode)
      setNamaMatkul(selected.nama)
    }
  }

  const handleFile = async (file: File) => {
    const allowed = [
      'application/pdf', 'image/png', 'image/jpeg',
      'text/plain', 'text/csv',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    ]
    if (!allowed.includes(file.type)) {
      toast.error('Format tidak didukung')
      return
    }
    if (file.size > 15 * 1024 * 1024) {
      toast.error('Ukuran file maksimal 15 MB')
      return
    }
    setUploadedFile(file)
    setExtractedText('')
    setIsImage(file.type.startsWith('image/'))
    if (!file.type.startsWith('image/')) {
      setExtracting(true)
      toast.info('Membaca isi file...')
      try {
        const { data: { session } } = await supabase.auth.getSession()
        if (!session?.access_token) throw new Error('Sesi login berakhir. Silakan login kembali.')
        const text = await extractFileContent(file, session.access_token)
        setExtractedText(text)
        toast.success('File dibaca! ' + text.length + ' karakter')
      } catch {
        toast.error('Gagal baca file. Tulis soal manual.')
      } finally {
        setExtracting(false)
      }
    } else {
      toast.success('Gambar dipilih')
    }
  }

  const catatGenerate = async () => {
    const next = usageCount + 1
    setUsageCount(next)
    try { window.localStorage.setItem(USAGE_KEY, String(next)) } catch { /* abaikan */ }
    const { data: { user } } = await supabase.auth.getUser()
    if (user) {
      await supabase.from('generate_usage').upsert(
        { user_id: user.id, usage_count: next }, { onConflict: 'user_id' })
    }
    if (!isLifetime && next >= FREE_LIMIT) {
      toast.info('Kuota gratis habis. Generate berikutnya butuh Lifetime ' + LIFETIME_PRICE + '.')
    }
  }

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!uploadedFile && !soalManual.trim()) {
      toast.error('Upload file soal atau tulis soal manual')
      return
    }
    if (!isLifetime && usageCount >= FREE_LIMIT) { setShowPaywall(true); return }
    if (!kodeMatkul) { toast.error('Pilih mata kuliah'); return }
    if (!nama || !nim || !prodi || !fakultas || !upbjj || !kodeKelas) {
      toast.error('Lengkapi identitas mahasiswa')
      return
    }

    setLoading(true)
    toast.info('Sedang memproses tugas...')

    try {
      const { data: { session } } = await supabase.auth.getSession()
      if (!session?.access_token) throw new Error('Sesi login berakhir. Silakan login kembali.')
      if (!API_URL) throw new Error('API generator belum dikonfigurasi.')
      const effectiveKode = kodeMatkul === 'Lainnya' ? matkulCustom.split('|')[0]?.trim() : kodeMatkul
      const effectiveNama = kodeMatkul === 'Lainnya' ? matkulCustom.split('|')[1]?.trim() || matkulCustom : namaMatkul

      let soalFinal = soalManual
      if (uploadedFile) {
        if (isImage) {
          toast.info('Membaca gambar soal...')
          const imageText = await extractImageText(uploadedFile, session?.access_token || '')
          soalFinal = imageText + (soalManual ? '\n\n' + soalManual : '')
        } else if (extractedText) {
          soalFinal = extractedText + (soalManual ? '\n\nCatatan: ' + soalManual : '')
        }
      }

      if (!soalFinal.trim()) {
        toast.error('Soal tidak berhasil diekstrak. Tulis manual.')
        setLoading(false)
        return
      }

      const payload = {
        nama, nim, prodi, fakultas, upbjj,
        kode_matkul: effectiveKode,
        nama_matkul: effectiveNama,
        kode_kelas: kodeKelas,
        nomor_tugas: parseInt(nomorTugas),
        soal: soalFinal,
        format,
        with_explanation: withExplanation,
        telegram_id: telegramId || null,
      }

      const res = await fetch(`${API_URL.replace(/\/$/, '')}/generate/tugas?response=json`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${session?.access_token || ''}`,
        },
        body: JSON.stringify(payload),
      })

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}))
        throw new Error(errorData.detail || errorData.error || `Generator gagal (HTTP ${res.status})`)
      }
      const contentType = res.headers.get('content-type') || ''
      const fallbackFilename = `Tugas_${nim}_${nomorTugas}.${format === 'excel' ? 'xlsx' : format}`

      const downloadBlob = (blob: Blob, filename: string) => {
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = filename
        document.body.appendChild(a)
        a.click()
        window.URL.revokeObjectURL(url)
        document.body.removeChild(a)
      }

      if (contentType.includes('application/json')) {
        const data = await res.json().catch(() => ({}))
        if (typeof data.jawaban !== 'string' || !data.jawaban.trim()) {
          throw new Error(data.detail || data.error || 'Backend tidak mengembalikan jawaban.')
        }
        let fileBlob: Blob | null = null
        if (typeof data.file_base64 === 'string' && data.file_base64) {
          const binary = window.atob(data.file_base64)
          const bytes = new Uint8Array(binary.length)
          for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
          fileBlob = new Blob([bytes], { type: data.content_type || 'application/octet-stream' })
        }
        const filename = data.filename || fallbackFilename
        setResult({
          filename,
          format,
          jawaban: data.jawaban,
          referensi: Array.isArray(data.referensi) ? data.referensi : [],
          fileBlob,
        })
        // Riwayat: lokal selalu, Supabase bila tabelnya sudah dibuat.
        const entry = {
          id: crypto.randomUUID(),
          created_at: new Date().toISOString(),
          kode_matkul: effectiveKode || '',
          nama_matkul: effectiveNama || '',
          nomor_tugas: parseInt(nomorTugas),
          format,
          jawaban: data.jawaban,
        }
        addLocalHistory(entry)
        saveHistoryToSupabase(entry)
        if (fileBlob) downloadBlob(fileBlob, filename)
        catatGenerate()
        toast.success('Tugas berhasil digenerate! Pratinjau ada di bawah.')
        setTimeout(() => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100)
      } else {
        // Backend lama yang belum mendukung response=json: unduh file seperti biasa.
        const blob = await res.blob()
        if (!blob.size) throw new Error('File hasil kosong.')
        downloadBlob(blob, fallbackFilename)
        catatGenerate()
        toast.success('Tugas berhasil digenerate!')
      }
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Gagal generate tugas. Coba lagi.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="w-full bg-slate-50 min-h-screen">
      <form onSubmit={handleGenerate}>
        <div className="px-4 pt-4 pb-2">
          <h1 className="text-base font-semibold text-slate-900">Generate Tugas</h1>
          <p className="text-xs text-slate-500">Isi form untuk menghasilkan jawaban tugas otomatis</p>
          <p className="text-xs mt-1 font-medium text-slate-600">
            {isLifetime
              ? 'Lifetime aktif — generate tanpa batas.'
              : usageCount >= FREE_LIMIT
                ? 'Kuota gratis habis. Aktifkan Lifetime ' + LIFETIME_PRICE + ' untuk lanjut.'
                : 'Kuota gratis: ' + Math.max(0, FREE_LIMIT - usageCount) + 'x generate tersisa.'}
          </p>
        </div>

        <div className="mx-4 mt-2 bg-white rounded-xl border border-slate-200 overflow-hidden">
          <div className="px-4 py-2 bg-slate-50 border-b border-slate-100">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Identitas Mahasiswa</p>
          </div>
          <div className="p-4 space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <p className="text-xs font-medium text-slate-600 mb-1">Nama Lengkap</p>
                <input value={nama} onChange={e => setNama(e.target.value)} type="text" placeholder="Nama lengkap" required className="w-full h-9 px-3 text-sm border border-slate-200 rounded-lg outline-none focus:border-blue-500 bg-white" />
              </div>
              <div>
                <p className="text-xs font-medium text-slate-600 mb-1">NIM</p>
                <input value={nim} onChange={e => setNim(e.target.value)} type="text" placeholder="cth: 053112116" required className="w-full h-9 px-3 text-sm border border-slate-200 rounded-lg outline-none focus:border-blue-500 bg-white font-mono" />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <p className="text-xs font-medium text-slate-600 mb-1">Program Studi</p>
                <input value={prodi} onChange={e => setProdi(e.target.value)} type="text" placeholder="cth: Sistem Informasi" required className="w-full h-9 px-3 text-sm border border-slate-200 rounded-lg outline-none focus:border-blue-500 bg-white" />
              </div>
              <div>
                <p className="text-xs font-medium text-slate-600 mb-1">Fakultas</p>
                <Select value={fakultas || undefined} onValueChange={(v: string) => setFakultas(v ?? "")}>
                  <SelectTrigger className="h-9 text-sm w-full">
                    <SelectValue placeholder="Pilih" />
                  </SelectTrigger>
                  <SelectContent>
                    {FAKULTAS.map(f => <SelectItem key={f.value} value={f.value}>{f.label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <p className="text-xs font-medium text-slate-600 mb-1">UPBJJ/UT Daerah</p>
                <Select value={upbjj || undefined} onValueChange={(v: string) => setUpbjj(v ?? "")}>
                  <SelectTrigger className="h-9 text-sm w-full">
                    <SelectValue placeholder="Pilih" />
                  </SelectTrigger>
                  <SelectContent>
                    {UPBJJ.map(u => <SelectItem key={u} value={u}>{u}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <p className="text-xs font-medium text-slate-600 mb-1">Kode Kelas</p>
                <input value={kodeKelas} onChange={e => setKodeKelas(e.target.value)} type="text" placeholder="cth: 42" required className="w-full h-9 px-3 text-sm border border-slate-200 rounded-lg outline-none focus:border-blue-500 bg-white" />
              </div>
            </div>
          </div>
        </div>

        <div className="mx-4 mt-3 bg-white rounded-xl border border-slate-200 overflow-hidden">
          <div className="px-4 py-2 bg-slate-50 border-b border-slate-100">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Detail Tugas</p>
          </div>
          <div className="p-4 space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <p className="text-xs font-medium text-slate-600 mb-1">Mata Kuliah</p>
                <Select value={kodeMatkul || undefined} onValueChange={(v: string) => handleMatkulChange(v ?? "")}>
                  <SelectTrigger className="h-9 text-sm w-full">
                    <SelectValue placeholder="Pilih" />
                  </SelectTrigger>
                  <SelectContent>
                    {MATA_KULIAH.map(m => <SelectItem key={m.kode} value={m.kode}>{m.kode === 'Lainnya' ? m.nama : `${m.kode} — ${m.nama}`}</SelectItem>)}
                  </SelectContent>
                </Select>
                {kodeMatkul === 'Lainnya' && (
                  <input value={matkulCustom} onChange={e => setMatkulCustom(e.target.value)} type="text" placeholder="cth: EKMA4116 | Pengantar Manajemen" className="w-full h-9 px-3 text-sm border border-slate-200 rounded-lg outline-none focus:border-blue-500 bg-white mt-2" />
                )}
              </div>
              <div>
                <p className="text-xs font-medium text-slate-600 mb-1">Nomor Tugas</p>
                <Select value={nomorTugas} onValueChange={(v: string) => setNomorTugas(v ?? "1")}>
                  <SelectTrigger className="h-9 text-sm w-full">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="1">Tugas 1</SelectItem>
                    <SelectItem value="2">Tugas 2</SelectItem>
                    <SelectItem value="3">Tugas 3</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div>
              <p className="text-xs font-medium text-slate-600 mb-1">Format Output</p>
              <Select value={format} onValueChange={(v: string) => setFormat(v ?? "pdf")}>
                <SelectTrigger className="h-9 text-sm w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="pdf">PDF</SelectItem>
                  <SelectItem value="docx">Word (DOCX)</SelectItem>
                  <SelectItem value="txt">Text (TXT)</SelectItem>
                  <SelectItem value="csv">CSV</SelectItem>
                  <SelectItem value="excel">Excel (XLSX)</SelectItem>
                  <SelectItem value="png">PNG</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <p className="text-xs font-medium text-slate-600 mb-1">Upload File Soal</p>
              {!uploadedFile ? (
                <div
                  className={`border-2 border-dashed rounded-lg p-4 text-center cursor-pointer transition-colors ${dragging ? 'border-blue-600 bg-blue-50' : 'border-slate-200 hover:border-slate-300'}`}
                  onDragOver={e => { e.preventDefault(); setDragging(true) }}
                  onDragLeave={() => setDragging(false)}
                  onDrop={e => { e.preventDefault(); setDragging(false); const f = e.dataTransfer.files[0]; if (f) handleFile(f) }}
                  onClick={() => fileInputRef.current?.click()}
                >
                  <input ref={fileInputRef} type="file" accept=".pdf,.png,.jpg,.jpeg,.txt,.csv,.docx,.xlsx" className="hidden" onChange={e => { const f = e.target.files?.[0]; if (f) handleFile(f); e.currentTarget.value = '' }} />
                  <p className="text-sm font-medium text-slate-600">Klik atau drag file ke sini</p>
                  <p className="text-xs text-slate-400 mt-1">PDF, PNG, JPG, TXT, CSV, DOCX, XLSX</p>
                </div>
              ) : (
                <div className="border border-slate-200 rounded-lg overflow-hidden">
                  <div className="flex items-center justify-between bg-blue-50 border-b border-blue-100 px-3 py-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <div className="w-2 h-2 rounded-full bg-blue-500 shrink-0" />
                      <span className="text-sm text-slate-700 truncate font-medium">{uploadedFile.name}</span>
                      <span className="text-xs text-slate-400 shrink-0">{(uploadedFile.size / 1024).toFixed(0)} KB</span>
                    </div>
                    <button type="button" onClick={() => { setUploadedFile(null); setExtractedText(''); setIsImage(false); if (fileInputRef.current) fileInputRef.current.value = '' }} className="text-red-500 text-xs ml-2 shrink-0">Hapus</button>
                  </div>
                  {extracting && (
                    <div className="px-3 py-2 text-xs text-slate-500 bg-white">Membaca isi file...</div>
                  )}
                  {extractedText && !extracting && (
                    <div className="px-3 py-2 bg-green-50">
                      <p className="text-xs text-green-700 font-medium">Berhasil dibaca: {extractedText.length} karakter</p>
                      <p className="text-xs text-green-600 mt-0.5 line-clamp-2">{extractedText.slice(0, 120)}...</p>
                    </div>
                  )}
                  {isImage && !extracting && (
                    <div className="px-3 py-2 bg-amber-50">
                      <p className="text-xs text-amber-700">Gambar akan dibaca AI saat generate</p>
                    </div>
                  )}
                </div>
              )}
            </div>

            <div>
              <p className="text-xs font-medium text-slate-600 mb-1">Tulis Soal Manual <span className="text-slate-400 font-normal">(opsional)</span></p>
              <textarea value={soalManual} onChange={e => setSoalManual(e.target.value)} placeholder="Ketik soal tambahan atau jika tidak upload file..." rows={3} className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg outline-none focus:border-blue-500 bg-white resize-none" />
            </div>
          </div>
        </div>

        <div className="mx-4 mt-3 bg-white rounded-xl border border-slate-200 overflow-hidden">
          <div className="px-4 py-2 bg-slate-50 border-b border-slate-100">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Pengaturan</p>
          </div>
          <div className="p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-700">Penjelasan Detail</p>
                <p className="text-xs text-slate-400 mt-0.5">Jawaban lengkap step by step</p>
              </div>
              <button
                type="button"
                onClick={() => setWithExplanation(!withExplanation)}
                className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors shrink-0 ${withExplanation ? 'bg-blue-900' : 'bg-slate-200'}`}
              >
                <span className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${withExplanation ? 'translate-x-6' : 'translate-x-1'}`} />
              </button>
            </div>
            <Separator />
            <div>
              <p className="text-xs font-medium text-slate-600 mb-1">ID Telegram <span className="text-slate-400 font-normal">(opsional)</span></p>
              <input value={telegramId} onChange={e => setTelegramId(e.target.value)} type="text" placeholder="cth: 123456789" className="w-full h-9 px-3 text-sm border border-slate-200 rounded-lg outline-none focus:border-blue-500 bg-white font-mono" />
              <p className="text-xs text-slate-400 mt-1">Kosongkan jika tidak ingin dikirim ke Telegram</p>
            </div>
          </div>
        </div>

        <div className="px-4 mt-4 pb-8">
          <button
            type="submit"
            disabled={loading || extracting}
            className="w-full bg-blue-900 hover:bg-blue-800 disabled:opacity-50 text-white h-11 rounded-xl text-sm font-semibold transition-colors"
          >
            {loading ? 'Sedang memproses...' : extracting ? 'Membaca file...' : 'Generate Tugas'}
          </button>
        </div>

        {result && (
          <div ref={resultRef} className="mx-4 mb-8 bg-white rounded-xl border border-green-200 overflow-hidden">
            <div className="px-4 py-2 bg-green-50 border-b border-green-100 flex items-center justify-between gap-2 flex-wrap">
              <p className="text-xs font-semibold text-green-800 uppercase tracking-wider">Hasil — Pratinjau Jawaban</p>
              <p className="text-xs text-green-700">{result.filename}</p>
            </div>
            <div className="p-4">
              <div className="max-h-[480px] overflow-y-auto rounded-lg border border-slate-100 bg-slate-50 p-4">
                <pre className="whitespace-pre-wrap break-words text-sm leading-relaxed text-slate-800 font-sans">{result.jawaban}</pre>
              </div>
              {result.referensi.length > 0 && (
                <div className="mt-3">
                  <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">Referensi</p>
                  <ul className="space-y-1">
                    {result.referensi.map((ref, i) => (
                      <li key={i} className="text-xs text-slate-600">
                        {ref.type ? `[${ref.type}] ` : ''}
                        {ref.link ? (
                          <a href={ref.link} target="_blank" rel="noopener noreferrer" className="text-blue-700 underline break-all">{ref.title || ref.link}</a>
                        ) : (ref.title || '-')}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(result.jawaban)
                      toast.success('Jawaban disalin')
                    } catch {
                      toast.error('Gagal menyalin. Blok teksnya lalu salin manual.')
                    }
                  }}
                  className="h-9 px-4 rounded-lg bg-blue-900 hover:bg-blue-800 text-white text-sm font-medium transition-colors"
                >
                  Salin Jawaban
                </button>
                {result.fileBlob && (
                  <button
                    type="button"
                    onClick={() => {
                      const url = window.URL.createObjectURL(result.fileBlob!)
                      const a = document.createElement('a')
                      a.href = url
                      a.download = result.filename
                      document.body.appendChild(a)
                      a.click()
                      window.URL.revokeObjectURL(url)
                      document.body.removeChild(a)
                    }}
                    className="h-9 px-4 rounded-lg border border-slate-300 hover:bg-slate-50 text-slate-700 text-sm font-medium transition-colors"
                  >
                    Unduh File ({result.format.toUpperCase()})
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => downloadTextFile(result.filename.replace(/\.[^.]+$/, '.txt'), result.jawaban)}
                  className="h-9 px-4 rounded-lg border border-slate-300 hover:bg-slate-50 text-slate-700 text-sm font-medium transition-colors"
                >
                  Unduh TXT
                </button>
              </div>
              <p className="text-xs text-slate-400 mt-3">Hasil ini juga tersimpan di halaman Riwayat.</p>
            </div>
          </div>
        )}

      {showPaywall && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4" onClick={() => setShowPaywall(false)}>
          <div className="bg-white rounded-2xl max-w-sm w-full p-5 text-center max-h-[92vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
            <h2 className="text-lg font-bold text-slate-900">Kuota Gratis Habis</h2>
            <p className="text-sm text-slate-600 mt-1">
              Kamu sudah generate {FREE_LIMIT}x. Aktifkan <b>Lifetime {LIFETIME_PRICE}</b> sekali bayar,
              generate tanpa batas selamanya.
            </p>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <p className="text-sm font-bold text-slate-900 mt-3">KIMIKRUNCG - SOFTWARE</p>
            <img src="/qris-kimikruncg.jpg" alt="QRIS KimiKruncg Software" className="w-full rounded-xl border border-slate-200 mt-2" />
            <p className="text-xs text-slate-500 mt-3 text-left">
              1. Scan QRIS di atas, bayar tepat <b>{LIFETIME_PRICE}</b>.<br />
              2. Kirim bukti bayar + email akunmu ke admin lewat tombol di bawah.<br />
              3. Lifetime diaktifkan manual setelah pembayaran terverifikasi, maksimal 1x24 jam.
            </p>
            <a
              href="mailto:salmanandreas8@gmail.com?subject=Aktivasi%20Lifetime%20Mesin%20Tugas%20UT&body=Halo%20admin%2C%20saya%20sudah%20bayar%20Lifetime%20Rp25.000.%20Email%20akun%20saya%3A%20"
              className="block mt-4 w-full py-2.5 rounded-lg bg-blue-600 text-white text-sm font-semibold"
            >
              Kirim Bukti Bayar ke Admin
            </a>
            <button type="button" onClick={() => setShowPaywall(false)} className="mt-2 w-full py-2 text-sm text-slate-500">
              Nanti saja
            </button>
          </div>
        </div>
      )}
      </form>
    </div>
  )
}
