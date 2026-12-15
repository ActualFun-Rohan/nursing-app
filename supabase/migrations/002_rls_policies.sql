-- Row Level Security Policies
-- Run after 001_initial_schema.sql

-- Enable RLS on all tables
alter table documents enable row level security;
alter table pages enable row level security;
alter table chunks enable row level security;
alter table sections enable row level security;
alter table items enable row level security;
alter table flashcards enable row level security;
alter table conversations enable row level security;
alter table messages enable row level security;
alter table usage_log enable row level security;
alter table feedback enable row level security;

-- Documents: owner-only access
create policy "own documents" on documents
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Pages: accessible via document ownership
create policy "own pages" on pages
  for select using (
    exists (
      select 1 from documents d
      where d.id = pages.document_id and d.user_id = auth.uid()
    )
  );

-- Chunks: accessible via document ownership
create policy "own chunks" on chunks
  for select using (
    exists (
      select 1 from documents d
      where d.id = chunks.document_id and d.user_id = auth.uid()
    )
  );

-- Sections: accessible via document ownership
create policy "own sections" on sections
  for select using (
    exists (
      select 1 from documents d
      where d.id = sections.document_id and d.user_id = auth.uid()
    )
  );

-- Items: accessible via document ownership
create policy "own items" on items
  for select using (
    exists (
      select 1 from documents d
      where d.id = items.document_id and d.user_id = auth.uid()
    )
  );

-- Flashcards: user owns their flashcards
create policy "own flashcards" on flashcards
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Conversations: user owns their conversations
create policy "own conversations" on conversations
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Messages: accessible via conversation ownership
create policy "own messages" on messages
  for select using (
    exists (
      select 1 from conversations c
      where c.id = messages.conversation_id and c.user_id = auth.uid()
    )
  );
create policy "insert messages" on messages
  for insert with check (
    exists (
      select 1 from conversations c
      where c.id = messages.conversation_id and c.user_id = auth.uid()
    )
  );

-- Usage log: user can read their own usage
create policy "own usage_log" on usage_log
  for select using (auth.uid() = user_id);

-- Feedback: user can insert and read their own feedback
create policy "own feedback" on feedback
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Storage bucket policies (run in Supabase SQL editor or via dashboard)
-- Create private bucket 'pdfs' with path pattern: user_id/document_id.pdf
-- Policy: Allow owner to read/write their folder
-- INSERT: bucket_id = 'pdfs' AND (storage.foldername(name))[1] = auth.uid()::text
-- SELECT: bucket_id = 'pdfs' AND (storage.foldername(name))[1] = auth.uid()::text
-- DELETE: bucket_id = 'pdfs' AND (storage.foldername(name))[1] = auth.uid()::text