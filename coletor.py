
import argparse
import glob
import json
import os
import re
from datetime import datetime
import pymupdf
import pytesseract
from PIL import Image
import io

def processar_pdf(caminho, municipio):
    nome = os.path.basename(caminho)
    m = re.search(r'(\d+)_(\d{4}-\d{2}-\d{2})', nome)
    if not m:
        raise ValueError(f"Nome fora do padrão: {nome}")

    numero, data = m.groups()
    doc = pymupdf.open(caminho)
    paginas = []

    for pagina in doc:
        texto = pagina.get_text("text").strip()
        if len(texto) < 80:
            pix = pagina.get_pixmap(matrix=pymupdf.Matrix(1,1),
                                    colorspace=pymupdf.csGRAY)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            try:
                texto = pytesseract.image_to_string(
                    img, lang="por", config="--psm 6", timeout=60
                ).strip()
            except Exception:
                texto = ""
        paginas.append(texto)

    doc.close()
    texto = "\n".join(paginas).strip()
    if len(texto) < 100:
        raise ValueError("Texto insuficiente")

    if municipio.lower() == "macapá":
        dt = datetime.strptime(data, "%Y-%m-%d")
        url = (
            "https://macapa.ap.gov.br/portal/wp-content/uploads/"
            f"{dt:%Y/%m}/Diario-Oficial-{numero}-{dt:%d.%m.%Y}.pdf"
        )
    else:
        url = ""

    return {
        "municipio": municipio,
        "date": data,
        "edition_number": numero,
        "type": "normal",
        "url": url,
        "text": texto,
        "collected_at": datetime.now().astimezone().isoformat()
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--municipio", required=True)
    p.add_argument("--pdf-dir", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--inicio", required=True)
    p.add_argument("--fim", required=True)
    args = p.parse_args()

    existentes = {}
    if os.path.exists(args.output):
        with open(args.output, encoding="utf-8") as f:
            for linha in f:
                if linha.strip():
                    r = json.loads(linha)
                    existentes[str(r["edition_number"])] = r

    arquivos = glob.glob(os.path.join(args.pdf_dir, "*.pdf"))
    erros = []

    with open(args.output, "a", encoding="utf-8") as out:
        for arquivo in sorted(arquivos):
            m = re.search(r'(\d+)_(\d{4}-\d{2}-\d{2})',
                          os.path.basename(arquivo))
            if not m:
                continue
            numero, data = m.groups()
            if not args.inicio <= data <= args.fim:
                continue
            if numero in existentes:
                continue
            try:
                registro = processar_pdf(arquivo, args.municipio)
                out.write(json.dumps(registro, ensure_ascii=False) + "\n")
                out.flush()
                print("Coletada edição", numero, data)
            except Exception as e:
                erros.append(f"{arquivo}: {e}")
                print("ERRO:", arquivo, e)

    print("Falhas:", len(erros))
    for erro in erros:
        print(erro)

if __name__ == "__main__":
    main()
