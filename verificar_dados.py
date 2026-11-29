import argparse
import csv
import json
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

CAMPOS = [
    "municipio", "date", "edition_number",
    "type", "url", "text", "collected_at"
]

def validar(arquivo):
    erros = []
    registros = []
    vistos = set()

    caminho = Path(arquivo)
    if not caminho.exists():
        return [f"Arquivo não encontrado: {arquivo}"], []

    with caminho.open(encoding="utf-8") as f:
        for n, linha in enumerate(f, 1):
            if not linha.strip():
                erros.append(f"Linha {n}: linha vazia")
                continue
            try:
                r = json.loads(linha)
            except Exception as e:
                erros.append(f"Linha {n}: JSON inválido: {e}")
                continue

            if not isinstance(r, dict):
                erros.append(f"Linha {n}: registro não é um objeto JSON")
                continue

            registros.append(r)

            for campo in CAMPOS:
                if campo not in r or r[campo] is None or str(r[campo]).strip() == "":
                    erros.append(f"Linha {n}: campo ausente/vazio: {campo}")

            try:
                date.fromisoformat(str(r.get("date", "")))
            except ValueError:
                erros.append(f"Linha {n}: data inválida: {r.get('date')}")

            url = str(r.get("url", "")).strip()
            if url and urlparse(url).scheme not in ("http", "https"):
                erros.append(f"Linha {n}: URL inválida: {url}")

            texto = r.get("text", "")
            if not isinstance(texto, str) or len(texto.strip()) < 100:
                erros.append(f"Linha {n}: texto vazio ou insuficiente")

            coleta = str(r.get("collected_at", ""))
            try:
                dt = datetime.fromisoformat(coleta.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    erros.append(f"Linha {n}: collected_at sem fuso horário")
            except ValueError:
                erros.append(f"Linha {n}: collected_at inválido: {coleta}")

            chave = (
                str(r.get("municipio", "")).strip().lower(),
                str(r.get("edition_number", "")).strip()
            )
            if chave in vistos:
                erros.append(f"Linha {n}: edição duplicada: {chave}")
            vistos.add(chave)

    if not registros:
        erros.append("Arquivo sem registros válidos")

    return erros, registros


def carregar_esperadas(arquivo):
    esperadas = set()
    with open(arquivo, encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f)
        if not {"municipio", "edition_number"}.issubset(leitor.fieldnames or []):
            raise ValueError("CSV esperado deve conter municipio,edition_number")
        for linha in leitor:
            esperadas.add((
                linha["municipio"].strip().lower(),
                linha["edition_number"].strip()
            ))
    return esperadas


def main():
    parser = argparse.ArgumentParser(
        description="Valida registros JSONL de Diários Oficiais."
    )
    parser.add_argument("arquivos", nargs="+")
    parser.add_argument(
        "--esperadas",
        help="CSV opcional com colunas municipio,edition_number"
    )
    args = parser.parse_args()

    todos_erros = []
    encontrados = set()
    total = 0

    for arquivo in args.arquivos:
        erros, registros = validar(arquivo)
        total += len(registros)
        encontrados.update(
            (
                str(r.get("municipio", "")).strip().lower(),
                str(r.get("edition_number", "")).strip()
            )
            for r in registros
        )

        print(f"\nArquivo: {arquivo}")
        print(f"Registros válidos em estrutura: {len(registros)}")
        if registros:
            datas = sorted(str(r.get("date", "")) for r in registros)
            print(f"Período observado: {datas[0]} a {datas[-1]}")
        print(f"Erros: {len(erros)}")
        for erro in erros:
            print("-", erro)
        todos_erros.extend(erros)

    if args.esperadas:
        try:
            esperadas = carregar_esperadas(args.esperadas)
            faltantes = esperadas - encontrados
            print(f"\nEdições esperadas: {len(esperadas)}")
            print(f"Edições encontradas: {len(encontrados)}")
            print(f"Edições ausentes: {len(faltantes)}")
            for municipio, numero in sorted(faltantes):
                print(f"- Ausente: {municipio} — edição {numero}")
            if faltantes:
                todos_erros.append(
                    f"Cobertura incompleta: {len(faltantes)} edição(ões) ausente(s)"
                )
        except Exception as e:
            todos_erros.append(f"Falha ao ler lista de edições esperadas: {e}")

    print("\nTOTAL DE REGISTROS:", total)
    if todos_erros:
        print("VALIDAÇÃO REPROVADA")
        sys.exit(1)

    print("VALIDAÇÃO ESTRUTURAL APROVADA")
    print("A aprovação estrutural não significa cobertura integral do período.")


if __name__ == "__main__":
    main()
