import type { Metadata } from 'next'
import Link from 'next/link'

export const metadata: Metadata = {
  title: 'Ketentuan Layanan — Mesin Tugas UT',
  description: 'Ketentuan layanan Mesin Tugas UT, alat bantu belajar mandiri.',
}

const items = [
  <>
    Layanan ini membantu menyusun jawaban dan penjelasan dari soal yang kamu masukkan. Hasil
    generate dibuat oleh AI dan bisa mengandung kesalahan; periksa kembali sebelum kamu pakai
    atau kumpulkan.
  </>,
  <>
    Kamu bertanggung jawab atas soal dan file yang kamu unggah, serta atas penggunaan hasil
    generate sesuai aturan akademik yang berlaku untukmu.
  </>,
  <>Jangan unggah data pribadi orang lain atau materi yang tidak kamu miliki haknya.</>,
  <>Layanan disediakan apa adanya dan dapat berubah, terganggu, atau dihentikan sewaktu-waktu.</>,
  <>
    Pertanyaan soal ketentuan ini:{' '}
    <a href="mailto:riyawanff09@gmail.com" className="text-blue-700 underline underline-offset-2 hover:text-blue-900">
      riyawanff09@gmail.com
    </a>
  </>,
]

export default function TermsPage() {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <header className="bg-white border-b border-slate-200">
        <div className="w-full max-w-3xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-full bg-blue-900 flex items-center justify-center shrink-0">
              <span className="text-white font-bold text-xs">UT</span>
            </div>
            <span className="font-semibold text-slate-900 text-sm">Mesin Tugas UT</span>
          </Link>
          <nav className="flex items-center gap-1">
            <Link href="/privacy" className="text-slate-600 hover:text-slate-900 text-xs sm:text-sm px-3 py-1.5 rounded-lg hover:bg-slate-100 transition-colors">
              Kebijakan Privasi
            </Link>
            <Link href="/login" className="bg-blue-900 hover:bg-blue-800 text-white text-xs sm:text-sm px-3.5 py-1.5 rounded-lg transition-colors">
              Masuk
            </Link>
          </nav>
        </div>
      </header>

      <main className="flex-1 w-full max-w-3xl mx-auto px-4 sm:px-6 py-8 sm:py-12">
        <Link href="/" className="text-sm text-blue-700 hover:text-blue-900">
          &larr; Kembali ke beranda
        </Link>

        <article className="bg-white border border-slate-200 rounded-2xl shadow-sm px-5 py-8 sm:px-10 sm:py-10 mt-4">
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 leading-tight tracking-tight">
            Ketentuan Layanan
          </h1>
          <p className="text-sm text-slate-400 mt-2">Terakhir diperbarui: 17 Desember 2026</p>

          <div className="bg-blue-50 border border-blue-100 rounded-xl px-4 py-3 mt-6">
            <p className="text-sm text-blue-900 leading-6">
              Mesin Tugas UT adalah alat bantu belajar mandiri dan bukan layanan resmi Universitas Terbuka.
            </p>
          </div>

          <ol className="mt-8 space-y-5">
            {items.map((item, i) => (
              <li key={i} className="flex gap-3.5">
                <span className="shrink-0 w-6 h-6 rounded-full bg-blue-900 text-white text-xs font-semibold flex items-center justify-center mt-0.5">
                  {i + 1}
                </span>
                <p className="text-[15px] text-slate-600 leading-7">{item}</p>
              </li>
            ))}
          </ol>
        </article>
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="w-full max-w-3xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between gap-2 flex-wrap">
          <p className="text-xs text-slate-400">
            Mesin Tugas UT — alat bantu belajar mandiri, bukan layanan resmi Universitas Terbuka.
          </p>
          <div className="flex items-center gap-4">
            <Link href="/privacy" className="text-xs font-medium text-blue-700 hover:text-blue-900">
              Kebijakan Privasi
            </Link>
            <Link href="/terms" className="text-xs font-medium text-blue-700 hover:text-blue-900">
              Ketentuan Layanan
            </Link>
          </div>
        </div>
      </footer>
    </div>
  )
}
