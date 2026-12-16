import type { Metadata } from 'next'
import Link from 'next/link'

export const metadata: Metadata = {
  title: 'Ketentuan Layanan — Mesin Tugas UT',
  description: 'Ketentuan layanan Mesin Tugas UT, alat bantu belajar mandiri.',
}

export default function TermsPage() {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <header className="bg-white border-b border-slate-200">
        <div className="w-full px-4 h-12 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-full bg-blue-900 flex items-center justify-center shrink-0">
              <span className="text-white font-bold text-xs">UT</span>
            </div>
            <span className="font-semibold text-slate-900 text-sm">Mesin Tugas UT</span>
          </Link>
          <nav className="flex items-center gap-1">
            <Link href="/privacy" className="text-slate-600 hover:text-slate-900 text-xs px-3 py-1.5 rounded-lg hover:bg-slate-100 transition-colors">
              Kebijakan Privasi
            </Link>
            <Link href="/login" className="bg-blue-900 hover:bg-blue-800 text-white text-xs px-3 py-1.5 rounded-lg transition-colors">
              Masuk
            </Link>
          </nav>
        </div>
      </header>

      <main className="flex-1 w-full max-w-3xl mx-auto px-4 py-10">
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 leading-tight">
          Ketentuan Layanan — Mesin Tugas UT
        </h1>
        <p className="text-xs text-slate-400 mt-2">Terakhir diperbarui: 17 Desember 2026</p>
        <p className="text-sm text-slate-600 leading-relaxed mt-4">
          Mesin Tugas UT adalah alat bantu belajar mandiri dan bukan layanan resmi Universitas Terbuka.
        </p>

        <ol className="list-decimal pl-5 text-sm text-slate-600 leading-relaxed mt-6 space-y-3">
          <li>
            Layanan ini membantu menyusun jawaban dan penjelasan dari soal yang kamu masukkan. Hasil
            generate dibuat oleh AI dan bisa mengandung kesalahan; periksa kembali sebelum kamu
            pakai atau kumpulkan.
          </li>
          <li>
            Kamu bertanggung jawab atas soal dan file yang kamu unggah, serta atas penggunaan hasil
            generate sesuai aturan akademik yang berlaku untukmu.
          </li>
          <li>Jangan unggah data pribadi orang lain atau materi yang tidak kamu miliki haknya.</li>
          <li>
            Layanan disediakan apa adanya dan dapat berubah, terganggu, atau dihentikan sewaktu-waktu.
          </li>
          <li>
            Pertanyaan soal ketentuan ini:{' '}
            <a href="mailto:riyawanff09@gmail.com" className="text-blue-700 underline">
              riyawanff09@gmail.com
            </a>
          </li>
        </ol>
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="w-full px-4 py-3 flex items-center justify-between gap-2 flex-wrap">
          <p className="text-xs text-slate-400">
            Mesin Tugas UT — alat bantu belajar mandiri, bukan layanan resmi Universitas Terbuka.
          </p>
          <div className="flex items-center gap-3">
            <Link href="/privacy" className="text-xs text-blue-700 underline">
              Kebijakan Privasi
            </Link>
            <Link href="/terms" className="text-xs text-blue-700 underline">
              Ketentuan Layanan
            </Link>
          </div>
        </div>
      </footer>
    </div>
  )
}
