
import json
import unicodedata
from datetime import datetime
from collections import Counter, defaultdict

import streamlit as st
from supabase import create_client

ARQUETIPOS = [
    "Beatdown", "Cycle", "Control", "Siege",
    "Bridge Spam", "Bait", "Outro"
]

st.set_page_config(
    page_title="XBOW2",
    page_icon="🏹",
    layout="centered"
)


@st.cache_resource
def conectar_supabase():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )


def normalizar(texto):
    texto = str(texto).strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )


def carregar_partidas():
    resposta = (
        conectar_supabase()
        .table("partidas")
        .select("*")
        .order("id")
        .execute()
    )

    partidas = []

    for p in resposta.data or []:
        partidas.append({
            "data": p.get("data", ""),
            "deck_adversario": p.get(
                "deck", p.get("deck_adversario", "")
            ),
            "arquetipo": p.get("arquetipo", "Outro"),
            "resultado": p.get("resultado", ""),
            "erros": p.get("erros") or [],
            "observacoes": p.get("observacoes") or ""
        })

    return partidas


def salvar_partida(partida):
    registro = {
        "data": partida["data"],
        "deck": partida["deck_adversario"],
        "arquetipo": partida["arquetipo"],
        "resultado": partida["resultado"],
        "erros": partida["erros"],
        "observacoes": partida["observacoes"]
    }

    conectar_supabase().table("partidas").insert(
        registro
    ).execute()


def chave_partida(p):
    return json.dumps({
        "data": p.get("data", ""),
        "deck": p.get("deck_adversario", p.get("deck", "")),
        "arquetipo": p.get("arquetipo", "Outro"),
        "resultado": p.get("resultado", ""),
        "erros": sorted(p.get("erros") or []),
        "observacoes": p.get("observacoes", "")
    }, ensure_ascii=False, sort_keys=True)


def resultado_valido(partida, resultado):
    return normalizar(
        partida.get("resultado", "")
    ) == normalizar(resultado)


st.title("🏹 XBOW2")
st.caption("Sistema de análise e desempenho — X-Bow 3.0")

try:
    partidas = carregar_partidas()
except Exception as erro:
    st.error("Não foi possível conectar ao Supabase.")
    st.write("Verifique os Secrets e a configuração da tabela.")
    st.caption(f"Erro técnico: {type(erro).__name__}")
    st.stop()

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

# REGISTRAR PARTIDA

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

        erros = st.multiselect(
            "Erros identificados",
            [
                "Gasto excessivo de elixir",
                "Defesa ruim",
                "Ataque precipitado",
                "Ciclo ruim",
                "Posicionamento incorreto",
                "Gestão ruim do tempo"
            ]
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
                    "data": datetime.now().isoformat(
                        timespec="minutes"
                    ),
                    "deck_adversario": deck.strip(),
                    "arquetipo": arquetipo,
                    "resultado": resultado,
                    "erros": erros,
                    "observacoes": observacoes
                }

                try:
                    salvar_partida(partida)
                    st.success("Partida salva no Supabase!")
                    st.rerun()
                except Exception as erro:
                    st.error("Falha ao salvar a partida.")
                    st.caption(type(erro).__name__)

# HISTÓRICO

elif aba == "Histórico":

    st.header("Histórico de partidas")

    st.subheader("Importar backup antigo")

    arquivo_backup = st.file_uploader(
        "Selecione backup_xbow2.json",
        type=["json"]
    )

    if arquivo_backup is not None:

        if st.button("Importar partidas para o Supabase"):

            try:
                dados = json.loads(
                    arquivo_backup.getvalue().decode("utf-8-sig")
                )

                if not isinstance(dados, list):
                    st.error("O arquivo não contém uma lista de partidas.")
                else:
                    existentes = {
                        chave_partida(p) for p in partidas
                    }

                    novos = []

                    for p in dados:
                        if not isinstance(p, dict):
                            continue

                        normalizada = {
                            "data": p.get("data", ""),
                            "deck_adversario": p.get(
                                "deck_adversario",
                                p.get("deck", "")
                            ),
                            "arquetipo": p.get("arquetipo", "Outro"),
                            "resultado": p.get("resultado", ""),
                            "erros": p.get("erros") or [],
                            "observacoes": p.get("observacoes", "")
                        }

                        chave = chave_partida(normalizada)

                        if (
                            normalizada["deck_adversario"]
                            and chave not in existentes
                        ):
                            novos.append({
                                "data": normalizada["data"],
                                "deck": normalizada["deck_adversario"],
                                "arquetipo": normalizada["arquetipo"],
                                "resultado": normalizada["resultado"],
                                "erros": normalizada["erros"],
                                "observacoes": normalizada["observacoes"]
                            })

                            existentes.add(chave)

                    if novos:
                        conectar_supabase().table(
                            "partidas"
                        ).insert(novos).execute()

                    st.success(
                        f"{len(novos)} partida(s) importada(s)."
                    )
                    st.rerun()

            except Exception as erro:
                st.error("Não foi possível importar o backup.")
                st.caption(type(erro).__name__)

    st.divider()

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

        for i, p in enumerate(reversed(partidas), 1):

            deck = p.get("deck_adversario", "Desconhecido")

            with st.expander(
                f"Partida {len(partidas) - i + 1} — {deck}"
            ):
                st.write("Data:", p.get("data", ""))
                st.write("Deck:", deck)
                st.write("Arquétipo:", p.get("arquetipo", ""))
                st.write("Resultado:", p.get("resultado", ""))
                st.write(
                    "Erros:",
                    ", ".join(p.get("erros", [])) or "Nenhum"
                )
                st.write("Observações:", p.get("observacoes", ""))

# ESTATÍSTICAS

elif aba == "Estatísticas":

    st.header("Estatísticas gerais")

    vitorias = sum(
        resultado_valido(p, "vitória") for p in partidas
    )

    derrotas = sum(
        resultado_valido(p, "derrota") for p in partidas
    )

    total_validas = vitorias + derrotas

    taxa = (
        vitorias / total_validas * 100
        if total_validas else 0
    )

    a, b, c = st.columns(3)

    a.metric("Partidas", len(partidas))
    b.metric("Vitórias", vitorias)
    c.metric("Derrotas", derrotas)

    st.metric("Taxa de vitória", f"{taxa:.1f}%")

    st.subheader("Erros mais frequentes")

    contagem = Counter(
        erro
        for p in partidas
        for erro in p.get("erros", [])
    )

    if contagem:
        for erro, quantidade in contagem.most_common():
            st.write(f"- {erro}: {quantidade}")
    else:
        st.info("Nenhum erro registrado.")

# CONFRONTOS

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

    nomes = {}

    for p in partidas:

        nome = p.get("deck_adversario", "").strip()

        if not nome:
            continue

        chave = normalizar(nome)
        nomes.setdefault(chave, nome)

        d = confrontos[chave]
        d["partidas"] += 1

        if resultado_valido(p, "vitória"):
            d["vitorias"] += 1
        elif resultado_valido(p, "derrota"):
            d["derrotas"] += 1

        d["erros"].update(p.get("erros", []))

    if not confrontos:
        st.info("Registre partidas para visualizar os confrontos.")
    else:

        linhas = []

        for chave, d in confrontos.items():

            total = d["vitorias"] + d["derrotas"]

            taxa = d["vitorias"] / total * 100 if total else 0

            linhas.append({
                "Deck": nomes[chave],
                "Partidas": d["partidas"],
                "Vitórias": d["vitorias"],
                "Derrotas": d["derrotas"],
                "Taxa de vitória": f"{taxa:.1f}%"
            })

        linhas.sort(
            key=lambda x: x["Partidas"],
            reverse=True
        )

        st.dataframe(linhas, use_container_width=True)

        escolhido = st.selectbox(
            "Detalhar confronto",
            [nomes[k] for k in confrontos]
        )

        d = confrontos[normalizar(escolhido)]
        total = d["vitorias"] + d["derrotas"]
        taxa = d["vitorias"] / total * 100 if total else 0

        st.subheader(f"Contra {escolhido}")

        a, b, c = st.columns(3)
        a.metric("Partidas", d["partidas"])
        b.metric("Vitórias", d["vitorias"])
        c.metric("Taxa de vitória", f"{taxa:.1f}%")

        st.write("**Erros mais frequentes:**")

        for erro, quantidade in d["erros"].most_common():
            st.write(f"- {erro}: {quantidade}")

# ARQUÉTIPOS

elif aba == "Arquétipos":

    st.header("Análise por arquétipo")

    dados = defaultdict(
        lambda: {
            "partidas": 0,
            "vitorias": 0,
            "derrotas": 0,
            "erros": Counter()
        }
    )

    for p in partidas:

        nome = p.get("arquetipo", "Outro")
        d = dados[nome]

        d["partidas"] += 1

        if resultado_valido(p, "vitória"):
            d["vitorias"] += 1
        elif resultado_valido(p, "derrota"):
            d["derrotas"] += 1

        d["erros"].update(p.get("erros", []))

    if not dados:
        st.info("Registre partidas para analisar os arquétipos.")
    else:

        linhas = []

        for nome, d in dados.items():

            total = d["vitorias"] + d["derrotas"]
            taxa = d["vitorias"] / total * 100 if total else 0

            linhas.append({
                "Arquétipo": nome,
                "Partidas": d["partidas"],
                "Vitórias": d["vitorias"],
                "Derrotas": d["derrotas"],
                "Taxa de vitória": f"{taxa:.1f}%"
            })

        linhas.sort(
            key=lambda x: x["Partidas"],
            reverse=True
        )

        st.dataframe(linhas, use_container_width=True)

        escolhido = st.selectbox(
            "Detalhar arquétipo",
            list(dados.keys())
        )

        d = dados[escolhido]
        total = d["vitorias"] + d["derrotas"]
        taxa = d["vitorias"] / total * 100 if total else 0

        st.subheader(escolhido)

        a, b, c = st.columns(3)
        a.metric("Partidas", d["partidas"])
        b.metric("Vitórias", d["vitorias"])
        c.metric("Taxa de vitória", f"{taxa:.1f}%")

        st.write("**Erros mais frequentes:**")

        for erro, quantidade in d["erros"].most_common():
            st.write(f"- {erro}: {quantidade}")

    st.divider()
    st.subheader("Diagnóstico de dificuldade")

    validos = [
        (nome, d)
        for nome, d in dados.items()
        if d["vitorias"] + d["derrotas"] >= 3
    ]

    if not validos:
        st.info(
            "Registre pelo menos 3 partidas válidas contra "
            "um arquétipo para gerar o diagnóstico."
        )
    else:

        nome, d = min(
            validos,
            key=lambda item: item[1]["vitorias"] /
            (item[1]["vitorias"] + item[1]["derrotas"])
        )

        total = d["vitorias"] + d["derrotas"]
        taxa = d["vitorias"] / total * 100

        st.warning(
            f"Menor taxa de vitória: {nome} ({taxa:.1f}%)."
        )

    st.divider()
    st.subheader("Análise de erros")

    erros_gerais = Counter()
    erros_por_arquetipo = defaultdict(Counter)

    for p in partidas:
        erros = p.get("erros", [])
        nome = p.get("arquetipo", "Outro")

        erros_gerais.update(erros)
        erros_por_arquetipo[nome].update(erros)

    if not erros_gerais:
        st.info("Ainda não existem erros registrados.")
    else:

        st.write("**Erros mais frequentes no geral:**")

        for erro, quantidade in erros_gerais.most_common(5):
            st.write(f"- {erro}: {quantidade}")

        st.write("**Erros por arquétipo:**")

        for nome, erros in erros_por_arquetipo.items():
            if erros:
                st.write(f"**{nome}**")
                for erro, quantidade in erros.most_common(3):
                    st.write(f"- {erro}: {quantidade}")
