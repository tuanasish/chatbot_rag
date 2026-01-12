-- RAG Chatbot Database Migration
-- Enable pgvector extension for vector similarity search

-- Enable the pgvector extension
create extension if not exists vector with schema extensions;

-- Documents table: stores metadata about files from Google Drive
create table if not exists documents (
  id bigint primary key generated always as identity,
  name text not null,
  source_type text not null check (source_type in ('pdf', 'docx', 'xlsx')),
  drive_file_id text unique not null,
  file_size bigint,
  created_at timestamp with time zone default now(),
  updated_at timestamp with time zone default now()
);

-- Document chunks table: stores text chunks with embeddings
create table if not exists document_chunks (
  id bigint primary key generated always as identity,
  document_id bigint not null references documents(id) on delete cascade,
  content text not null,
  embedding vector(768), -- Gemini embedding-001 produces 768-dimensional vectors
  chunk_index int not null,
  metadata jsonb default '{}',
  created_at timestamp with time zone default now()
);

-- Create index for faster similarity search using IVFFlat algorithm
create index if not exists document_chunks_embedding_idx 
on document_chunks 
using ivfflat (embedding vector_cosine_ops)
with (lists = 100);

-- Create index on document_id for faster joins
create index if not exists document_chunks_document_id_idx 
on document_chunks(document_id);

-- Function to search for similar document chunks
create or replace function match_documents(
  query_embedding vector(768),
  match_count int default 5,
  similarity_threshold float default 0.5
)
returns table (
  id bigint,
  document_id bigint,
  content text,
  metadata jsonb,
  similarity float
)
language plpgsql
as $$
begin
  return query
  select
    dc.id,
    dc.document_id,
    dc.content,
    dc.metadata,
    1 - (dc.embedding <=> query_embedding) as similarity
  from document_chunks dc
  where 1 - (dc.embedding <=> query_embedding) > similarity_threshold
  order by dc.embedding <=> query_embedding
  limit match_count;
end;
$$;

-- Function to update the updated_at timestamp
create or replace function update_updated_at_column()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

-- Trigger to automatically update updated_at
create trigger update_documents_updated_at
before update on documents
for each row
execute function update_updated_at_column();

-- Comments for documentation
comment on table documents is 'Stores metadata about documents from Google Drive';
comment on table document_chunks is 'Stores text chunks with embeddings for RAG';
comment on function match_documents is 'Performs similarity search on document chunks';
