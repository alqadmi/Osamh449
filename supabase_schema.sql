-- run in Supabase SQL editor
create table if not exists kv (key text primary key, value jsonb not null);
-- Storage: create a PUBLIC bucket named "media" (Storage > New bucket > Public)
