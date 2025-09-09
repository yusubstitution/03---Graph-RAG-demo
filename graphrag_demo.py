# graphrag_demo.py

import streamlit as st
import openai
from sentence_transformers import SentenceTransformer
from pyvis.network import Network
import streamlit.components.v1 as components

# Import functions from your other files
from source_data import documents
from standard_rag import get_standard_rag_context
from graph_rag import get_clean_triples_from_relevance, create_knowledge_graph, get_graph_rag_context_advanced

# --- Page and Model Setup ---
st.set_page_config(layout="wide")
st.title("Demo: Standard RAG vs. Knowledge Graph RAG")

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

@st.cache_resource
def setup_knowledge_graph():
    triples = get_clean_triples_from_relevance(documents)
    return create_knowledge_graph(triples)

kg = setup_knowledge_graph()

# --- LLM Synthesis Function ---
def get_llm_response(question: str, context: str) -> str:
    """Calls the LLM to synthesize a final answer from the given context."""
    try:
        response = client.chat.completions.create(
            model="google/gemini-flash-1.5",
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
    "Enter your question:",
    "What is the proper way to format the API request?",
    disabled=True # Locked for the demo
)

if 'results' not in st.session_state:
    st.session_state.results = None

if st.button("Get Answers"):
    # Run Standard RAG
    standard_context = get_standard_rag_context(user_question, documents, sentence_model)
    standard_answer = get_llm_response(user_question, standard_context)
    
    # Run Knowledge Graph RAG
    graph_context = get_graph_rag_context_advanced(user_question, kg, client)
    graph_answer = get_llm_response(user_question, graph_context)
    
    st.session_state.results = {
        "s_context": standard_context, "s_answer": standard_answer,
        "g_context": graph_context, "g_answer": graph_answer
    }

if st.session_state.results:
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
st.header("Visualizing the Knowledge Graph")
net = Network(height='450px', width='100%', directed=True, notebook=True, cdn_resources='in_line')
net.from_nx(kg)
for edge in net.edges:
    nx_edge = kg.get_edge_data(edge['from'], edge['to'])
    if nx_edge and 'label' in nx_edge:
        edge['label'] = nx_edge['label']
try:
    path = '/tmp'
    net.save_graph(f'{path}/kg_graph.html')
    HtmlFile = open(f'{path}/kg_graph.html', 'r', encoding='utf-8')
    components.html(HtmlFile.read(), height=485)
except Exception as e:
    st.error(f"Could not generate graph visualization: {e}")