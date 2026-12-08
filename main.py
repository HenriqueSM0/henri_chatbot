from contextlib import closing
from datetime import datetime
from pathlib import Path
import sqlite3

import streamlit as st
from agno.agent import Agent
from agno.models.groq import Groq
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "dados" / "dados.db"

# Configuração da página
st.set_page_config(
    page_title="Henrique ChatAI",
    page_icon="🤖",
    layout="centered"
)


def file_to_prompt(filename: str) -> str:
    try:
        with open(BASE_DIR / filename, "r", encoding="utf-8") as f:
            return f.read()
    except OSError as exc:
        return str(exc)


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                time TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL
            )
            """
        )


def save_message(role: str, content: str) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with closing(get_connection()) as conn, conn:
        conn.execute(
            "INSERT INTO history (time, role, content) VALUES (?, ?, ?)",
            (timestamp, role, content),
        )


def talk_history() -> list[dict]:
    with closing(get_connection()) as conn:
        rows = conn.execute(
            "SELECT id, time, role, content FROM history ORDER BY id ASC"
        ).fetchall()
    return [
        {"id": row[0], "time": row[1], "role": row[2], "content": row[3]}
        for row in rows
    ]


init_db()

st.markdown("""
    <style>
    .top-bar {
        background-color: #f1f8e9;
        color: #33691e;
        padding: 12px 16px;
        border-radius: 8px;
        border-left: 5px solid #33691e;
        font-family: 'Segoe UI', sans-serif;
        font-weight: 600;
        font-size: 14px;
        margin-bottom: 20px;
    }
    </style>
""", unsafe_allow_html=True)

# Inicializa o agente com a estrutura exata solicitada
@st.cache_resource
def criar_agente():
    return Agent(
        model=Groq(id="openai/gpt-oss-120b"),
        tools=[talk_history],
        add_history_to_context=False,
        instructions=[file_to_prompt('prompts/instructions.md')],
        markdown=False
    )

agent = criar_agente()

# Estado visual das mensagens na tela
if "messages" not in st.session_state:
    saved_history = talk_history()
    if saved_history:
        st.session_state.messages = [
            {"role": msg["role"], "content": msg["content"]}
            for msg in saved_history
        ]
    else:
        st.session_state.messages = [
            {"role": "assistant", "content": "Olá! Como posso ajudar você hoje?"}
        ]

# --- BARRA SUPERIOR ---
col_status, col_acao = st.columns([4, 1])

with col_status:
    st.markdown(
        '<div class="top-bar">🟢 Agente Groq (gpt-oss-120b) pronto</div>',
        unsafe_allow_html=True
    )

with col_acao:
    if st.button("Limpar Chat", use_container_width=True):
        st.session_state.messages = [
            {"role": "assistant", "content": "Chat reiniciado!"}
        ]
        st.rerun()

st.title("🤖 Henrique ChatAI")

# --- EXIBIÇÃO DO HISTÓRICO NA TELA ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# --- ENTRADA DO USUÁRIO ---
if prompt := st.chat_input("Digite sua mensagem..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    save_message("user", prompt)
    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Pensando..."):
            try:
                resposta = agent.run(prompt).content
                st.write(resposta)
                st.session_state.messages.append({"role": "assistant", "content": resposta})
                save_message("assistant", resposta)

            except Exception as ex:
                err_str = str(ex).lower()
                if any(k in err_str for k in ["api key", "authentication", "401", "invalid_api_key"]):
                    erro_msg = "⚠️ Você precisa configurar uma chave de API válida no arquivo `.env` (`GROQ_API_KEY`)."
                elif any(k in err_str for k in ["too long", "context", "token", "413", "max_tokens"]):
                    erro_msg = "⚠️ Seu prompt ficou muito longo para o limite do modelo."
                else:
                    erro_msg = f"⚠️ Erro: {ex}"

                st.error(erro_msg)