-- شغّله مرة واحدة في Supabase: SQL Editor
create table if not exists kv       (id text primary key, data jsonb not null, updated_at timestamptz default now());
create table if not exists sessions (id text primary key, data jsonb not null, updated_at timestamptz default now());
create table if not exists cache    (id text primary key, data jsonb not null, updated_at timestamptz default now());
create table if not exists usage (
  id bigserial primary key, agent text, provider text, key_alias text,
  ts timestamptz default now(), tokens int default 0, ok boolean default true, code int default 200
);
create index if not exists usage_ts_idx on usage(ts);
-- الجداول تُستخدم من الخادم فقط عبر service_role؛ فعّل RLS لمنع الوصول العام:
alter table kv enable row level security;
alter table sessions enable row level security;
alter table cache enable row level security;
alter table usage enable row level security;
