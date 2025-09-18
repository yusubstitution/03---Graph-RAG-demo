# graph_rag.py

import networkx as nx
import json
from relevance_api_client import run_agent_and_poll

BUILDER_AGENT_ID = "4abb6798-7ffa-4aed-8b30-24e3cd377151"
CRITIC_AGENT_ID = "3e331a15-5271-443f-9e1c-8e020469cfa2"

def get_clean_triples_from_relevance(documents: list, project_id: str, api_key: str, region: str) -> list:
    all_builder_outputs = []

    # --- Step 1 & 2: Run Builder Agent on each document ---
    for i, doc in enumerate(documents):
        print(f"Running Builder agent on Document {i+1}...")
        
        # --- KEY CHANGE HERE ---
        # Format the parameters into a single string to match what the API expects.
        # We use json.dumps to ensure the content is correctly formatted as a string.
        builder_params_string = (
            f"document_content: {json.dumps(doc['content'])}\n"
            f"document_metadata: {json.dumps(doc['metadata'])}"
        )
        
        builder_output = run_agent_and_poll(region, project_id, api_key, BUILDER_AGENT_ID, builder_params_string)
        
        if "error" in builder_output:
            return [{"error": f"Builder agent failed on Doc {i+1}: {builder_output['error']}"}]
        
        all_builder_outputs.extend(builder_output)

    # --- Step 3: Run Critic Agent on the combined list ---
    print("Running Critic agent on combined triples...")
    
    # Format the critic's parameters into a single string as well.
    critic_params_string = f"list_of_triples: {json.dumps(all_builder_outputs)}"
    
    critic_output = run_agent_and_poll(region, project_id, api_key, CRITIC_AGENT_ID, critic_params_string)
    
    if "error" in critic_output:
        return [{"error": f"Critic agent failed: {critic_output['error']}"}]

    return critic_output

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