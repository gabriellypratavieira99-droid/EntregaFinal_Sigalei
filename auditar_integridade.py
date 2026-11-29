
import argparse
import json
import re
import sys
import unicodedata
import hashlib
from pathlib import Path
import pymupdf

def normalizar(texto):
    texto = unicodedata.normalize("NFKC", texto)
    texto = texto.replace("\u00ad", "")
    return re.sub(r"\s+", " ", texto).strip()

def sha256_texto(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()

def auditar(pdf_path, jsonl_path, edicao):
    doc = pymupdf.open(pdf_path)
    paginas = [p.get_text("text").strip() for p in doc]
    doc.close()

    texto_pdf = "\n".join(paginas).strip()

    registros = []
    with open(jsonl_path, encoding="utf-8") as f:
        for linha in f:
            if linha.strip():
                registros.append(json.loads(linha))

    encontrados = [
        r for r in registros
        if str(r["edition_number"]) == str(edicao)
    ]

    erros = []
    if len(encontrados) != 1:
        erros.append(
            f"Esperado 1 registro da edição {edicao}; encontrados {len(encontrados)}"
        )
        registro = None
    else:
        registro = encontrados[0]

    paginas_suspeitas = [
        i + 1 for i, texto in enumerate(paginas)
        if len(texto) < 80
    ]

    if paginas_suspeitas:
        erros.append(f"Páginas com pouco texto: {paginas_suspeitas}")

    resultado = {
        "pdf": str(pdf_path),
        "jsonl": str(jsonl_path),
        "edicao": str(edicao),
        "total_paginas": len(paginas),
        "caracteres_pdf": len(texto_pdf),
        "paginas_suspeitas": paginas_suspeitas,
        "sha256_pdf_texto": sha256_texto(texto_pdf),
        "correspondencia_integral": False
    }

    if registro:
        texto_json = registro["text"]
        correspondencia = (
            normalizar(texto_pdf) == normalizar(texto_json)
        )
        resultado.update({
            "caracteres_jsonl": len(texto_json),
            "sha256_jsonl_texto": sha256_texto(texto_json),
            "correspondencia_integral": correspondencia
        })

        if not correspondencia:
            erros.append("Texto do PDF difere do texto armazenado no JSONL")

    resultado["erros"] = erros
    resultado["aprovado"] = len(erros) == 0

    print(json.dumps(resultado, ensure_ascii=False, indent=2))

    relatorio = Path("relatorio_integridade_fortaleza.json")
    relatorio.write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    print("\nRelatório salvo em:", relatorio.resolve())

    if erros:
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--jsonl", required=True)
    parser.add_argument("--edicao", required=True)
    args = parser.parse_args()

    auditar(args.pdf, args.jsonl, args.edicao)
