"""
NOTA/DISCLAIMER:

Eu estou seguindo tentando executar tudo seguindo os PDFs e usando as bibliotecas e W3 School. Porém, como são duas bases de dados muito grandes que precisam
ser tratadas e eu não quero perder tempo demais, usei a IA para ajudar a tratar os dados, para não ter problemas demais.

Eu fui lendo junto com a IA e tentando entender oque estava sendo construído, principalemente com a apresentação de duas novas bibliotecas
que eu não conhecia: sqlite3 e o unicodedata.
"""

import sqlite3
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd


def encontrar_base_dir() -> Path:
    """Encontra a pasta 'projeto' mesmo que o script seja executado de outra subpasta."""
    atual = Path(__file__).resolve().parent
    for p in [atual, *atual.parents]:
        if (p / "dados_brutos").exists() and (p / "BD_projeto.sql").exists():
            return p
    if atual.name == "dados_tratados":
        return atual.parent
    return atual


BASE_DIR = encontrar_base_dir()
BRUTOS = BASE_DIR / "dados_brutos"
TRATADOS = BASE_DIR / "dados_tratados"
TRATADOS.mkdir(parents=True, exist_ok=True)


def normalizar_nome_coluna(col: str) -> str:
    """Remove acentos, espaços e deixa minúsculo para comparar nomes de coluna."""
    col = str(col).strip().lower()
    col = unicodedata.normalize("NFKD", col)
    col = "".join(c for c in col if not unicodedata.combining(c))
    col = col.replace("ç", "c").replace(" ", "_").replace("-", "_")
    return col


def ler_csv_flexivel(caminho: Path) -> pd.DataFrame:
    """Tenta ler CSV em UTF-8 e, se falhar, em latin-1."""
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return pd.read_csv(caminho, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"Não foi possível ler o encoding de {caminho}")


# ===========================================================================
# PARTE 1 - DATARIO
# ===========================================================================
def tratar_datarario() -> pd.DataFrame:
    print("\n=== 1) Lendo DataRio.csv ===")
    caminho = BRUTOS / "DataRio.csv"
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

    df = ler_csv_flexivel(caminho)
    df.columns = [normalizar_nome_coluna(c) for c in df.columns]
    print("Colunas encontradas:", list(df.columns))

    # Converter data: "2017/01/01 03:00:00+00" -> UTC sem fuso -> menos 3h
    s_data = df["data"].astype(str).str.strip()
    s_sem_fuso = s_data.str.replace(r"(\+00(:00)?|Z)$", "", regex=True).str.strip()

    t = pd.to_datetime(s_sem_fuso, format="%Y/%m/%d %H:%M:%S", errors="coerce")

    faltantes = t.isna() & s_data.notna() & (s_data.str.lower() != "nan")
    if faltantes.any():
        t_alt = pd.to_datetime(s_data[faltantes], errors="coerce", utc=True).dt.tz_localize(None)
        t.loc[faltantes] = t_alt

    df["dia"] = (t - pd.Timedelta(hours=3)).dt.date

    # Limpar estação
    df["estacao"] = df["estacao"].astype(str).str.strip().str.upper()
    df = df[df["estacao"].str.len() == 2]

    antes = len(df)
    df = df.dropna(subset=["dia", "estacao"])
    print(f"Removidas {antes - len(df)} linhas sem data ou sem estação.")

    for col in ("objectid", "iqar", "codnum"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
        else:
            df[col] = pd.NA

    estacoes = (
        df.groupby("estacao", as_index=False)
        .agg(
            estacao_nome=("estacao_nome", lambda x: x.dropna().iloc[0] if x.notna().any() else None),
            codnum=("codnum", lambda x: x.dropna().iloc[0] if x.notna().any() else pd.NA),
        )
        .sort_values("estacao")
    )

    poluentes = df[["objectid", "dia", "estacao", "poluente", "classificacao", "iqar"]].copy()

    estacoes.to_csv(TRATADOS / "estacoes.csv", index=False)
    poluentes.to_csv(TRATADOS / "poluentes_limpo.csv", index=False)

    print(f"estacoes.csv: {len(estacoes)} linhas")
    print(f"poluentes_limpo.csv: {len(poluentes)} linhas")
    print(f"Período poluentes: {poluentes['dia'].min()} a {poluentes['dia'].max()}")

    return poluentes


# ===========================================================================
# PARTE 2 - INMET DAILY GPKG
# ===========================================================================
def extrair_gpkg() -> Path:
    zip_path = BRUTOS / "inmet_daily.zip"
    gpkg_path = BRUTOS / "inmet_daily.gpkg"

    if gpkg_path.exists():
        print(f"\nGPKG já existe: {gpkg_path}")
        return gpkg_path

    if not zip_path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {zip_path}")

    print(f"\nExtraindo {zip_path.name}...")
    with zipfile.ZipFile(zip_path) as z:
        membros = [m for m in z.namelist() if m.lower().endswith(".gpkg")]
        if not membros:
            raise FileNotFoundError("Nenhum .gpkg encontrado dentro do zip.")
        membro = membros[0]
        print(f"Extraindo {membro} -> {gpkg_path}")
        with z.open(membro) as src, open(gpkg_path, "wb") as dst:
            dst.write(src.read())

    return gpkg_path


def detectar_coluna(cols: list[str], candidatos: list[str]) -> str | None:
    """Encontra a primeira coluna cujo nome normalizado contém algum candidato."""
    norm = {normalizar_nome_coluna(c): c for c in cols}
    for cand in candidatos:
        cand_norm = normalizar_nome_coluna(cand)
        if cand_norm in norm:
            return norm[cand_norm]
    for cand in candidatos:
        cand_norm = normalizar_nome_coluna(cand)
        for n, original in norm.items():
            if cand_norm in n:
                return original
    return None


def tratar_inmet(poluentes: pd.DataFrame) -> pd.DataFrame:
    print("\n=== 2) Processando INMET (inmet_daily.gpkg) ===")
    gpkg_path = extrair_gpkg()

    conn = sqlite3.connect(str(gpkg_path))

    # Lê sites
    sites = pd.read_sql("SELECT * FROM sites", conn)
    print("Colunas de sites:", list(sites.columns))

    # Usa todas as estações do estado do RJ (state_alias == 'RJ')
    if "state_alias" not in sites.columns:
        conn.close()
        raise RuntimeError("A tabela sites não tem a coluna state_alias.")

    sites["_state_upper"] = sites["state_alias"].astype(str).str.upper().str.strip()
    rj_sites = sites[sites["_state_upper"] == "RJ"].copy()

    if rj_sites.empty:
        conn.close()
        raise RuntimeError("Nenhuma estação com state_alias = 'RJ' no catálogo.")

    # Tenta refinar pelo label, se existir e tiver nome do Rio
    rio_sites = pd.DataFrame()
    if "label" in rj_sites.columns:
        labels = rj_sites["label"].astype(str).str.upper()
        mask = labels.str.contains(
            "RIO DE JANEIRO|COPACABANA|MARAMBAIA|VILA MILITAR|JACAREPAGUA", na=False
        )
        rio_sites = rj_sites[mask].copy()

    if rio_sites.empty:
        print("\nAviso: não foi possível refinar pelo label. Usando todas as estações do RJ.")
        rio_sites = rj_sites.copy()

    print("\nEstações usadas para a climatologia:")
    cols_show = [c for c in ["id", "name", "label", "cd_station", "state_alias"] if c in rio_sites.columns]
    print(rio_sites[cols_show].to_string(index=False))

    rio_ids = rio_sites["id"].tolist()

    # Lê records filtrando por site_id
    # Descobre as colunas da tabela records
    info_rec = pd.read_sql('PRAGMA table_info("records")', conn)
    cols_rec = info_rec["name"].tolist()
    print("\nColunas de records:", cols_rec)

    col_est = detectar_coluna(cols_rec, ["site_id", "station_id", "cd_station", "id_site", "station", "estacao"])
    col_data = detectar_coluna(cols_rec, ["datetime", "date", "time", "timestamp", "dia"])
    col_ppt = detectar_coluna(cols_rec, ["ppt_daily_inmet", "ppt", "precip", "chuva", "rain"])
    col_tmax = detectar_coluna(cols_rec, ["tas_max_daily_inmet", "tas_max", "temp_max", "tmax"])
    col_tmin = detectar_coluna(cols_rec, ["tas_min_daily_inmet", "tas_min", "temp_min", "tmin"])
    col_tmean = detectar_coluna(cols_rec, ["tas_mean_daily_inmet", "tas_mean", "temp_mean", "tmean", "temp_media"])

    if not all([col_est, col_data, col_ppt, col_tmax, col_tmin, col_tmean]):
        conn.close()
        raise RuntimeError(
            f"Não encontrei todas as colunas necessárias em records. Colunas: {cols_rec}"
        )

    placeholders = ",".join("?" for _ in rio_ids)
    sql = f'''
        SELECT "{col_est}" AS estacao_inmet,
               "{col_data}" AS dt_raw,
               "{col_ppt}" AS chuva_mm,
               "{col_tmax}" AS temp_max,
               "{col_tmin}" AS temp_min,
               "{col_tmean}" AS temp_media
        FROM "records"
        WHERE "{col_est}" IN ({placeholders})
    '''
    obs = pd.read_sql(sql, conn, params=rio_ids)
    conn.close()

    if obs.empty:
        raise RuntimeError("A consulta a records retornou 0 linhas.")

    for c in ("chuva_mm", "temp_max", "temp_min", "temp_media"):
        obs[c] = pd.to_numeric(obs[c], errors="coerce")

    # Ajuste de escala (alguns datasets vêm *10)
    for c in ("temp_max", "temp_min", "temp_media"):
        if obs[c].dropna().abs().median() > 80:
            print(f"Escala detectada *10 em {c}; dividindo por 10.")
            obs[c] = obs[c] / 10.0

    if obs["chuva_mm"].dropna().quantile(0.99) > 500:
        print("Escala detectada *10 em chuva_mm; dividindo por 10.")
        obs["chuva_mm"] = obs["chuva_mm"] / 10.0

    # Data: UTC -> dia local (se não for meia-noite, subtrai 3h)
    dt_raw = obs["dt_raw"]
    if pd.api.types.is_numeric_dtype(dt_raw):
        med = dt_raw.dropna().abs().median()
        unit = "ms" if med > 1e11 else "s"
        dt_utc = pd.to_datetime(dt_raw, unit=unit, utc=True, errors="coerce")
    else:
        dt_utc = pd.to_datetime(dt_raw, utc=True, errors="coerce")

    dt_sem_tz = dt_utc.dt.tz_localize(None)
    so_data = (
        (dt_sem_tz.dt.hour == 0)
        & (dt_sem_tz.dt.minute == 0)
        & (dt_sem_tz.dt.second == 0)
    )
    dia_local = dt_sem_tz.copy()
    dia_local.loc[~so_data] = dt_sem_tz.loc[~so_data] - pd.Timedelta(hours=3)
    obs["dia"] = dia_local.dt.date
    obs = obs.dropna(subset=["dia"])

    # Filtra período dos poluentes
    if not poluentes.empty:
        min_dia = poluentes["dia"].min()
        max_dia = poluentes["dia"].max()
    else:
        min_dia = pd.Timestamp("2017-01-01").date()
        max_dia = pd.Timestamp("2024-12-31").date()

    obs = obs[(obs["dia"] >= min_dia) & (obs["dia"] <= max_dia)]

    # Agrega por dia (média das estações disponíveis)
    clima = (
        obs.groupby("dia")
        .agg(
            chuva_mm=("chuva_mm", "mean"),
            temp_max=("temp_max", "mean"),
            temp_min=("temp_min", "mean"),
            temp_media=("temp_media", "mean"),
            n_estacoes=("estacao_inmet", "nunique"),
        )
        .reset_index()
        .sort_values("dia")
    )

    for c in ("chuva_mm", "temp_max", "temp_min", "temp_media"):
        clima[c] = clima[c].round(1)

    clima.to_csv(TRATADOS / "clima_diario.csv", index=False)
    print(f"\nclima_diario.csv: {len(clima)} linhas")
    print(f"Período clima: {clima['dia'].min()} a {clima['dia'].max()}")
    print(clima.head().to_string(index=False))

    return clima


def main():
    poluentes = tratar_datarario()
    tratar_inmet(poluentes)
    print("\n=== Concluído ===")
    print("Arquivos gerados em:", TRATADOS)
    print(" - estacoes.csv")
    print(" - poluentes_limpo.csv")
    print(" - clima_diario.csv")


if __name__ == "__main__":
    main()