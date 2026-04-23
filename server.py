import streamlit as st
import random
import pandas as pd
from datetime import datetime
import sqlite3
import time

st.set_page_config(page_title="Monitoramento de Motores", layout="wide")

# =========================
# LOGIN CONFIG
# =========================
USUARIO = "admin"
SENHA = "1234"

USUARIO1 = "Victor"
SENHA1 = "12345"

if "logado" not in st.session_state:
    st.session_state.logado = False

if "perfil" not in st.session_state:
    st.session_state.perfil = None

# =========================
# LOGIN
# =========================
if not st.session_state.logado:

    st.title("🔐 Login do Sistema")

    usuario_input = st.text_input("Usuário")
    senha_input = st.text_input("Senha", type="password")

    if st.button("Entrar"):

        if usuario_input == USUARIO and senha_input == SENHA:
            st.session_state.logado = True
            st.session_state.perfil = "admin"
            st.rerun()

        elif usuario_input == USUARIO1 and senha_input == SENHA1:
            st.session_state.logado = True
            st.session_state.perfil = "consulta"
            st.rerun()

        else:
            st.error("Usuário ou senha incorretos")

    st.stop()

# =========================
# CONFIG LOGO
# =========================
LOGO_PATH = "ex.jpeg"

# =========================
# BANCO
# =========================
conn = sqlite3.connect("sensores.db", check_same_thread=False)
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS dados (
    timestamp TEXT,
    motor TEXT,
    tipo TEXT,
    sensor TEXT,
    valor REAL
)
''')
conn.commit()

# =========================
# CONFIG
# =========================
MOTORES = ["Motor 1", "Motor 2", "Motor 3"]

SENSORES = {
    "Vibração": ["Mancal Dianteiro", "Mancal Traseiro"],
    "Temperatura": ["Estator"]
}

LIMITES = {
    "Vibração": (0, 10),
    "Temperatura": (30, 120)
}

# =========================
# ESTADO
# =========================
if "running" not in st.session_state:
    st.session_state.running = False

# =========================
# SIDEBAR
# =========================
try:
    st.sidebar.image(LOGO_PATH, width=200)
except:
    st.sidebar.write("(adicione o logo no caminho)")

# BOTÃO (somente admin)
if st.session_state.perfil == "admin":
    if st.session_state.running:
        if st.sidebar.button("🔴 PARAR", use_container_width=True):
            st.session_state.running = False
            st.rerun()
    else:
        if st.sidebar.button("🟢 INICIAR", use_container_width=True):
            st.session_state.running = True
            st.rerun()
else:
    st.sidebar.info("Modo consulta (sem controle)")

# LOGOUT
if st.sidebar.button("🚪 Sair"):
    st.session_state.logado = False
    st.session_state.perfil = None
    st.rerun()

st.sidebar.markdown("---")

# MENU COM CONTROLE DE ACESSO
if st.session_state.perfil == "consulta":
    pagina = "Consulta"
else:
    pagina = st.sidebar.radio("Navegação", ["Monitoramento", "Consulta"])

# =========================
# SENSOR (SIMULAÇÃO)
# =========================
def read_sensor(tipo):
    min_v, max_v = LIMITES[tipo]
    return round(random.uniform(min_v, max_v), 2)

# =========================
# MONITORAMENTO (ADMIN)
# =========================
if pagina == "Monitoramento":

    st.title("🏭 Monitoramento em Tempo Real")

    placeholder = st.empty()

    while st.session_state.running:

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        for motor in MOTORES:
            for tipo in SENSORES:
                for sensor in SENSORES[tipo]:
                    valor = read_sensor(tipo)

                    c.execute(
                        "INSERT INTO dados VALUES (?, ?, ?, ?, ?)",
                        (timestamp, motor, tipo, sensor, valor)
                    )

        conn.commit()

        with placeholder.container():

            for motor in MOTORES:
                with st.expander(f"🔧 {motor}", expanded=True):

                    col1, col2 = st.columns(2)

                    # Vibração
                    with col1:
                        st.subheader("📈 Vibração")

                        for sensor in SENSORES["Vibração"]:
                            df = pd.read_sql_query(f"""
                                SELECT * FROM dados
                                WHERE motor = '{motor}'
                                AND tipo = 'Vibração'
                                AND sensor = '{sensor}'
                                ORDER BY timestamp DESC LIMIT 50
                            """, conn)

                            if not df.empty:
                                df = df[::-1]
                                st.markdown(f"**{sensor}**")
                                st.line_chart(df.set_index("timestamp")["valor"])

                                valor_atual = df.iloc[-1]["valor"]
                                st.metric(f"Atual - {sensor}", valor_atual)

                                if valor_atual > 7:
                                    st.error("⚠️ Vibração Alta")

                    # Temperatura
                    with col2:
                        st.subheader("🌡️ Temperatura")

                        for sensor in SENSORES["Temperatura"]:
                            df = pd.read_sql_query(f"""
                                SELECT * FROM dados
                                WHERE motor = '{motor}'
                                AND tipo = 'Temperatura'
                                AND sensor = '{sensor}'
                                ORDER BY timestamp DESC LIMIT 50
                            """, conn)

                            if not df.empty:
                                df = df[::-1]
                                st.markdown(f"**{sensor}**")
                                st.line_chart(df.set_index("timestamp")["valor"])

                                valor_atual = df.iloc[-1]["valor"]
                                st.metric(f"Atual - {sensor}", valor_atual)

                                if valor_atual > 90:
                                    st.warning("🔥 Temperatura Elevada")

        time.sleep(1)

# =========================
# CONSULTA
# =========================
if pagina == "Consulta":

    st.title("📊 Consulta de Histórico")

    motor_hist = st.selectbox("Motor", MOTORES)
    tipo_hist = st.selectbox("Tipo", list(SENSORES.keys()))
    sensor_hist = st.selectbox("Sensor", SENSORES[tipo_hist])

    col1, col2 = st.columns(2)

    with col1:
        data_inicio = st.date_input("Data início")
        hora_inicio = st.time_input("Hora início")

    with col2:
        data_fim = st.date_input("Data fim")
        hora_fim = st.time_input("Hora fim")

    if st.button("Buscar"):

        dt_inicio = f"{data_inicio} {hora_inicio}"
        dt_fim = f"{data_fim} {hora_fim}"

        query = f"""
        SELECT * FROM dados
        WHERE motor = '{motor_hist}'
        AND tipo = '{tipo_hist}'
        AND sensor = '{sensor_hist}'
        AND timestamp BETWEEN '{dt_inicio}' AND '{dt_fim}'
        """

        df = pd.read_sql_query(query, conn)

        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"])

            st.line_chart(df.set_index("timestamp")["valor"])
            st.dataframe(df)

            st.download_button(
                "📥 Baixar CSV",
                df.to_csv(index=False).encode('utf-8'),
                "historico.csv",
                "text/csv"
            )
        else:
            st.warning("Nenhum dado encontrado")