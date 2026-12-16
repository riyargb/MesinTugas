import Link from 'next/link'

const FEATURES = [
  {
    title: 'Upload atau tulis soal',
    description: 'PDF, gambar, DOCX, XLSX, TXT — atau ketik soal manual. Isi file dibaca otomatis.',
  },
  {
    title: 'Pratinjau sebelum unduh',
    description: 'Jawaban tampil langsung di aplikasi, bisa disalin, baru diunduh sebagai PDF, DOCX, TXT, CSV, XLSX, atau PNG.',
  },
  {
    title: 'Riwayat tersimpan',
    description: 'Setiap hasil generate tercatat dan bisa dibuka atau diunduh lagi kapan pun.',
  },
  {
    title: 'Identitas otomatis',
    description: 'Nama, NIM, prodi, dan fakultas tersimpan — tidak perlu ketik ulang tiap generate.',
  },
]

export default function HomePage() {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <header className="bg-white border-b border-slate-200">
        <div className="w-full px-4 h-12 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-full bg-blue-900 flex items-center justify-center shrink-0">
              <span className="text-white font-bold text-xs">UT</span>
            </div>
            <span className="font-semibold text-slate-900 text-sm">Mesin Tugas UT</span>
          </div>
          <nav className="flex items-center gap-1">
            <Link href="/login" className="text-slate-600 hover:text-slate-900 text-xs px-3 py-1.5 rounded-lg hover:bg-slate-100 transition-colors">
              Masuk
            </Link>
            <Link href="/register" className="bg-blue-900 hover:bg-blue-800 text-white text-xs px-3 py-1.5 rounded-lg transition-colors">
              Daftar
            </Link>
          </nav>
        </div>
      </header>

      <main className="flex-1 w-full max-w-3xl mx-auto px-4 py-10">
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 leading-tight">
          Asisten akademik Universitas Terbuka
        </h1>
        <p className="text-sm text-slate-500 leading-relaxed mt-2">
          Upload soal tugasmu, dapatkan jawaban lengkap dengan penjelasan dan referensi,
          lalu unduh dalam format yang kamu butuhkan.
        </p>
        <div className="flex gap-2 mt-5 flex-wrap">
          <Link href="/register" className="bg-blue-900 hover:bg-blue-800 text-white text-sm font-semibold px-5 h-11 inline-flex items-center rounded-xl transition-colors">
            Mulai Generate
          </Link>
          <Link href="/login" className="border border-slate-300 hover:bg-white text-slate-700 text-sm font-medium px-5 h-11 inline-flex items-center rounded-xl transition-colors">
            Sudah punya akun
          </Link>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-10">
          {FEATURES.map(feature => (
            <div key={feature.title} className="bg-white border border-slate-200 rounded-xl p-4">
              <p className="text-sm font-semibold text-slate-900">{feature.title}</p>
              <p className="text-xs text-slate-500 leading-relaxed mt-1">{feature.description}</p>
            </div>
          ))}
        </div>
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="w-full px-4 py-3 flex items-center justify-between gap-2 flex-wrap">
          <p className="text-xs text-slate-400">Mesin Tugas UT — alat bantu belajar mandiri, bukan layanan resmi Universitas Terbuka.</p>
          <div className="flex items-center gap-3 flex-wrap">
            <Link href="/privacy" className="text-xs text-blue-700 underline">
              Kebijakan Privasi
            </Link>
            <Link href="/terms" className="text-xs text-blue-700 underline">
              Ketentuan Layanan
            </Link>
            <a href="https://myuas.vercel.app" target="_blank" rel="noopener noreferrer" className="text-xs text-blue-700 underline">
              Latihan soal UAS di UASKU &#8599;
            </a>
          </div>
        </div>
      </footer>
    </div>
  )
}
