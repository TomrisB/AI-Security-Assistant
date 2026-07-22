import os
import math
import streamlit as st
import ollama
from ingestion import load_and_chunk_documents
from database import init_db, save_chunks, load_all_documents


st.set_page_config(page_title="SOC Tactical AI Copilot", page_icon="🛡️", layout="wide")

#EXTERNAL CSS INJECTION 
if os.path.exists("style.css"):
    with open("style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
else:
    st.warning("style.css file not detected. Falling back to default styling.")

def cosine_similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


def find_relevant(query_embedding, doc_embeddings, documents, log_hint=None, top_k=1, threshold=0.40):
    scores = []
    for i, doc_emb in enumerate(doc_embeddings):
        item = documents[i]
        source_lower = item["source"].lower()
        
  
        if log_hint == "ssh" and "sql" in source_lower:
            continue

        if log_hint == "web" and ("brute" in source_lower or "ssh" in source_lower):
            continue
            
        score = cosine_similarity(query_embedding, doc_emb)
        if score >= threshold:
            scores.append((i, score))
            
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:top_k]

@st.cache_resource
def initialize_rag_system():
    init_db()
    documents, doc_embeddings = load_all_documents()
    
    if not documents:
        data_folder = "./data"
        documents = load_and_chunk_documents(data_folder, chunk_size=400, chunk_overlap=100)
        if documents:
            doc_embeddings = []
            for item in documents:
                response = ollama.embeddings(model="nomic-embed-text", prompt=item["text"])
                doc_embeddings.append(response["embedding"])
            save_chunks(documents, doc_embeddings)
            
    return documents, doc_embeddings

with st.spinner("⚡ CORRIDOR ESTABLISHED: Connecting to Ollama Grid..."):
    documents, doc_embeddings = initialize_rag_system()

if "blue_messages" not in st.session_state:
    st.session_state.blue_messages = []
if "red_messages" not in st.session_state:
    st.session_state.red_messages = []

# SIDEBAR COMMAND INTERFACE 
with st.sidebar:
    st.markdown("<h2 style='color:#38bdf8; text-shadow: 0 0 5px #38bdf8;'>🔮 CORE CONTROL</h2>", unsafe_allow_html=True)
    operation_mode = st.selectbox(
        "Select Agent Profile:",
        ["Blue Team (Defensive & SOC)", "Red Team (Offensive & Pentest)"]
    )
    
    st.divider()
    
    st.markdown("<h3 style='color:#a78bfa;'>🛰️ DISK STREAM</h3>", unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Feed live target log into volatile memory:", 
        type=["log", "txt", "json"]
    )
    
    live_log_payload = ""
    log_hint = None # Heuristic classifier
    
    if uploaded_file is not None:
        try:
            live_log_payload = uploaded_file.read().decode("utf-8")
            st.markdown(f"<div class='status-card' style='border-left-color:#10b981; color:#10b981;'>📡 TARGET INJECTED:<br><b>{uploaded_file.name}</b></div>", unsafe_allow_html=True)
            
           
            fname = uploaded_file.name.lower()
            if "auth" in fname or "ssh" in fname:
                log_hint = "ssh"
            elif "web" in fname or "access" in fname or "sql" in fname:
                log_hint = "web"
        except Exception as e:
            st.error(f"Ingestion breach: {e}")
    else:
        st.markdown("<div style='color:#64748b; font-size:0.8rem;'>Volatile storage empty. Using static knowledge vault only.</div>", unsafe_allow_html=True)

    st.divider()
    st.markdown("<h3 style='color:#f59e0b;'>📊 MATRIX INTEL</h3>", unsafe_allow_html=True)
    if documents:
        st.markdown(f"<div style='color:#38bdf8; font-size:0.9rem;'>Vault Layers: <b>{len(documents)} Rules Active</b></div>", unsafe_allow_html=True)
    
    st.divider()
    if st.button("TERMINAL PURGE (Clear Chat)"):
        if operation_mode == "Blue Team (Defensive & SOC)":
            st.session_state.blue_messages = []
        else:
            st.session_state.red_messages = []
        st.rerun()

# MAIN COMMAND NODE 
if operation_mode == "Blue Team (Defensive & SOC)":
    st.markdown("<div class='cyber-title'>🛡️ BLUE TEAM | TACTICAL SOC NODE</div>", unsafe_allow_html=True)
    if uploaded_file:
        st.markdown(f"<div class='status-card'><b>AUDITING TELEMETRY:</b> {uploaded_file.name} | Buffer size: {len(live_log_payload)} units</div>", unsafe_allow_html=True)
    active_history = st.session_state.blue_messages
else:
    st.markdown("<div class='cyber-title' style='color:#f87171; text-shadow: 0 0 10px rgba(248,113,113,0.6); border-bottom-color:#f87171;'>⚔️ RED TEAM | ADVERSARY SIMULATION</div>", unsafe_allow_html=True)
    if uploaded_file:
        st.markdown(f"<div class='danger-card'><b>VULNERABILITY TARGET IDENTIFIED:</b> {uploaded_file.name}</div>", unsafe_allow_html=True)
    active_history = st.session_state.red_messages

# Render isolated logs
for message in active_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "sources" in message and message["sources"]:
            st.caption(f"🔍 [Cross-Referenced Vault]: {', '.join(message['sources'])}")

# User query interaction loop
if query := st.chat_input("Input sequence command or prompt for matrix analysis..."):
    with st.chat_message("user"):
        st.markdown(query)
    active_history.append({"role": "user", "content": query})
    
    context = "No relevant security mitigation found in the knowledge vault for this telemetry."
    source_list = []
    
  
    if not log_hint:
        q_lower = query.lower()
        if "ssh" in q_lower or "linux" in q_lower or "auth" in q_lower:
            log_hint = "ssh"
        elif "web" in q_lower or "sql" in q_lower:
            log_hint = "web"
    
    if documents and doc_embeddings:
        query_response = ollama.embeddings(model="nomic-embed-text", prompt=query)
        query_embedding = query_response["embedding"]
        
       
        results = find_relevant(query_embedding, doc_embeddings, documents, log_hint=log_hint, top_k=1, threshold=0.40)
        
        if results:
            context_items = []
            source_files = set()
            for i, _ in results:
                item = documents[i]
                context_items.append(f"[Intel File: {item['source']}]:\n{item['text']}")
                source_files.add(item["source"])
            context = "\n\n".join(context_items)
            source_list = list(source_files)

#  BLUE TEAM
    if operation_mode == "Blue Team (Defensive & SOC)":
        target_model = "qwen2.5:0.5b"
        system_prompt = (
            "You are a strict Linux OS Syslog Parser. You must ONLY output raw facts inside the designated format.\n"
            "CRITICAL PROTOCOLS:\n"
            "1. If the user asks about adding web-based tokens (JWT) or Web Database field encryption to secure Linux OS user accounts, you must explicitly state 'N/A - Incompatible Architecture' in SOC Action.\n"
            "2. Never mention SQL Injection or Web Applications when processing SSH/auth.log data.\n"
            "3. Do not add any conversational texts, notes, or introductions.\n\n"
            f"--- START INTEL ---\n{context}\n--- END INTEL ---\n\n"
            "Your output must exactly use this template:\n"
            "### [ANALYSIS MATRIX]\n"
            "- **Threat Status:** [Suspicious / Clear Threat / Normal]\n"
            "- **Log Evidence:** [1 sentence summarizing the log data exactly]\n"
            "- **Rule Mapping:** [Filename or None]\n"
            "- **SOC Action:** [Single bash command, N/A, or Incompatible Architecture]"
        )
        
    # RED TEAM 
    else:
        target_model = "qwen2.5-coder:1.5b"
        system_prompt = (
            "You are a strict command-line Exploit Script Generator. Output ONLY the specified structure.\n"
            "CRITICAL PROTOCOLS:\n"
            "1. If the log context data is SSH/auth, the Target Parameter MUST be an OS port/service (e.g., Port 22), NEVER an HTTP web URL path like '/ssh/login'.\n"
            "2. The Conceptual PoC for an SSH target must use direct network or terminal logic (like loops or hydra commands), NEVER web tools like 'curl' or HTTP POST payloads.\n"
            "3. No notes or summaries are permitted outside the structure.\n\n"
            f"<RETRIEVED_INTEL>\n{context}\n</RETRIEVED_INTEL>\n\n"
            "Output Structure:\n"
            "### [EXPLOIT MATRIX]\n"
            "- **Attack Vector:** [One-line vector description]\n"
            "- **Target Parameter:** [The specific service port or parameter]\n"
            "- **Conceptual PoC:** \n```bash\n[1-2 lines of direct automated command tool code, NO web curls]\n```"
        )

    # Secure payload routing
    user_payload = (
        f"LIVE LOG DATA TO PARSE:\n{live_log_payload if live_log_payload else 'No live file streamed.'}\n\n"
        f"User Query Directive: {query}"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_payload},
    ]
    
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""
        
        stream = ollama.chat(
            model=target_model, 
            messages=messages, 
            stream=True,
            options={
                "temperature": 0.0,
                "top_p": 0.1,
                "top_k": 5,
                "repeat_penalty": 1.3
            }
        )
        
        for chunk in stream:
            content = chunk.get('message', {}).get('content', '')
            if content:
                full_response += content
                response_placeholder.markdown(full_response + "▌")
        
        response_placeholder.markdown(full_response)
        
        if source_list:
            st.caption(f"🔍 [Cross-Referenced Vault]: {', '.join(source_list)}")
            
    active_history.append({
        "role": "assistant", 
        "content": full_response,
        "sources": source_list
    })