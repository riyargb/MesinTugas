import { NextResponse } from 'next/server'
import { createClient } from '@supabase/supabase-js'

export const runtime = 'nodejs'
export const maxDuration = 60

const MAX_IMAGE_BYTES = 10 * 1024 * 1024
const ALLOWED_IMAGE_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp'])

export async function POST(request: Request) {
  try {
    const authorization = request.headers.get('authorization') || ''
    const accessToken = authorization.startsWith('Bearer ')
      ? authorization.slice('Bearer '.length).trim()
      : ''

    if (!accessToken) {
      return NextResponse.json({ error: 'Sesi login diperlukan untuk OCR.' }, { status: 401 })
    }

    const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL
    const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
    if (!supabaseUrl || !supabaseAnonKey) {
      return NextResponse.json({ error: 'Konfigurasi autentikasi server belum lengkap.' }, { status: 500 })
    }

    const supabase = createClient(supabaseUrl, supabaseAnonKey, {
      auth: { persistSession: false, autoRefreshToken: false },
    })
    const { data: userData, error: authError } = await supabase.auth.getUser(accessToken)
    if (authError || !userData.user) {
      return NextResponse.json({ error: 'Sesi login tidak valid atau sudah kedaluwarsa.' }, { status: 401 })
    }

    const groqKey = process.env.GROQ_OCR_API_KEY
    if (!groqKey) {
      return NextResponse.json({ error: 'Secret GROQ_OCR_API_KEY belum dikonfigurasi di Vercel.' }, { status: 500 })
    }

    const formData = await request.formData()
    const image = formData.get('image')
    if (!(image instanceof File)) {
      return NextResponse.json({ error: 'File gambar tidak ditemukan.' }, { status: 400 })
    }
    if (!ALLOWED_IMAGE_TYPES.has(image.type)) {
      return NextResponse.json({ error: 'Format gambar harus JPG, PNG, atau WEBP.' }, { status: 415 })
    }
    if (image.size <= 0 || image.size > MAX_IMAGE_BYTES) {
      return NextResponse.json({ error: 'Ukuran gambar maksimal 10 MB.' }, { status: 413 })
    }

    const bytes = Buffer.from(await image.arrayBuffer())
    const imageDataUrl = `data:${image.type};base64,${bytes.toString('base64')}`

    const groqResponse = await fetch('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${groqKey}`,
      },
      body: JSON.stringify({
        model: 'meta-llama/llama-4-scout-17b-16e-instruct',
        max_tokens: 4096,
        temperature: 0,
        messages: [{
          role: 'user',
          content: [
            { type: 'image_url', image_url: { url: imageDataUrl } },
            {
              type: 'text',
              text: 'Baca semua teks dan soal pada gambar secara lengkap dan akurat. Pertahankan nomor soal, pilihan jawaban, rumus, tabel, dan urutan asli. Jangan menjawab soal; hanya transkripsikan isi gambar.',
            },
          ],
        }],
      }),
      signal: AbortSignal.timeout(55_000),
    })

    const result = await groqResponse.json().catch(() => ({}))
    if (!groqResponse.ok) {
      const message = result?.error?.message
      return NextResponse.json(
        { error: typeof message === 'string' ? message : `Provider OCR gagal (HTTP ${groqResponse.status}).` },
        { status: groqResponse.status === 429 ? 429 : 502 },
      )
    }

    const text = result?.choices?.[0]?.message?.content
    if (typeof text !== 'string' || !text.trim()) {
      return NextResponse.json({ error: 'OCR tidak menghasilkan teks yang dapat dibaca.' }, { status: 502 })
    }

    return NextResponse.json({ text: text.trim() })
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Kesalahan server saat OCR.'
    if (message.includes('TimeoutError') || message.includes('aborted')) {
      return NextResponse.json({ error: 'OCR melewati batas waktu. Coba gambar yang lebih kecil.' }, { status: 504 })
    }
    return NextResponse.json({ error: 'Terjadi kesalahan saat membaca gambar.' }, { status: 500 })
  }
}
