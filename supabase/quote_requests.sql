-- Run once in Supabase: SQL Editor > New query > paste > Run.
-- Creates the table the website's quote form writes to. Visitors can add a request
-- but can never read, change or delete any; you see them in Table Editor > quote_requests.
create table if not exists public.quote_requests (
  id          bigint generated always as identity primary key,
  created_at  timestamptz not null default now(),
  name        text,
  email       text not null,
  brand       text,
  parts       text not null,
  ship        text
);
alter table public.quote_requests enable row level security;
drop policy if exists "website can add quote requests" on public.quote_requests;
create policy "website can add quote requests" on public.quote_requests
  for insert to anon with check (true);
