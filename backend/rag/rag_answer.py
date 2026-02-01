import os
import numpy as np
import faiss
from openai import OpenAI


CHAT_MODEL = "llama-3.3-70b-versatile"  
CHAT_MODEL = "llama-3.1-8b-instant"
EMBED_MODEL = "text-embedding-3-small"

def embed_query(query: str):
    client = OpenAI(base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY"))
    resp = client.embeddings.create(
        model=EMBED_MODEL,
        input=[query]
    )

    vec = np.array([resp.data[0].embedding], dtype="float32")
    faiss.normalize_L2(vec)

    return vec

def retrieve(query, index, chunks, k=4):
    qvec = embed_query(query)

    _, ids = index.search(qvec, k)

    results = []
    for i in ids[0]:
        if i != -1:
            results.append(chunks[i])

    return results

def generate_answer(user_question, retrieved_chunks):
    client = OpenAI(base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY"))
    
    # If no chunks, act as general assistant
    if not retrieved_chunks:
        response = client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful AI assistant. Answer questions conversationally and helpfully."
                },
                {
                    "role": "user",
                    "content": user_question
                }
            ]
        )
        return response.choices[0].message.content
    
    # RAG mode with context
    context = "\n\n".join(retrieved_chunks)

    response = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[
            {
                "role": "system",
                "content": "You are an Insurance Agency Customer Care assistant. Use only the provided context to answer. If the answer is not present, say you do not have it and offer human support."
            },
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {user_question}"
            }
        ]
    )

    return response.choices[0].message.content

