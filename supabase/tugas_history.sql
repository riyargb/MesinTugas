-- Riwayat generate Mesin Tugas UT.
-- Jalankan sekali di Supabase Dashboard -> SQL Editor -> New query -> Run.
-- Tanpa tabel ini aplikasi tetap jalan: riwayat tersimpan lokal di browser.
-- Dengan tabel ini riwayat ikut akun dan bisa dibuka dari perangkat lain.

create table if not exists public.tugas_history (
  id uuid primary key,
  user_id uuid not null references auth.users (id) on delete cascade,
  kode_matkul text not null default '',
  nama_matkul text not null default '',
  nomor_tugas int not null default 1,
  format text not null default 'pdf',
  jawaban text not null,
  created_at timestamptz not null default now()
);

create index if not exists tugas_history_user_created_idx
  on public.tugas_history (user_id, created_at desc);

alter table public.tugas_history enable row level security;

drop policy if exists "tugas_history_select_own" on public.tugas_history;
create policy "tugas_history_select_own"
  on public.tugas_history for select
  using (auth.uid() = user_id);

drop policy if exists "tugas_history_insert_own" on public.tugas_history;
create policy "tugas_history_insert_own"
  on public.tugas_history for insert
  with check (auth.uid() = user_id);

drop policy if exists "tugas_history_delete_own" on public.tugas_history;
create policy "tugas_history_delete_own"
  on public.tugas_history for delete
  using (auth.uid() = user_id);
