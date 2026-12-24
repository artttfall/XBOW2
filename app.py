
import json
import unicodedata
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict

import streamlit as st

ARQUIVO = Path("partidas.json")

ARQUETIPOS = [
    "Beatdown",
    "Cycle",
    "Control",
    "Siege",
    "Bridge Spam",
    "Bait",
    "Outro"
]

st.set_page_config(
    page_title="XBOW2",
    page_icon="🏹",
    layout="centered"
)


def normalizar(texto):
    texto = str(texto).strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(
        c for c in texto
        if not unicodedata.combining(c)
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


def resultado_valido(partida, resultado):
    return normalizar(
        partida.get("resultado", "")
    ) == normalizar(resultado)


st.title("🏹 XBOW2")
st.caption("Sistema de análise e desempenho — X-Bow 3.0")

partidas = carregar_partidas()

aba = st.radio(
    "Menu",
    [
        "Registrar partida",
        "Histórico",
        "Estatísticas",
        "Confrontos",
        "Arquétipos"
    ],
    horizontal=True
)


# REGISTRO DE PARTIDAS

if aba == "Registrar partida":

    st.header("Registrar nova partida")

    with st.form("form_partida"):

        deck = st.text_input("Deck adversário")

        arquetipo = st.selectbox(
            "Arquétipo adversário",
            ARQUETIPOS
        )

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

        observacoes = st.text_area(
            "Observações da partida"
        )

        enviar = st.form_submit_button("Salvar partida")

        if enviar:

            if not deck.strip():
                st.error("Informe o deck adversário.")

            else:

                partida = {
                    "data": datetime.now().isoformat(timespec="minutes"),
                    "deck_adversario": deck.strip(),
                    "arquetipo": arquetipo,
                    "resultado": resultado,
                    "erros": erros,
                    "observacoes": observacoes
                }

                partidas.append(partida)
                salvar_partidas(partidas)

                st.success("Partida registrada com sucesso!")
                st.rerun()


# HISTÓRICO

elif aba == "Histórico":

    st.header("Histórico de partidas")

    if not partidas:
        st.info("Nenhuma partida registrada.")

    else:

        st.download_button(
            "Baixar backup das partidas",
            data=json.dumps(
                partidas,
                ensure_ascii=False,
                indent=4
            ),
            file_name="backup_xbow2.json",
            mime="application/json"
        )

        for i, partida in enumerate(reversed(partidas), 1):

            deck = partida.get(
                "deck_adversario",
                "Desconhecido"
            )

            with st.expander(
                f"Partida {len(partidas) - i + 1} — {deck}"
            ):

                st.write("Data:", partida.get("data", "Não informada"))
                st.write("Deck:", deck)

                st.write(
                    "Arquétipo:",
                    partida.get("arquetipo", "Não classificado")
                )

                st.write("Resultado:", partida.get("resultado", ""))

                st.write(
                    "Erros:",
                    ", ".join(partida.get("erros", [])) or "Nenhum"
                )

                st.write(
                    "Observações:",
                    partida.get("observacoes", "")
                )


# ESTATÍSTICAS GERAIS

elif aba == "Estatísticas":

    st.header("Estatísticas gerais")

    total = len(partidas)

    vitorias = sum(
        1 for p in partidas
        if resultado_valido(p, "vitória")
    )

    derrotas = sum(
        1 for p in partidas
        if resultado_valido(p, "derrota")
    )

    total_validas = vitorias + derrotas

    taxa = (
        vitorias / total_validas * 100
        if total_validas else 0
    )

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


# CONFRONTOS POR DECK

elif aba == "Confrontos":

    st.header("Análise por deck adversário")

    confrontos = defaultdict(
        lambda: {
            "partidas": 0,
            "vitorias": 0,
            "derrotas": 0,
            "erros": Counter()
        }
    )

    nomes_decks = {}

    for partida in partidas:

        nome = partida.get(
            "deck_adversario",
            ""
        ).strip()

        if not nome:
            continue

        chave = normalizar(nome)

        nomes_decks.setdefault(chave, nome)

        dados = confrontos[chave]

        dados["partidas"] += 1

        if resultado_valido(partida, "vitória"):
            dados["vitorias"] += 1

        elif resultado_valido(partida, "derrota"):
            dados["derrotas"] += 1

        dados["erros"].update(
            partida.get("erros", [])
        )

    if not confrontos:

        st.info("Registre partidas para visualizar os confrontos.")

    else:

        linhas = []

        for chave, dados in confrontos.items():

            total_deck = dados["vitorias"] + dados["derrotas"]

            taxa_deck = (
                dados["vitorias"] / total_deck * 100
                if total_deck else 0
            )

            linhas.append({
                "Deck": nomes_decks[chave],
                "Partidas": dados["partidas"],
                "Vitórias": dados["vitorias"],
                "Derrotas": dados["derrotas"],
                "Taxa de vitória": f"{taxa_deck:.1f}%"
            })

        linhas.sort(
            key=lambda linha: linha["Partidas"],
            reverse=True
        )

        st.dataframe(
            linhas,
            use_container_width=True
        )

        deck_escolhido = st.selectbox(
            "Detalhar confronto",
            [nomes_decks[chave] for chave in confrontos]
        )

        chave_escolhida = normalizar(deck_escolhido)

        dados = confrontos[chave_escolhida]

        total_deck = dados["vitorias"] + dados["derrotas"]

        taxa_deck = (
            dados["vitorias"] / total_deck * 100
            if total_deck else 0
        )

        st.subheader(f"Contra {deck_escolhido}")

        a, b, c = st.columns(3)

        a.metric("Partidas", dados["partidas"])
        b.metric("Vitórias", dados["vitorias"])
        c.metric("Taxa de vitória", f"{taxa_deck:.1f}%")

        st.write("**Erros mais frequentes:**")

        if dados["erros"]:

            for erro, quantidade in dados["erros"].most_common():
                st.write(f"- {erro}: {quantidade} ocorrência(s)")

        else:
            st.write("Nenhum erro registrado.")


# ANÁLISE POR ARQUÉTIPO

elif aba == "Arquétipos":

    st.header("Análise por arquétipo")

    dados_arquetipos = defaultdict(
        lambda: {
            "partidas": 0,
            "vitorias": 0,
            "derrotas": 0,
            "erros": Counter()
        }
    )

    for partida in partidas:

        arquetipo = partida.get(
            "arquetipo",
            "Não classificado"
        )

        dados = dados_arquetipos[arquetipo]

        dados["partidas"] += 1

        if resultado_valido(partida, "vitória"):
            dados["vitorias"] += 1

        elif resultado_valido(partida, "derrota"):
            dados["derrotas"] += 1

        dados["erros"].update(
            partida.get("erros", [])
        )

    if not dados_arquetipos:

        st.info("Registre partidas para analisar os arquétipos.")

    else:

        linhas = []

        for nome, dados in dados_arquetipos.items():

            total_arquetipo = (
                dados["vitorias"] + dados["derrotas"]
            )

            taxa = (
                dados["vitorias"] / total_arquetipo * 100
                if total_arquetipo else 0
            )

            linhas.append({
                "Arquétipo": nome,
                "Partidas": dados["partidas"],
                "Vitórias": dados["vitorias"],
                "Derrotas": dados["derrotas"],
                "Taxa de vitória": f"{taxa:.1f}%"
            })

        linhas.sort(
            key=lambda linha: linha["Partidas"],
            reverse=True
        )

        st.dataframe(
            linhas,
            use_container_width=True
        )

        escolhido = st.selectbox(
            "Detalhar arquétipo",
            list(dados_arquetipos.keys())
        )

        dados = dados_arquetipos[escolhido]

        total_escolhido = (
            dados["vitorias"] + dados["derrotas"]
        )

        taxa = (
            dados["vitorias"] / total_escolhido * 100
            if total_escolhido else 0
        )

        st.subheader(escolhido)

        a, b, c = st.columns(3)

        a.metric("Partidas", dados["partidas"])
        b.metric("Vitórias", dados["vitorias"])
        c.metric("Taxa de vitória", f"{taxa:.1f}%")

        st.write("**Erros mais frequentes contra esse arquétipo:**")

        if dados["erros"]:

            for erro, quantidade in dados["erros"].most_common():
                st.write(f"- {erro}: {quantidade} ocorrência(s)")

        else:
            st.info("Nenhum erro registrado.")

    # DIAGNÓSTICO DE DIFICULDADE

    st.divider()

    st.subheader("Diagnóstico de dificuldade")

    confrontos_validos = [
        (nome, dados)
        for nome, dados in dados_arquetipos.items()
        if dados["vitorias"] + dados["derrotas"] >= 3
    ]

    if not confrontos_validos:

        st.info(
            "Registre pelo menos 3 partidas com resultado "
            "válido contra um arquétipo para gerar o diagnóstico."
        )

    else:

        nome, dados = min(
            confrontos_validos,
            key=lambda item: (
                item[1]["vitorias"] /
                (item[1]["vitorias"] + item[1]["derrotas"])
            )
        )

        total = dados["vitorias"] + dados["derrotas"]

        taxa = dados["vitorias"] / total * 100

        st.warning(
            f"Seu confronto com menor taxa de vitória é: {nome}"
        )

        st.write(
            f"Taxa de vitória: {taxa:.1f}%"
        )

        st.write(
            f"Partidas analisadas: {total}"
        )

    # ANÁLISE DE ERROS

    st.divider()

    st.subheader("Análise de erros")

    erros_gerais = Counter()
    erros_por_arquetipo = defaultdict(Counter)

    for partida in partidas:

        erros = partida.get("erros", [])

        arquetipo = partida.get(
            "arquetipo",
            "Não classificado"
        )

        erros_gerais.update(erros)
        erros_por_arquetipo[arquetipo].update(erros)

    if not erros_gerais:

        st.info("Ainda não existem erros registrados nas partidas.")

    else:

        st.write("**Erros mais frequentes no geral:**")

        for erro, quantidade in erros_gerais.most_common(5):
            st.write(f"- {erro}: {quantidade} ocorrência(s)")

        st.write("**Erros por arquétipo:**")

        for arquetipo, erros in erros_por_arquetipo.items():

            if erros:

                st.write(f"**{arquetipo}**")

                for erro, quantidade in erros.most_common(3):
                    st.write(f"- {erro}: {quantidade} ocorrência(s)")

        erro_principal, quantidade = erros_gerais.most_common(1)[0]

        st.warning(
            f"Seu erro mais frequente é: {erro_principal} "
            f"({quantidade} ocorrência(s))."
        )
