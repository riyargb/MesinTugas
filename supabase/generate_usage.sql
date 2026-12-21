-- Kuota generate Mesin Tugas UT: 3x gratis, lalu Lifetime Rp25.000.
-- Jalankan sekali di Supabase Dashboard -> SQL Editor -> New query -> Run.
-- Aktivasi lifetime manual setelah pembayaran QRIS terverifikasi:
--   update public.generate_usage set is_lifetime = true where user_id = '<uuid user>';
-- UUID user lihat di Authentication -> Users.

create table if not exists public.generate_usage (
  user_id uuid primary key references auth.users (id) on delete cascade,
  usage_count int not null default 0,
  is_lifetime boolean not null default false,
  updated_at timestamptz not null default now()
);

alter table public.generate_usage enable row level security;

drop policy if exists "generate_usage_select_own" on public.generate_usage;
create policy "generate_usage_select_own"
  on public.generate_usage for select
  using (auth.uid() = user_id);

drop policy if exists "generate_usage_insert_own" on public.generate_usage;
create policy "generate_usage_insert_own"
  on public.generate_usage for insert
  with check (auth.uid() = user_id and is_lifetime = false);

drop policy if exists "generate_usage_update_own" on public.generate_usage;
create policy "generate_usage_update_own"
  on public.generate_usage for update
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- User tidak bisa mengaktifkan lifetime sendiri dari client.
create or replace function public.protect_lifetime_flag()
returns trigger language plpgsql security definer as $$
begin
  if auth.role() <> 'service_role' and new.is_lifetime is distinct from old.is_lifetime then
    new.is_lifetime := old.is_lifetime;
  end if;
  if auth.role() <> 'service_role' then
    if new.usage_count < old.usage_count then
      new.usage_count := old.usage_count;
    elsif new.usage_count > old.usage_count + 1 then
      new.usage_count := old.usage_count + 1;
    end if;
  end if;
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists protect_lifetime_flag on public.generate_usage;
create trigger protect_lifetime_flag
  before update on public.generate_usage
  for each row execute function public.protect_lifetime_flag();
