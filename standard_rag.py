# standard_rag.py

from sentence_transformers import util
import torch

def get_standard_rag_context(question: str, docs: list, model) -> str:
    """
    Finds the most relevant document chunks using vector search.
    """
    doc_texts = [doc['content'] for doc in docs]
    
    # Encode the documents and the user question
    doc_embeddings = model.encode(doc_texts, convert_to_tensor=True)
    question_embedding = model.encode(question, convert_to_tensor=True)
    
    # Compute cosine similarities and get the top 2 conflicting results
    cosine_scores = util.cos_sim(question_embedding, doc_embeddings)
    top_results = torch.topk(cosine_scores, k=2)
    
    # Combine the content of the top results into a single context string
    context = "\n---\n".join([docs[idx]['content'] for idx in top_results[1][0]])
    return context