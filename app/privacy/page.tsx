import type { Metadata } from 'next'
import Link from 'next/link'

export const metadata: Metadata = {
  title: 'Kebijakan Privasi — Mesin Tugas UT',
  description: 'Kebijakan privasi Mesin Tugas UT, alat bantu belajar mandiri.',
}

export default function PrivacyPage() {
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
            <Link href="/terms" className="text-slate-600 hover:text-slate-900 text-xs px-3 py-1.5 rounded-lg hover:bg-slate-100 transition-colors">
              Ketentuan Layanan
            </Link>
            <Link href="/login" className="bg-blue-900 hover:bg-blue-800 text-white text-xs px-3 py-1.5 rounded-lg transition-colors">
              Masuk
            </Link>
          </nav>
        </div>
      </header>

      <main className="flex-1 w-full max-w-3xl mx-auto px-4 py-10">
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 leading-tight">
          Kebijakan Privasi — Mesin Tugas UT
        </h1>
        <p className="text-xs text-slate-400 mt-2">Terakhir diperbarui: 17 Desember 2026</p>
        <p className="text-sm text-slate-600 leading-relaxed mt-4">
          Mesin Tugas UT adalah alat bantu belajar mandiri dan bukan layanan resmi Universitas Terbuka.
        </p>

        <h2 className="text-base font-semibold text-slate-900 mt-8">Data yang kami terima</h2>
        <ul className="list-disc pl-5 text-sm text-slate-600 leading-relaxed mt-2 space-y-2">
          <li>
            Jika kamu masuk dengan Google, kami menerima nama, alamat email, dan foto profil dari akun
            Google kamu melalui Supabase Auth. Data ini hanya dipakai untuk membuat dan mengenali
            akunmu di Mesin Tugas UT.
          </li>
          <li>
            Data yang kamu isi sendiri di aplikasi, misalnya nama, NIM, program studi, dan fakultas
            pada formulir identitas.
          </li>
          <li>
            Soal yang kamu ketik atau file yang kamu unggah untuk diproses, serta hasil generate yang
            tersimpan di Riwayat akunmu.
          </li>
        </ul>

        <h2 className="text-base font-semibold text-slate-900 mt-8">Cara data dipakai</h2>
        <p className="text-sm text-slate-600 leading-relaxed mt-2">
          Data di atas dipakai hanya untuk menjalankan layanan: login, mengisi identitas secara
          otomatis, memproses soal menjadi jawaban, dan menyimpan riwayat hasil generate agar bisa
          kamu buka lagi. Kami tidak menjual data pribadi kamu dan tidak memakainya untuk iklan.
        </p>

        <h2 className="text-base font-semibold text-slate-900 mt-8">Layanan pihak ketiga</h2>
        <p className="text-sm text-slate-600 leading-relaxed mt-2">
          Mesin Tugas UT berjalan di atas layanan berikut, yang memproses data sebatas kebutuhan
          teknis layanan ini:
        </p>
        <ul className="list-disc pl-5 text-sm text-slate-600 leading-relaxed mt-2 space-y-2">
          <li>Supabase — autentikasi (termasuk login Google) dan penyimpanan data akun serta riwayat.</li>
          <li>Vercel — hosting situs.</li>
          <li>Hugging Face Spaces — backend pemrosesan generate jawaban.</li>
        </ul>

        <h2 className="text-base font-semibold text-slate-900 mt-8">Pilihan dan penghapusan data</h2>
        <p className="text-sm text-slate-600 leading-relaxed mt-2">
          Kamu bisa berhenti memakai layanan ini kapan pun. Untuk meminta penghapusan akun dan data
          terkait, hubungi kami di{' '}
          <a href="mailto:riyawanff09@gmail.com" className="text-blue-700 underline">
            riyawanff09@gmail.com
          </a>{' '}
          dari alamat email akunmu.
        </p>

        <h2 className="text-base font-semibold text-slate-900 mt-8">Kontak</h2>
        <p className="text-sm text-slate-600 leading-relaxed mt-2">
          Pertanyaan soal kebijakan ini:{' '}
          <a href="mailto:riyawanff09@gmail.com" className="text-blue-700 underline">
            riyawanff09@gmail.com
          </a>
        </p>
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
