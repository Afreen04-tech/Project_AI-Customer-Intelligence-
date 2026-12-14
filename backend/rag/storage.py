
from backend.rag.database import get_connection
from backend.rag.embeddings import generate_embeddings


def store_chunks(records):
    if not records:
        return 0

    texts = [record["content"] for record in records]
    embeddings = generate_embeddings(texts)

    with get_connection() as connection:
        for record, embedding in zip(records, embeddings):
            connection.execute(
                """
                INSERT INTO rag_documents (
                    document_id,
                    source_file,
                    page_number,
                    section,
                    document_date,
                    chunk_index,
                    content,
                    embedding
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (document_id, page_number, chunk_index)
                DO UPDATE SET
                    source_file = EXCLUDED.source_file,
                    section = EXCLUDED.section,
                    document_date = EXCLUDED.document_date,
                    content = EXCLUDED.content,
                    embedding = EXCLUDED.embedding
                """,
                (
                    record["document_id"],
                    record["source_file"],
                    record["page_number"],
                    record["section"],
                    record["document_date"],
                    record["chunk_index"],
                    record["content"],
                    embedding
                )
            )

        connection.commit()

    return len(records)


def get_document_count():
    with get_connection() as connection:
        result = connection.execute(
            "SELECT COUNT(*) FROM rag_documents"
        ).fetchone()

    return result[0]
