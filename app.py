
import json
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict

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
            dados = json.load(arquivo)
            return dados if isinstance(dados, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def salvar_partidas(partidas):
    with open(ARQUIVO, "w", encoding="utf-8") as arquivo:
        json.dump(partidas, arquivo, ensure_ascii=False, indent=4)


def normalizar(texto):
    return " ".join(texto.strip().lower().split())


st.title("🏹 XBOW2")
st.caption("Análise de desempenho — X-Bow 3.0")

partidas = carregar_partidas()

aba = st.radio(
    "Menu",
    ["Registrar partida", "Histórico", "Estatísticas", "Confrontos"],
    horizontal=True
)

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
            deck = partida.get("deck_adversario", "Desconhecido")

            with st.expander(f"Partida {len(partidas) - i + 1} — {deck}"):
                st.write("Data:", partida.get("data", "Não informada"))
                st.write("Resultado:", partida.get("resultado", ""))
                st.write(
                    "Erros:",
                    ", ".join(partida.get("erros", [])) or "Nenhum"
                )
                st.write(
                    "Observações:",
                    partida.get("observacoes", "")
                )


elif aba == "Estatísticas":
    st.header("Estatísticas gerais")

    total = len(partidas)

    vitorias = sum(
        1 for p in partidas
        if normalizar(p.get("resultado", "")) in ("vitória", "vitoria")
    )

    derrotas = sum(
        1 for p in partidas
        if normalizar(p.get("resultado", "")) == "derrota"
    )

    taxa = vitorias / total * 100 if total else 0

    col1, col2, col3 = st.columns(3)
    col1.metric("Partidas", total)
    col2.metric("Vitórias", vitorias)
    col3.metric("Derrotas", derrotas)

    st.metric("Taxa de vitória", f"{taxa:.1f}%")

    st.subheader("Erros mais frequentes")

    contagem = Counter(
        erro
        for partida in partidas
        for erro in partida.get("erros", [])
    )

    if contagem:
        for erro, quantidade in contagem.most_common():
            st.write(f"- {erro}: {quantidade}")
    else:
        st.info("Nenhum erro registrado.")


elif aba == "Confrontos":
    st.header("Análise por deck adversário")

    confrontos = defaultdict(lambda: {
        "partidas": 0,
        "vitorias": 0,
        "derrotas": 0,
        "erros": Counter()
    })

    nomes_decks = {}

    for partida in partidas:
        nome = partida.get("deck_adversario", "").strip()

        if not nome:
            continue

        chave = normalizar(nome)
        nomes_decks.setdefault(chave, nome)

        dados = confrontos[chave]
        dados["partidas"] += 1

        resultado = normalizar(partida.get("resultado", ""))

        if resultado in ("vitória", "vitoria"):
            dados["vitorias"] += 1
        elif resultado == "derrota":
            dados["derrotas"] += 1

        dados["erros"].update(partida.get("erros", []))

    if not confrontos:
        st.info("Registre partidas para visualizar os confrontos.")
    else:
        linhas = []

        for chave, dados in confrontos.items():
            total_deck = dados["partidas"]
            taxa_deck = dados["vitorias"] / total_deck * 100

            linhas.append({
                "Deck": nomes_decks[chave],
                "Partidas": total_deck,
                "Vitórias": dados["vitorias"],
                "Derrotas": dados["derrotas"],
                "Taxa de vitória": f"{taxa_deck:.1f}%"
            })

        linhas.sort(
            key=lambda linha: linha["Partidas"],
            reverse=True
        )

        st.dataframe(linhas, use_container_width=True)

        st.caption(
            "A taxa de vitória é calculada com base nas partidas registradas."
        )

        deck_escolhido = st.selectbox(
            "Detalhar confronto",
            [nomes_decks[chave] for chave in confrontos]
        )

        chave_escolhida = normalizar(deck_escolhido)
        dados = confrontos[chave_escolhida]

        st.subheader(f"Contra {deck_escolhido}")

        taxa_deck = (
            dados["vitorias"] / dados["partidas"] * 100
        )

        a, b, c = st.columns(3)
        a.metric("Partidas", dados["partidas"])
        b.metric("Vitórias", dados["vitorias"])
        c.metric("Taxa de vitória", f"{taxa_deck:.1f}%")

        st.write("**Erros mais frequentes nesse confronto:**")

        if dados["erros"]:
            for erro, quantidade in dados["erros"].most_common():
                st.write(f"- {erro}: {quantidade} ocorrência(s)")
        else:
            st.write("Nenhum erro registrado.")
