import os
import psycopg
from pgvector.psycopg import register_vector

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://nexaops:nexaops123@localhost:5432/nexaops"
)

def get_connection():
    connection = psycopg.connect(DATABASE_URL)
    register_vector(connection)
    return connection

def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS rag_documents (
                id BIGSERIAL PRIMARY KEY,
                document_id UUID,
                source_file TEXT NOT NULL,
                page_number INTEGER,
                section TEXT,
                document_date DATE,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                embedding VECTOR(384) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (source_file, page_number, chunk_index)
            )
        """)

        connection.execute("""
            ALTER TABLE rag_documents
            ADD COLUMN IF NOT EXISTS document_id UUID
        """)

        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS rag_documents_document_chunk_uidx
            ON rag_documents (document_id, page_number, chunk_index)
        """)

        connection.execute("""
            ALTER TABLE rag_documents
            DROP CONSTRAINT IF EXISTS rag_documents_source_file_page_number_chunk_index_key
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS rag_conversations (
                id UUID PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                summary TEXT DEFAULT ''
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS rag_messages (
                id BIGSERIAL PRIMARY KEY,
                conversation_id UUID REFERENCES rag_conversations(id) ON DELETE CASCADE,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                token_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS rag_usage_costs (
                id BIGSERIAL PRIMARY KEY,
                conversation_id UUID REFERENCES rag_conversations(id) ON DELETE SET NULL,
                model_name TEXT,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                estimated_cost NUMERIC(12, 8) DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS rag_documents_source_idx
            ON rag_documents (source_file)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS rag_messages_conversation_idx
            ON rag_messages (conversation_id, created_at)
        """)

        connection.commit()
