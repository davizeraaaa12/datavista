from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="DataVista",
    layout="wide"
)


def criar_dados_exemplo():
    return pd.DataFrame({
        "data": [
            "2026-01-01",
            "2026-02-01",
            "2026-03-01",
            "2026-04-01",
            "2026-05-01",
            "2026-06-01",
            "2026-07-01",
            "2026-08-01"
        ],

        "regiao": [
            "Sul",
            "Sudeste",
            "Nordeste",
            "Sul",
            "Sudeste",
            "Nordeste",
            "Sul",
            "Sudeste"
        ],

        "receita": [
            2500,
            4200,
            3100,
            3800,
            5100,
            2900,
            4300,
            5800
        ],

        "pedidos": [
            12,
            20,
            15,
            18,
            25,
            14,
            21,
            28
        ]
    })


def carregar_csv(arquivo):
    conteudo = arquivo.getvalue()

    if len(conteudo) > 5 * 1024 * 1024:
        raise ValueError(
            "O arquivo deve ter até 5 MB."
        )

    return pd.read_csv(
        BytesIO(conteudo),
        sep=None,
        engine="python",
        encoding="utf-8-sig"
    )


def identificar_numericas(dados):
    return [
        coluna
        for coluna in dados.columns
        if pd.api.types.is_numeric_dtype(
            dados[coluna]
        )
    ]


def filtrar_dados(dados):
    categorias = [
        coluna
        for coluna in dados.columns
        if not pd.api.types.is_numeric_dtype(
            dados[coluna]
        )
    ]

    if not categorias:
        return dados

    coluna = st.selectbox(
        "Coluna para filtrar",
        categorias
    )

    valores = sorted(
        dados[coluna]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    if len(valores) > 200:
        st.info(
            "Essa coluna possui muitos valores distintos."
        )

        return dados

    selecionados = st.multiselect(
        "Valores",
        valores
    )

    if selecionados:
        return dados[
            dados[coluna]
            .astype(str)
            .isin(selecionados)
        ]

    return dados


def mostrar_indicadores(
    dados,
    metrica
):
    valores = dados[metrica].dropna()

    a, b, c = st.columns(3)

    a.metric(
        "Registros",
        len(valores)
    )

    b.metric(
        "Soma",
        f"{valores.sum():,.2f}"
    )

    c.metric(
        "Média",
        f"{valores.mean():,.2f}"
    )


def grafico_barras(
    dados,
    metrica
):
    categorias = [
        coluna
        for coluna in dados.columns
        if not pd.api.types.is_numeric_dtype(
            dados[coluna]
        )
    ]

    if not categorias:
        st.info(
            "O CSV precisa de uma coluna categórica."
        )

        return

    grupo = st.selectbox(
        "Agrupar por",
        categorias
    )

    agrupado = dados.groupby(
        grupo,
        as_index=False,
        dropna=False
    )[metrica].sum()

    figura = px.bar(
        agrupado,
        x=grupo,
        y=metrica,
        title="Total por categoria"
    )

    st.plotly_chart(
        figura,
        use_container_width=True
    )


def grafico_temporal(
    dados,
    metrica
):
    colunas = [
        coluna
        for coluna in dados.columns
        if not pd.api.types.is_numeric_dtype(
            dados[coluna]
        )
    ]

    if not colunas:
        st.info(
            "Nenhuma coluna de data disponível."
        )

        return

    coluna_data = st.selectbox(
        "Coluna de data",
        colunas
    )

    serie = dados.copy()

    serie["dia"] = pd.to_datetime(
        serie[coluna_data],
        errors="coerce",
        format="mixed"
    )

    serie = serie.dropna(
        subset=["dia"]
    )

    if serie.empty:
        st.warning(
            "Não encontrei datas válidas."
        )

        return

    serie["dia"] = serie["dia"].dt.date

    agrupada = serie.groupby(
        "dia",
        as_index=False
    )[metrica].sum()

    figura = px.line(
        agrupada,
        x="dia",
        y=metrica,
        title="Evolução diária"
    )

    st.plotly_chart(
        figura,
        use_container_width=True
    )


def main():
    st.title("DataVista")

    st.caption(
        "Análise de dados com gráficos interativos."
    )

    arquivo = st.sidebar.file_uploader(
        "Enviar arquivo CSV",
        type=["csv"]
    )

    try:
        if arquivo is None:
            dados = criar_dados_exemplo()

            st.info(
                "Exibindo dados fictícios."
            )

        else:
            dados = carregar_csv(
                arquivo
            )

    except (
        ValueError,
        UnicodeError,
        pd.errors.ParserError
    ) as erro:
        st.error(str(erro))
        return

    if dados.empty:
        st.warning("CSV vazio.")
        return

    numericas = identificar_numericas(
        dados
    )

    if not numericas:
        st.warning(
            "Inclua uma coluna numérica."
        )
        return

    metrica = st.selectbox(
        "Métrica",
        numericas
    )

    filtrados = filtrar_dados(
        dados
    )

    if filtrados.empty:
        st.warning(
            "Nenhum registro encontrado."
        )
        return

    mostrar_indicadores(
        filtrados,
        metrica
    )

    tipo = st.radio(
        "Tipo de gráfico",
        [
            "Barras",
            "Distribuição",
            "Série temporal"
        ],
        horizontal=True
    )

    if tipo == "Barras":
        grafico_barras(
            filtrados,
            metrica
        )

    elif tipo == "Distribuição":
        figura = px.histogram(
            filtrados,
            x=metrica
        )

        st.plotly_chart(
            figura,
            use_container_width=True
        )

    else:
        grafico_temporal(
            filtrados,
            metrica
        )

    st.subheader(
        "Dados filtrados"
    )

    st.dataframe(
        filtrados,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Baixar dados filtrados",
        filtrados.to_csv(
            index=False
        ).encode("utf-8-sig"),
        file_name="dados-filtrados.csv",
        mime="text/csv"
    )


if __name__ == "__main__":
    main()