import streamlit as st
from sentence_transformers import SentenceTransformer, util


@st.cache_resource
def load_model():
    return SentenceTransformer("all-MiniLM-L6-v2")


def search_meetings(query, meetings):
    if not query.strip() or not meetings:
        return []

    model = load_model()

    # Prepare searchable text for every saved meeting
    meeting_texts = []

    for meeting in meetings:
        meeting_id, title, meeting_date, transcript, analysis = meeting

        searchable_text = f"""
        Meeting Title: {title}
        Transcript: {transcript}
        AI Analysis: {analysis}
        """

        meeting_texts.append(searchable_text)

    # Convert meeting text and search query into embeddings
    meeting_embeddings = model.encode(
        meeting_texts,
        convert_to_tensor=True
    )

    query_embedding = model.encode(
        query,
        convert_to_tensor=True
    )

    # Compare meanings using cosine similarity
    similarity_scores = util.cos_sim(
        query_embedding,
        meeting_embeddings
    )[0]

    results = []

    for index, score in enumerate(similarity_scores):
        results.append({
            "meeting": meetings[index],
            "score": float(score)
        })

    # Highest similarity first
    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results




