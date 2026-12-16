import type { Metadata } from 'next'
import Link from 'next/link'

export const metadata: Metadata = {
  title: 'Kebijakan Privasi — Mesin Tugas UT',
  description: 'Kebijakan privasi Mesin Tugas UT, alat bantu belajar mandiri.',
}

const h2 = 'text-lg font-semibold text-slate-900 tracking-tight'
const p = 'text-[15px] text-slate-600 leading-7'
const ul = 'list-disc pl-5 text-[15px] text-slate-600 leading-7 space-y-2.5 marker:text-blue-900'

export default function PrivacyPage() {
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
            <Link href="/terms" className="text-slate-600 hover:text-slate-900 text-xs sm:text-sm px-3 py-1.5 rounded-lg hover:bg-slate-100 transition-colors">
              Ketentuan Layanan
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
            Kebijakan Privasi
          </h1>
          <p className="text-sm text-slate-400 mt-2">Terakhir diperbarui: 17 Desember 2026</p>

          <div className="bg-blue-50 border border-blue-100 rounded-xl px-4 py-3 mt-6">
            <p className="text-sm text-blue-900 leading-6">
              Mesin Tugas UT adalah alat bantu belajar mandiri dan bukan layanan resmi Universitas Terbuka.
            </p>
          </div>

          <section className="mt-10">
            <h2 className={h2}>1. Data yang kami terima</h2>
            <ul className={`${ul} mt-3`}>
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
          </section>

          <section className="mt-10">
            <h2 className={h2}>2. Cara data dipakai</h2>
            <p className={`${p} mt-3`}>
              Data di atas dipakai hanya untuk menjalankan layanan: login, mengisi identitas secara
              otomatis, memproses soal menjadi jawaban, dan menyimpan riwayat hasil generate agar bisa
              kamu buka lagi. Kami tidak menjual data pribadi kamu dan tidak memakainya untuk iklan.
            </p>
          </section>

          <section className="mt-10">
            <h2 className={h2}>3. Layanan pihak ketiga</h2>
            <p className={`${p} mt-3`}>
              Mesin Tugas UT berjalan di atas layanan berikut, yang memproses data sebatas kebutuhan
              teknis layanan ini:
            </p>
            <ul className={`${ul} mt-3`}>
              <li><strong className="font-semibold text-slate-800">Supabase</strong> — autentikasi (termasuk login Google) dan penyimpanan data akun serta riwayat.</li>
              <li><strong className="font-semibold text-slate-800">Vercel</strong> — hosting situs.</li>
              <li><strong className="font-semibold text-slate-800">Hugging Face Spaces</strong> — backend pemrosesan generate jawaban.</li>
            </ul>
          </section>

          <section className="mt-10">
            <h2 className={h2}>4. Pilihan dan penghapusan data</h2>
            <p className={`${p} mt-3`}>
              Kamu bisa berhenti memakai layanan ini kapan pun. Untuk meminta penghapusan akun dan data
              terkait, hubungi kami di{' '}
              <a href="mailto:riyawanff09@gmail.com" className="text-blue-700 underline underline-offset-2 hover:text-blue-900">
                riyawanff09@gmail.com
              </a>{' '}
              dari alamat email akunmu.
            </p>
          </section>

          <section className="mt-10">
            <h2 className={h2}>5. Kontak</h2>
            <p className={`${p} mt-3`}>
              Pertanyaan soal kebijakan ini:{' '}
              <a href="mailto:riyawanff09@gmail.com" className="text-blue-700 underline underline-offset-2 hover:text-blue-900">
                riyawanff09@gmail.com
              </a>
            </p>
          </section>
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
