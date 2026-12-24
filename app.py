
import json
from pathlib import Path
from datetime import datetime

import streamlit as st

ARQUIVO = Path("partidas.json")

st.set_page_config(
    page_title="XBOW2",
    page_icon="🏹",
    layout="centered"
)


def carregar_partidas():
    if not ARQUIVO.exists():
        return []

    try:
        with open(ARQUIVO, "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except (json.JSONDecodeError, OSError):
        return []


def salvar_partidas(partidas):
    with open(ARQUIVO, "w", encoding="utf-8") as arquivo:
        json.dump(partidas, arquivo, ensure_ascii=False, indent=4)


st.title("🏹 XBOW2")
st.subheader("Análise de partidas — X-Bow 3.0")

aba = st.radio(
    "Menu",
    ["Registrar partida", "Histórico", "Estatísticas"],
    horizontal=True
)

partidas = carregar_partidas()

if aba == "Registrar partida":
    st.header("Registrar nova partida")

    with st.form("form_partida"):
        deck = st.text_input("Deck adversário")

        resultado = st.selectbox(
            "Resultado",
            ["Vitória", "Derrota"]
        )

        erros_disponiveis = [
            "Gasto excessivo de elixir",
            "Defesa ruim",
            "Ataque precipitado",
            "Ciclo ruim",
            "Posicionamento incorreto",
            "Gestão ruim do tempo"
        ]

        erros = st.multiselect(
            "Erros identificados",
            erros_disponiveis
        )

        observacoes = st.text_area("Observações da partida")

        enviar = st.form_submit_button("Salvar partida")

        if enviar:
            if not deck.strip():
                st.error("Informe o deck adversário.")
            else:
                partida = {
                    "data": datetime.now().isoformat(timespec="minutes"),
                    "deck_adversario": deck.strip(),
                    "resultado": resultado,
                    "erros": erros,
                    "observacoes": observacoes
                }

                partidas.append(partida)
                salvar_partidas(partidas)

                st.success("Partida registrada com sucesso!")
                st.rerun()

elif aba == "Histórico":
    st.header("Histórico de partidas")

    if not partidas:
        st.info("Nenhuma partida registrada.")
    else:
        for i, partida in enumerate(reversed(partidas), 1):
            with st.expander(
                f"Partida {len(partidas) - i + 1} — "
                f"{partida['deck_adversario']}"
            ):
                st.write("Data:", partida.get("data", "Não informada"))
                st.write("Resultado:", partida.get("resultado", ""))
                st.write("Erros:", ", ".join(partida.get("erros", [])) or "Nenhum")
                st.write("Observações:", partida.get("observacoes", ""))

elif aba == "Estatísticas":
    st.header("Estatísticas gerais")

    total = len(partidas)
    vitorias = sum(
        1 for p in partidas
        if p.get("resultado", "").lower() == "vitória"
    )
    derrotas = sum(
        1 for p in partidas
        if p.get("resultado", "").lower() == "derrota"
    )

    taxa = (vitorias / total * 100) if total else 0

    col1, col2, col3 = st.columns(3)
    col1.metric("Partidas", total)
    col2.metric("Vitórias", vitorias)
    col3.metric("Derrotas", derrotas)

    st.metric("Taxa de vitória", f"{taxa:.1f}%")

    st.subheader("Erros mais frequentes")

    contagem = {}
    for partida in partidas:
        for erro in partida.get("erros", []):
            contagem[erro] = contagem.get(erro, 0) + 1

    if contagem:
        for erro, quantidade in sorted(
            contagem.items(),
            key=lambda item: item[1],
            reverse=True
        ):
            st.write(f"- {erro}: {quantidade}")
    else:
        st.info("Nenhum erro registrado.")
