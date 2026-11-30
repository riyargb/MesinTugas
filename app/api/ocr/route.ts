import { NextResponse } from 'next/server'
import { createClient } from '@supabase/supabase-js'

export const runtime = 'nodejs'
export const maxDuration = 60

// Vercel Functions have a 4.5 MB request body limit on standard deployments.
// Keep the image limit below it to leave room for multipart boundaries/headers.
const MAX_REQUEST_BYTES = 4.4 * 1024 * 1024
const MAX_IMAGE_BYTES = 4 * 1024 * 1024
const ALLOWED_IMAGE_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp'])

function matchesImageSignature(bytes: Uint8Array, mime: string): boolean {
  if (mime === 'image/jpeg') {
    return bytes.length >= 3 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff
  }
  if (mime === 'image/png') {
    return bytes.length >= 8 &&
      bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47 &&
      bytes[4] === 0x0d && bytes[5] === 0x0a && bytes[6] === 0x1a && bytes[7] === 0x0a
  }
  if (mime === 'image/webp') {
    return bytes.length >= 12 &&
      bytes[0] === 0x52 && bytes[1] === 0x49 && bytes[2] === 0x46 && bytes[3] === 0x46 &&
      bytes[8] === 0x57 && bytes[9] === 0x45 && bytes[10] === 0x42 && bytes[11] === 0x50
  }
  return false
}

export async function POST(request: Request) {
  try {
    const contentLength = Number(request.headers.get('content-length') || 0)
    if (contentLength > MAX_REQUEST_BYTES) {
      return NextResponse.json({ error: 'Ukuran request terlalu besar. Maksimal gambar 4 MB.' }, { status: 413 })
    }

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
      return NextResponse.json({ error: 'Ukuran gambar maksimal 4 MB.' }, { status: 413 })
    }

    const bytes = new Uint8Array(await image.arrayBuffer())
    if (!matchesImageSignature(bytes, image.type)) {
      return NextResponse.json({ error: 'Isi file tidak sesuai dengan format gambar yang dikirim.' }, { status: 415 })
    }
    const imageDataUrl = `data:${image.type};base64,${Buffer.from(bytes).toString('base64')}`

    const groqResponse = await fetch('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${groqKey}`,
      },
      body: JSON.stringify({
        model: 'qwen/qwen3.8-27b',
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
