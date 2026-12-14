from backend.rag.database import get_connection


def initialize_agent_database():
    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_conversations (
                id UUID PRIMARY KEY,
                title TEXT DEFAULT 'New Agent Conversation',
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_messages (
                id BIGSERIAL PRIMARY KEY,
                conversation_id UUID REFERENCES agent_conversations(id) ON DELETE CASCADE,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                token_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_memory (
                id BIGSERIAL PRIMARY KEY,
                conversation_id UUID REFERENCES agent_conversations(id) ON DELETE CASCADE,
                memory_text TEXT NOT NULL,
                embedding VECTOR(384) NOT NULL,
                metadata JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS pending_action (
                id UUID PRIMARY KEY,
                conversation_id UUID REFERENCES agent_conversations(id) ON DELETE SET NULL,
                action_type TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                payload JSONB NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                requested_by TEXT DEFAULT 'user',
                reviewed_by TEXT,
                review_note TEXT,
                execution_result JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TIMESTAMP,
                executed_at TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_audit_logs (
                id BIGSERIAL PRIMARY KEY,
                conversation_id UUID REFERENCES agent_conversations(id) ON DELETE SET NULL,
                action_id UUID REFERENCES pending_action(id) ON DELETE SET NULL,
                event_type TEXT NOT NULL,
                tool_name TEXT,
                status TEXT NOT NULL,
                input_summary TEXT,
                output_summary TEXT,
                metadata JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_runs (
                id UUID PRIMARY KEY,
                conversation_id UUID REFERENCES agent_conversations(id) ON DELETE SET NULL,
                status TEXT NOT NULL DEFAULT 'running',
                iteration_count INTEGER DEFAULT 0,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                estimated_cost NUMERIC(12, 8) DEFAULT 0,
                error_message TEXT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS agent_messages_conversation_idx
            ON agent_messages (conversation_id, created_at)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS pending_action_status_idx
            ON pending_action (status, created_at)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS agent_audit_created_idx
            ON agent_audit_logs (created_at DESC)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS agent_runs_conversation_idx
            ON agent_runs (conversation_id, started_at DESC)
        """)

        connection.commit()
