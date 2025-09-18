# graphrag_demo.py

import streamlit as st
import openai
from sentence_transformers import SentenceTransformer
from pyvis.network import Network
import streamlit.components.v1 as components
import tempfile
import os

# Import functions from your other files
from source_data import documents
from standard_rag import get_standard_rag_context
from graph_rag import get_clean_triples_from_relevance, create_knowledge_graph, get_graph_rag_context_advanced

# --- Page and Model Setup ---
# This MUST be the first st. command.
st.set_page_config(layout="wide")

st.title("Demo: Standard RAG vs. Knowledge Graph RAG")
st.write(
    """
    A knowledge base for an evolving product will always contain conflicting articles. 
    This often occurs as a necessity for supporting legacy customers and managing migrations. 
    The difficulty with Standard RAG is that may struggle to pull back correct information, mixing in old and new content, 
    leading to frustrated users and potentially costly errors. Using a Knowledge Graph based RAG can be a more reliable and consistent solution,
    especially when the source data is inconsistent, enabling an AI chatbot to provide a single correct answer to a users question.
    """
)

st.markdown("""
    Below are two sample Knowledge Base articles demonstrating this situation:        
    * Google Doc link to the **Up to date** version of the API documentation: [Formatting API Requests with JSON](https://docs.google.com/document/d/1CXMw_4MwskfX_qf9JlGjgJybaqBWLck3IvXThAPnvGI/edit?usp=sharing)
    * Google Doc link to the **Deprecated** version of the API documentation: [Formatting API Requests with XML](https://docs.google.com/document/d/1vy_RaVNdc8Q9Rxx1njPsK8-TTVSVIMXqPRQtdRnrYMo/edit?usp=sharing)
    ---
    ## Customer Support Chatbot
    Sorry for this demo the question is locked.
            """)


# Load models and clients once using Streamlit's caching
@st.cache_resource
def load_models_and_clients():
    sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
    api_client = openai.OpenAI(
      base_url="https://openrouter.ai/api/v1",
      api_key=st.secrets["OPENROUTER_API_KEY"],
    )
    return sentence_model, api_client

sentence_model, client = load_models_and_clients()

# --- LLM Synthesis Function ---
def get_llm_response(question: str, context: str) -> str:
    """Calls the LLM to synthesize a final answer from the given context."""
    try:
        response = client.chat.completions.create(
            model="google/gemini-2.0-flash-001",
            messages=[
                {"role": "system", "content": "You are a helpful customer support assistant. Answer the user's question based ONLY on the provided context. Be clear and concise."},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error calling LLM: {e}"

# --- Streamlit UI ---
user_question = st.text_input(
    "How can I help you today?",
    "Can I use XML to submit an API request?",
    disabled=True # Locked for the demo
)

if 'results' not in st.session_state:
    st.session_state.results = None

if st.button("Get Answers"):
    # Clear previous results
    st.session_state.results = None
    
    # Run the live agent workflow with a status spinner
    with st.spinner('Running AI agents to process documents... This may take a minute or two.'):
        # 1. Pull the secrets from the .toml file
        relevance_project_id = st.secrets["RELEVANCE_PROJECT_ID"]
        relevance_api_key = st.secrets["RELEVANCE_API_KEY"]
        relevance_region = st.secrets["RELEVANCE_REGION"]
        
        # 2. Call the live agent orchestrator
        clean_triples = get_clean_triples_from_relevance(
            documents, relevance_project_id, relevance_api_key, relevance_region
        )

    # 3. Check for errors and proceed
    if not clean_triples or ("error" in clean_triples[0]):
        st.error(f"Failed to process documents with AI agents: {clean_triples[0]['error']}")
    else:
        st.success("AI agents completed successfully! Generating comparison...")
        
        # 4. Build the knowledge graph from the live results
        kg = create_knowledge_graph(clean_triples)
        
        # Run Standard RAG 
        standard_context = get_standard_rag_context(user_question, documents, sentence_model)
        standard_answer = get_llm_response(user_question, standard_context)
        
        # Run Knowledge Graph RAG with the newly built graph
        graph_context = get_graph_rag_context_advanced(user_question, kg, client)
        graph_answer = get_llm_response(user_question, graph_context)
        
        # 5. Save everything to the session state for display
        st.session_state.results = {
            "s_context": standard_context, "s_answer": standard_answer,
            "g_context": graph_context, "g_answer": graph_answer,
            "knowledge_graph": kg # Save the live graph for visualization
        }

if st.session_state.results:
    # --- Create a dedicated container for the two-column results ---
    results_container = st.container()
    with results_container:
        col1, col2 = st.columns(2)
        with col1:
            st.header("Standard RAG")
            st.subheader("Context Provided to LLM:")
            st.error(st.session_state.results['s_context'])
            st.subheader("LLM's Answer:")
            st.write(st.session_state.results['s_answer'])
        with col2:
            st.header("Knowledge Graph RAG")
            st.subheader("Context Provided to LLM:")
            st.success(st.session_state.results['g_context'])
            st.subheader("LLM's Answer:")
            st.write(st.session_state.results['g_answer'])

# --- Graph Visualization ---
# Now, place the visualization code in its own separate section, outside the container above.
# This ensures it is not influenced by the column layout in any way.
st.header("Visualizing the Knowledge Graph")
if st.session_state.results and st.session_state.results.get("knowledge_graph"):
    try:
        kg = st.session_state.results["knowledge_graph"]
        net = Network(height='700px', width='1000px', directed=True, notebook=True, cdn_resources='in_line')
        net.repulsion(
            node_distance=150,
            central_gravity=0.2,
            spring_length=200,
            spring_strength=0.05,
            damping=0.09
        )
        net.from_nx(kg)
        for edge in net.edges:
            nx_edge = kg.get_edge_data(edge['from'], edge['to'])
            if nx_edge and 'label' in nx_edge:
                edge['label'] = nx_edge['label']

        graph_html = net.generate_html()
        components.html(graph_html, height=735, width=1010)
        
    except Exception as e:
        st.error(f"Could not generate graph visualization: {e}")