# Desafio técnico — Coleta de Diários Oficiais

Projeto de coleta e extração de textos dos Diários Oficiais de Macapá (AP) e Fortaleza (CE), considerando o intervalo de 29/09/2026 a 27/11/2026.

## Resultados obtidos

Foram gerados 6 registros completos:
- Macapá: 5 edições, com 278.708 caracteres extraídos.
- Fortaleza: 1 edição, com 97.512 caracteres extraídos.

Os registros estão em arquivos JSONL, com município, data, número da edição, tipo, URL de origem, texto extraído e data/hora da coleta.

**Atenção:** os resultados representam uma coleta parcial, não a cobertura integral do intervalo solicitado.

## Estrutura

- `scripts/coletor.py`: extrai texto de PDFs locais, com OCR para páginas digitalizadas e retomada de edições já processadas.
- `scripts/verificar_dados.py`: verifica campos obrigatórios, datas, URLs, registros duplicados, textos insuficientes e, quando fornecida uma lista de referência, edições ausentes.
- `dados/macapa.jsonl`: registros de Macapá.
- `dados/fortaleza.jsonl`: registros de Fortaleza.
- `dados/fortaleza_erros.json`: registro auxiliar das tentativas sem recuperação integral.

## Execução

Instale as dependências:

```bash
pip install -r requirements.txt
```

O OCR em português requer Tesseract e o pacote de idioma `por`.

Exemplo de extração a partir de PDFs locais:

```bash
python scripts/coletor.py --municipio Macapá --pdf-dir ./pdfs --output dados/macapa.jsonl --inicio 2026-09-29 --fim 2026-11-27
```

Validação:

```bash
python scripts/verificar_dados.py dados/macapa.jsonl dados/fortaleza.jsonl
```

Para verificar a cobertura contra uma lista de edições esperadas, forneça um CSV com as colunas `municipio,edition_number`:

```bash
python scripts/verificar_dados.py dados/macapa.jsonl dados/fortaleza.jsonl --esperadas edicoes_esperadas.csv
```

## Fontes e limitações

**Macapá:** portal oficial da Prefeitura Municipal de Macapá. Foram processadas cinco edições: 5385, 5386, 5388, 5391 e 5416. Os PDFs foram preservados localmente durante a coleta.

**Fortaleza:** o portal oficial do Diário Oficial apresentou respostas de acesso negado durante a execução. Foi recuperada integralmente a edição 18428, de 29/10/2026, a partir de arquivo hospedado no domínio da SEFIN. Outras edições foram identificadas em índice de terceiros, mas não foi possível recuperar seus textos integrais. O endpoint alternativo testado retornou erro 404.

O coletor processa PDFs disponíveis localmente; não realiza descoberta automática de todas as edições nos portais. A quantidade de registros obtidos não permite afirmar cobertura integral dos 60 dias. Não foram criados textos fictícios para preencher lacunas.

## Qualidade e fragilidades

Páginas digitalizadas dependem de OCR, sujeito a erros de reconhecimento. O verificador identifica problemas estruturais e pode comparar os registros com uma lista externa de edições esperadas. A validação automática não substitui a revisão humana da legibilidade e da fidelidade do texto.

## Uso de inteligência artificial

Ferramentas de IA foram utilizadas como apoio à implementação, depuração e documentação. A coleta e extração foram executadas por scripts Python, requests, PyMuPDF e Tesseract.

## Auditoria de integridade textual — Fortaleza

A edição 18428, publicada em 29/10/2026, foi auditada a partir do PDF original de 16 páginas.

Resultados:
- 16 páginas processadas;
- nenhuma página com extração inferior ao limite de 80 caracteres;
- correspondência integral entre o texto do PDF e o JSONL após normalização Unicode e de espaços;
- auditoria aprovada, sem erros.

A comparação normalizada desconsidera diferenças de formatação, como espaços e quebras de linha. Por isso, os hashes dos textos brutos podem ser diferentes mesmo quando a comparação normalizada é aprovada.

Para reproduzir a auditoria, disponibilize o PDF original e execute:

```bash
python scripts/auditar_integridade.py --pdf ./fortaleza_teste.pdf --jsonl dados/fortaleza.jsonl --edicao 18428
```

O script gera `relatorio_integridade_fortaleza.json` e retorna código de saída diferente de zero se encontrar divergências ou páginas suspeitas.

**Limitação de cobertura:** a auditoria comprova a integridade textual da edição 18428, não a coleta de todas as edições de Fortaleza no intervalo de 29/09/2026 a 27/11/2026. A base entregue permanece parcial quanto à cobertura temporal.
