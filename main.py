import streamlit as st
from agno.models.groq import Groq
from agno.models.message import Message
from dotenv import load_dotenv

# Carrega variáveis de ambiente (.env)
load_dotenv()

# Configuração da página
st.set_page_config(
    page_title="Henrique ChatAI",
    page_icon="🤖",
    layout="centered"
)

# CSS personalizado inspirado na barra superior do seu exemplo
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
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    </style>
""", unsafe_allow_html=True)

# Inicializa o modelo (em cache para não recriar a cada interação)
@st.cache_resource
def carregar_modelo():
    return Groq(id="openai/gpt-oss-120b")

model = carregar_modelo()

# Inicializa o histórico do chat na sessão
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Olá! Como posso ajudar você hoje?"}
    ]

# --- BARRA SUPERIOR ---
col_status, col_acao = st.columns([4, 1])

with col_status:
    st.markdown(
        '<div class="top-bar">🟢 Modelo Groq (gpt-oss-120b) pronto para conversa</div>',
        unsafe_allow_html=True
    )

with col_acao:
    if st.button("Limpar Chat", use_container_width=True):
        st.session_state.messages = [
            {"role": "assistant", "content": "Chat reiniciado! Como posso ajudar?"}
        ]
        st.rerun()

st.title("🤖 Henrique ChatAI")

# --- EXIBIÇÃO DO HISTÓRICO ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- ENTRADA DO USUÁRIO ---
if prompt := st.chat_input("Digite sua mensagem..."):
    # Exibe e salva a mensagem do usuário
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Gera e exibe a resposta do assistente
    with st.chat_message("assistant"):
        with st.spinner("Pensando..."):
            try:
                # Converte o histórico para o formato Message do Agno
                agno_messages = [
                    Message(role=m["role"], content=m["content"])
                    for m in st.session_state.messages
                ]
                assistant_msg = Message(role="assistant", content="")

                resposta = model.invoke(
                    messages=agno_messages,
                    assistant_message=assistant_msg
                ).content

                st.markdown(resposta)
                st.session_state.messages.append({"role": "assistant", "content": resposta})

            except Exception as ex:
                err_str = str(ex).lower()
                if any(k in err_str for k in ["api key", "authentication", "401", "invalid_api_key"]):
                    erro_msg = "⚠️ Você precisa configurar uma chave de API válida no arquivo `.env` (`GROQ_API_KEY`)."
                elif any(k in err_str for k in ["too long", "context", "token", "413", "max_tokens"]):
                    erro_msg = "⚠️ Sua mensagem ou o histórico ficou muito longo para o limite do modelo."
                else:
                    erro_msg = f"⚠️ Erro: {ex}"

                st.error(erro_msg)
