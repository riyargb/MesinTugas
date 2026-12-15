const SITES = [
  {
    name: 'UASKU / MyUAS',
    description: 'Platform latihan soal UAS mandiri — bukan soal UAS resmi dan tidak berafiliasi dengan Universitas Terbuka',
    url: 'https://myuas.vercel.app',
  },
  {
    name: 'Mesin Jurnal',
    description: 'Pencarian & manajemen referensi jurnal ilmiah',
    url: 'https://mesin-jurnal.vercel.app/',
  },
  {
    name: 'KanjiMe',
    description: 'JLPT learning PWA dengan AI + sertifikat',
    url: 'https://kanjime.vercel.app/',
  },
  {
    name: 'Michishirube',
    description: 'Japanese Learning Journey, kuis Kana/Kanji/kosakata + roadmap English & Python',
    url: 'https://michisirube.vercel.app/index.html',
  },
  {
    name: 'Chiese',
    description: 'Game boosting marketplace',
    url: 'https://chiese.vercel.app',
  },
  {
    name: 'Chuang Ku',
    description: 'Digital marketplace + Telegram bot',
    url: 'https://chuangku.vercel.app/',
  },
  {
    name: 'Business Analytic AI',
    description: 'Dashboard analitik berbasis AI',
    url: 'https://businessanalytic.vercel.app/',
  },
  {
    name: 'ClinIQ',
    description: 'Medical analytics app',
    url: 'https://cliniqu.vercel.app/',
  },
]

export default function PortalPage() {
  return (
    <div className="w-full bg-slate-50 min-h-screen">
      <div className="px-4 pt-4 pb-2">
        <h1 className="text-base font-semibold text-slate-900">Portal Website</h1>
        <p className="text-xs text-slate-500">Website lain buatan Salman, klik untuk berkunjung</p>
      </div>

      <div className="px-4 pb-8 mt-2 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {SITES.map(site => (
          <a
            key={site.url}
            href={site.url}
            target="_blank"
            rel="noopener noreferrer"
            className="block bg-white border border-slate-200 rounded-xl p-4 hover:border-blue-300 hover:shadow-sm transition-all"
          >
            <div className="flex items-start justify-between gap-2">
              <p className="text-sm font-semibold text-slate-900">{site.name}</p>
              <span className="text-xs text-blue-700 whitespace-nowrap">Kunjungi &#8599;</span>
            </div>
            <p className="text-xs text-slate-500 leading-relaxed mt-1">{site.description}</p>
            <p className="text-xs text-slate-400 mt-2 truncate">{site.url.replace('https://', '')}</p>
          </a>
        ))}
      </div>
    </div>
  )
}
