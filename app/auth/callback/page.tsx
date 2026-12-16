'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { supabase } from '@/lib/supabase'
import { toast } from 'sonner'

// Tujuan redirect setelah login OAuth (Google). Supabase-js di browser
// menukar kode/hash di URL menjadi session secara otomatis
// (detectSessionInUrl), halaman ini menunggu session terbentuk
// lalu meneruskan ke dashboard.
export default function AuthCallbackPage() {
  const router = useRouter()

  useEffect(() => {
    let active = true

    const params = new URLSearchParams(window.location.search)
    const errorDescription =
      params.get('error_description') || params.get('error')

    if (errorDescription) {
      toast.error(`Login gagal: ${errorDescription}`)
      router.replace('/login')
      return
    }

    const checkSession = async () => {
      const { data } = await supabase.auth.getSession()
      if (active && data.session) {
        toast.success('Login berhasil')
        router.replace('/generate')
        router.refresh()
      }
    }

    void checkSession()

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      if (active && session) {
        toast.success('Login berhasil')
        router.replace('/generate')
        router.refresh()
      }
    })

    // Kalau session tidak terbentuk dalam 10 detik, kembalikan ke login.
    const timeout = window.setTimeout(() => {
      if (!active) return
      toast.error('Login belum berhasil. Silakan coba lagi.')
      router.replace('/login')
    }, 10000)

    return () => {
      active = false
      subscription.unsubscribe()
      window.clearTimeout(timeout)
    }
  }, [router])

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 px-4">
      <p className="text-slate-500 text-sm">Menyelesaikan login...</p>
    </div>
  )
}
