'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { supabase } from '@/lib/supabase'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import GoogleLoginButton from '@/components/google-login-button'
import { toast } from 'sonner'

export default function LoginPage() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [showVerificationNotice, setShowVerificationNotice] = useState(false)

  // Tampilkan instruksi verifikasi setelah pengguna selesai mendaftar.
  useEffect(() => {
    const notice = window.sessionStorage.getItem('mesintugas:email-verification-pending')
    if (notice === '1') {
      setShowVerificationNotice(true)
      window.sessionStorage.removeItem('mesintugas:email-verification-pending')
    }
  }, [])

  // Jika pengguna kembali dari tautan verifikasi email dan Supabase
  // sudah membentuk session, lanjutkan ke dashboard secara otomatis.
  useEffect(() => {
    let active = true

    const checkSession = async () => {
      try {
        const { data, error } = await supabase.auth.getSession()
        if (!active || error) return

        if (data.session) {
          router.replace('/generate')
        }
      } catch (error) {
        console.error('Gagal memeriksa session:', error)
      }
    }

    void checkSession()

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      if (active && session) {
        router.replace('/generate')
      }
    })

    return () => {
      active = false
      subscription.unsubscribe()
    }
  }, [router])

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    if (loading) return

    setLoading(true)
    try {
      const { data, error } = await supabase.auth.signInWithPassword({
        email: email.trim(),
        password,
      })

      if (error) {
        toast.error(error.message)
        return
      }

      if (!data.session) {
        toast.error('Login belum berhasil. Silakan coba lagi.')
        return
      }

      toast.success('Login berhasil')
      router.replace('/generate')
      router.refresh()
    } catch (error) {
      console.error('Login gagal:', error)
      toast.error('Terjadi gangguan saat login. Periksa koneksi lalu coba lagi.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-blue-900 mb-4">
            <span className="text-white font-bold text-xl">UT</span>
          </div>
          <h1 className="text-2xl font-bold text-slate-900">Mesin Tugas UT</h1>
          <p className="text-slate-500 text-sm mt-1">Asisten akademik Universitas Terbuka</p>
        </div>
        <Card className="border-slate-200 shadow-sm">
          <CardHeader className="pb-4">
            <CardTitle className="text-lg text-slate-900">Masuk ke akun</CardTitle>
            <CardDescription>Gunakan email dan password yang terdaftar</CardDescription>
          </CardHeader>
          {showVerificationNotice && (
            <div
              role="status"
              aria-live="polite"
              className="mx-6 mb-4 rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-950"
            >
              <p className="font-semibold">Pendaftaran berhasil! Verifikasi email terlebih dahulu.</p>
              <p className="mt-1">
                Kami telah mengirim tautan konfirmasi ke email yang kamu daftarkan. Buka email tersebut,
                lalu klik tautan konfirmasi. Setelah berhasil, kembali ke halaman ini dan masuk menggunakan
                email serta password akunmu.
              </p>
            </div>
          )}
          <form onSubmit={handleLogin}>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="email" className="text-slate-700">Email</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="nama@email.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  autoComplete="email"
                  className="border-slate-200"
                />
              </div>
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <Label htmlFor="password" className="text-slate-700">Password</Label>
                  <Link href="/forgot-password" className="text-xs text-blue-900 hover:underline">
                    Lupa password?
                  </Link>
                </div>
                <Input
                  id="password"
                  type="password"
                  placeholder="Masukkan password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  autoComplete="current-password"
                  className="border-slate-200"
                />
              </div>
            </CardContent>
            <CardFooter className="flex flex-col gap-3 pt-2">
              <Button
                type="submit"
                className="w-full bg-blue-900 hover:bg-blue-800 text-white"
                disabled={loading}
              >
                {loading ? 'Memproses...' : 'Masuk'}
              </Button>
              <GoogleLoginButton />
              <p className="text-sm text-slate-500 text-center">
                Belum punya akun?{' '}
                <Link href="/register" className="text-blue-900 hover:underline font-medium">
                  Daftar sekarang
                </Link>
              </p>
            </CardFooter>
          </form>
        </Card>
      </div>
    </div>
  )
}
