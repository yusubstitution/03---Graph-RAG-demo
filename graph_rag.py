# graph_rag.py

import networkx as nx

def get_clean_triples_from_relevance(docs: list) -> list:
    """
    Placeholder for your live Relevance.ai API call.
    This function processes the documents and returns clean, validated triples.
    """
    # In your real app, you would make an API call to your Relevance.ai workflow here.
    # For this demo, we return the expected final output.
    print("Simulating call to Relevance.ai to extract and validate triples...")
    return [
      {'subject': 'API requests method', 'predicate': 'is', 'object': 'JSON payload'},
      {'subject': 'JSON object', 'predicate': 'must contain', 'object': 'userId and payloadBody keys'},
      {'subject': 'XML', 'predicate': 'is', 'object': 'deprecated'}
    ]

def create_knowledge_graph(triples: list) -> nx.DiGraph:
    """
    Builds a directed graph from a list of triples.
    """
    G = nx.DiGraph()
    for triple in triples:
        G.add_edge(triple['subject'], triple['object'], label=triple['predicate'])
    return G

def get_graph_rag_context_advanced(question: str, graph: nx.DiGraph, client) -> str:
    """
    Uses an LLM to parse the user question into keywords, then queries the graph.
    """
    # Step 1: Use an LLM to extract key entities from the question
    try:
        prompt = f"Extract the key nouns and concepts from the following user question. Return them as a comma-separated list. Question: \"{question}\""
        response = client.chat.completions.create(
            model="google/gemini-flash-1.5",
            messages=[{"role": "system", "content": prompt}]
        )
        keywords = [k.strip() for k in response.choices[0].message.content.lower().split(',')]
    except Exception as e:
        print(f"LLM keyword extraction failed: {e}. Falling back to simple split.")
        keywords = question.lower().split()
    
    # Step 2: Search the graph using these keywords
    relevant_triples = []
    for u, v, data in graph.edges(data=True):
        if any(kw in u.lower() for kw in keywords) or any(kw in v.lower() for kw in keywords):
            relevant_triples.append(f"{u} {data['label']} {v}.")
            
    return " ".join(list(set(relevant_triples))) # Use set to de-duplicate