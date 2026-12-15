-- Enable required extensions
create extension if not exists vector;
create extension if not exists pg_trgm;

-- Documents
create table documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  storage_path text not null,
  file_sha256 text not null,
  page_count int,
  status text not null default 'uploaded'
    check (status in ('uploaded','queued','processing','outline_ready','ready','failed')),
  error text,
  stats jsonb default '{}'::jsonb,
  created_at timestamptz default now(),
  unique (user_id, file_sha256)
);

-- Pages (raw text per page + page map)
create table pages (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  pdf_index int not null,
  printed_label text,
  text text not null,
  text_source text not null default 'native' check (text_source in ('native','ocr')),
  ocr_failed boolean default false,
  unique (document_id, pdf_index)
);

-- Chunks for RAG
create table chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  section_id uuid,
  page_start int not null,
  page_end int not null,
  content text not null,
  embedding vector(768),
  tsv tsvector generated always as (to_tsvector('english', content)) stored
);
create index chunks_tsv_idx on chunks using gin (tsv);
create index chunks_vec_idx on chunks using hnsw (embedding vector_cosine_ops);

-- Sections (outline)
create table sections (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  ordinal int not null,
  title text not null,
  page_start int not null,
  page_end int not null,
  status text not null default 'pending'
    check (status in ('pending','processing','done','failed')),
  unique (document_id, ordinal)
);

-- Dashboard items
create table items (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  section_id uuid not null references sections(id) on delete cascade,
  kind text not null check (kind in
    ('key_point','table','dosage','lab_value','red_flag','mnemonic','intuition','suggested_question')),
  tier text not null check (tier in ('source','derived','intuition')),
  high_yield boolean default false,
  payload jsonb not null,
  citations jsonb not null default '[]',
  verification_status text not null default 'pending'
    check (verification_status in ('pending','verified','partial','failed','not_applicable')),
  verification_detail jsonb default '{}'::jsonb,
  ordinal int default 0
);
create index items_doc_idx on items(document_id, section_id, kind);

-- Flashcards
create table flashcards (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  item_id uuid references items(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  front text not null,
  back text not null,
  page_pdf int,
  due_at timestamptz default now(),
  interval_days int default 0
);

-- Q&A history
create table conversations (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz default now()
);
create table messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references conversations(id) on delete cascade,
  role text not null check (role in ('user','assistant')),
  content jsonb not null,
  created_at timestamptz default now()
);

-- Job queue
create table jobs (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  type text not null check (type in ('ingest','synthesize_section','flashcards')),
  status text not null default 'queued'
    check (status in ('queued','running','done','failed')),
  attempts int default 0,
  progress jsonb default '{}'::jsonb,
  locked_at timestamptz,
  created_at timestamptz default now()
);

-- Usage / quota tracking
create table usage_log (
  id bigserial primary key,
  user_id uuid not null,
  document_id uuid,
  model text,
  input_tokens int,
  output_tokens int,
  created_at timestamptz default now()
);

-- Feedback table
create table feedback (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  document_id uuid not null references documents(id) on delete cascade,
  item_id uuid references items(id) on delete cascade,
  type text not null check (type in ('wrong','unclear','missing','other')),
  description text,
  created_at timestamptz default now()
);