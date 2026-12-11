# Componentes de terceiros

O Markinho — Conversor Markdown é distribuído em três edições. Todos os componentes incluídos têm licenças
que **permitem uso e venda comercial**. Esta lista atende às exigências de atribuição
dessas licenças. Os **textos completos** das licenças acompanham o programa: na pasta
`licenses/` da instalação (textos gerais MIT, BSD-3-Clause, Apache-2.0, LGPL-3.0, GPL-3.0,
CDLA-Permissive-2.0) e em `licenses/third_party/`, com o arquivo de licença de cada biblioteca
incluída. Também podem ser lidos no programa, em **Ajuda > Licenças de terceiros**.

O Markinho é um projeto independente: não é afiliado, patrocinado nem endossado pelos projetos e
empresas citados, cujos nomes e marcas pertencem aos respectivos donos. Projetos que apenas
inspiraram ideias (markitdown, Marker, PyMuPDF4LLM, Unstructured, file2markdown) estão em
**Ajuda > Créditos**; nenhum código deles foi copiado.

## Todas as edições (PADRÃO e COMPLETA)

| Componente | Licença | Observação |
|---|---|---|
| Python | PSF License | https://docs.python.org/3/license.html |
| Fonte Raleway (letras “MD” do ícone) | SIL Open Font License 1.1 | https://github.com/impallari/Raleway — as letras foram convertidas em desenho no ícone; a fonte em si não é distribuída. Texto da licença em `licenses/Raleway-OFL-1.1.txt` |
| Fontes Atkinson Hyperlegible, OpenDyslexic e JetBrains Mono | SIL Open Font License 1.1 | Fontes opcionais da janela (Aparência e acessibilidade), distribuídas **sem alteração** em `markinho/resources/fonts/`, cada uma com o seu texto de licença; usadas só pelo Markinho (nada é instalado no sistema). A OFL permite incluir e vender junto com programas; só não permite vender a fonte sozinha, e o nome reservado “OpenDyslexic” obriga a trocar o nome se a fonte for modificada (não modificamos). Autores: Braille Institute of America (https://github.com/googlefonts/atkinson-hyperlegible), Abbie Gonzalez (https://github.com/antijingoist/opendyslexic), The JetBrains Mono Project Authors (https://github.com/JetBrains/JetBrainsMono). Textos em `licenses/AtkinsonHyperlegible-OFL-1.1.txt`, `licenses/OpenDyslexic-OFL-1.1.txt`, `licenses/JetBrainsMono-OFL-1.1.txt` |
| Ícones Lucide | ISC (alguns derivados do Feather: MIT) | https://lucide.dev — só os ícones usados pela janela, sem alteração, em `markinho/resources/icons/` (com o LICENSE). Texto da licença em `licenses/Lucide-ISC.txt` |
| Qt 6 / PySide6 / Shiboken6 | **LGPL-3.0** | Usado por ligação dinâmica: as bibliotecas do Qt ficam como arquivos separados na pasta do programa e podem ser substituídas pelo usuário. Código-fonte: https://code.qt.io |
| pypdf | BSD-3-Clause | https://github.com/py-pdf/pypdf |
| pdfplumber, pdfminer.six | MIT | https://github.com/jsvine/pdfplumber |
| pypdfium2 / PDFium | Apache-2.0 / BSD-3-Clause | https://github.com/pypdfium2-team/pypdfium2 |
| python-docx, python-pptx | MIT | https://github.com/python-openxml |
| openpyxl | MIT | https://openpyxl.readthedocs.io |
| xlrd | BSD | https://github.com/python-excel/xlrd |
| Beautiful Soup | MIT | https://www.crummy.com/software/BeautifulSoup |
| markdownify | MIT | https://github.com/matthewwithanm/python-markdownify |
| Python-Markdown | BSD-3-Clause | https://github.com/Python-Markdown/markdown |
| Pygments | BSD-2-Clause | https://pygments.org — código colorido na visualização e no HTML exportado |
| mdformat, mdformat-gfm | MIT | https://github.com/hukkin/mdformat |
| ftfy | Apache-2.0 | https://github.com/rspeer/python-ftfy |
| Pillow | MIT-CMU (HPND) | https://python-pillow.org |
| lxml | BSD-3-Clause | https://lxml.de |
| cryptography | Apache-2.0 / BSD | https://github.com/pyca/cryptography |
| AnyDoc (firecrawl-anydoc) | MIT | https://github.com/firecrawl/anydoc. O Markinho usa só a conversão local (funções nativas em Rust); o “OCR hospedado” do AnyDoc, que enviaria o arquivo à Firecrawl, nunca é chamado |
| Bibliotecas Rust do AnyDoc: pdf-inspector, cfb, csv, flate2, encoding_rs, quick-xml, zip, log | MIT / Apache-2.0 | crates.io |
| MCP Python SDK (mcp, mcp-types) | MIT | https://github.com/modelcontextprotocol/python-sdk |
| Dependências do MCP: pydantic, anyio, jsonschema, pyjwt, h11, attrs, truststore | MIT | PyPI |
| Dependências do MCP: starlette, sse-starlette, uvicorn, httpx2, httpcore2, click, idna | BSD-3-Clause | PyPI |
| Dependências do MCP: opentelemetry-api, python-multipart | Apache-2.0 | PyPI |

## Pandoc e OCR (todas as edições)

| Componente | Licença | Observação |
|---|---|---|
| **Pandoc** | **GPL-2.0 ou posterior** | Incluído como **programa separado** (executável próprio, chamado pelo Markinho), o que a GPL permite como “agregação”. Exigência: oferecer o código-fonte do Pandoc. Ele está em https://github.com/jgm/pandoc (a versão incluída aparece em *Motores*) |
| pypandoc | MIT | https://github.com/JessicaTegner/pypandoc |
| Tesseract OCR | Apache-2.0 | https://github.com/tesseract-ocr/tesseract (no instalador do Windows, montado pelo Markinho a partir do código oficial, sem libcurl nem visualizador de depuração: packaging/tesseract/VERSAO.md) |
| Leptonica (imagens do Tesseract) | BSD-2-Clause | https://github.com/DanBloomberg/leptonica |
| zlib, libpng, libjpeg-turbo, libtiff, libwebp, giflib, openjpeg (imagens do Tesseract no Windows, pelo vcpkg) | zlib / libpng / IJG·BSD-3·zlib / libtiff (BSD) / BSD-3 / MIT / BSD-2 | licenças em `tesseract/doc/` dentro do programa |
| Dados de idioma do Tesseract (tessdata_fast e tessdata_best) | Apache-2.0 | https://github.com/tesseract-ocr/tessdata_fast · https://github.com/tesseract-ocr/tessdata_best |
| Modelos PP-OCR: detector `PP-OCRv6_small_det` e reconhecedor latino `latin_PP-OCRv5_mobile_rec` (rodam no OpenCV pelo código do próprio Markinho, `markinho/ppocr.py`) | Apache-2.0 | https://github.com/PaddlePaddle/PaddleOCR · https://huggingface.co/PaddlePaddle/PP-OCRv6_small_det_onnx · https://huggingface.co/PaddlePaddle/latin_PP-OCRv5_mobile_rec_onnx |
| Modelo SLANet-plus (estrutura de tabelas; só a área da tabela; embutido nas duas edições; roda no OpenCV + NumPy pelo código do próprio Markinho) | Apache-2.0 | https://github.com/PaddlePaddle/PaddleOCR · https://huggingface.co/PaddlePaddle/SLANet_plus_onnx |
| Modelo anonimato-ner-ptbr (pacote extra **Nomes**, opcional; nomes sem pista na anonimização; pesos copiados do ONNX para o NumPy, sem novo treino; roda pelo código do próprio Markinho, sem ONNX Runtime) | Apache-2.0 (o pacote traz o LICENSE e o AVISO.txt) | https://huggingface.co/inples-tech/anonimato-ner-ptbr (revisão e55b0a26) |
| ↳ BERTimbau (base do modelo acima) | MIT | https://huggingface.co/neuralmind/bert-base-portuguese-cased |
| ↳ LeNER-Br (dados de ajuste do modelo acima; decisões judiciais públicas) | MIT | https://github.com/peluz/lener-br |
| Leitor de manuscrito antigo (pacote extra **Manuscrito**, opcional): modelo **próprio do Markinho** (CRNN treinada no caderno `treino/markinho_htr_por.ipynb`; pesos em `packaging/modelos/manuscrito`; roda só com NumPy + OpenCV) | AGPL-3.0, como o programa (o pacote traz o AVISO.txt com o crédito dos dados) | este repositório |
| ↳ Dados de treino: TraPrInq — *Portuguese Handwriting 16th–19th c.* (Baudry, Pedro, de Campos, Soares Fatela, Garcia; imagens do Arquivo Nacional da Torre do Tombo). Mudanças: linhas recortadas e reduzidas a 64 px; sinais de abreviatura trocados pela letra-base. Os pesos não contêm as imagens | CC BY 4.0 | https://zenodo.org/records/13986218 |
| OpenCV (`opencv-python-headless`; inclui FFmpeg, LGPL, como biblioteca separada) | Apache-2.0 | https://opencv.org |
| NumPy | BSD-3-Clause | https://numpy.org |
| pytesseract | Apache-2.0 | https://github.com/madmaze/pytesseract |
| pi-heif (fotos HEIC/HEIF) | BSD-3-Clause | https://github.com/bigcat88/pillow_heif (variante só de leitura, sem o codificador x265, que é GPL) |
| libheif e libde265 (vêm no pi-heif) | **LGPL-3.0** | Bibliotecas separadas (arquivos próprios na pasta do programa, que podem ser trocados), o que a LGPL permite. Código: https://github.com/strukturag/libheif · https://github.com/strukturag/libde265 |

## Somente COMPLETA

| Componente | Licença | Observação |
|---|---|---|
| Docling, docling-core, docling-parse, docling-ibm-models | MIT | https://github.com/docling-project |
| Modelo de layout `docling-layout-heron` (e versão ONNX) | Apache-2.0 | https://huggingface.co/docling-project/docling-layout-heron |
| Modelos de tabela `docling-models` (TableFormer) | CDLA-Permissive-2.0 / Apache-2.0 | https://huggingface.co/docling-project/docling-models — texto da CDLA em `licenses/CDLA-Permissive-2.0.txt` |
| Modelo de código e fórmulas `CodeFormulaV2` | CDLA-Permissive-2.0 | https://huggingface.co/docling-project/CodeFormulaV2 |
| Classificador de figuras `DocumentFigureClassifier-v2.5` | MIT (base: EfficientNet-B0, Apache-2.0) | https://huggingface.co/docling-project/DocumentFigureClassifier-v2.5 |

Licenças conferidas na API do Hugging Face em 13/11/2026. Cada pasta de modelo inclui o README
(cartão do modelo) com a licença; a CDLA-Permissive-2.0 exige que o seu texto acompanhe os modelos
redistribuídos, o que é feito pelo arquivo em `licenses/`.
| PyTorch | BSD-3-Clause | https://github.com/pytorch/pytorch (versão para processador, sem bibliotecas da NVIDIA) |
| Transformers, Tokenizers, Safetensors, huggingface_hub | Apache-2.0 | https://github.com/huggingface |
| NumPy, SciPy, pandas | BSD-3-Clause | https://numpy.org · https://scipy.org · https://pandas.pydata.org |

## Não incluídos (porque falam com a internet)

Decidido em 09/12/2026: nada no Markinho pode se comunicar com fora do computador.

| Componente | Por quê |
|---|---|
| ONNX Runtime (Microsoft) | Manda telemetria para a Microsoft (Linux/macOS a partir da 1.29, ao ser importado; Windows pelo registro de eventos do sistema). Os modelos rodam no OpenCV, com código do próprio Markinho |
| RapidOCR | Traz código para baixar modelos da internet e exige o ONNX Runtime. Trocado por `markinho/ppocr.py` |
| MarkItDown (Microsoft) e Magika | O Magika exige o ONNX Runtime. Quem quiser pode instalar à parte (o Markinho desliga a telemetria dele) |
| EasyOCR | Baixa modelos da internet no primeiro uso |

## Não incluídos (por causa da licença)

O Markinho sabe usar estes motores se o usuário os instalar por conta própria. Eles
**não** fazem parte de nenhuma edição, porque as licenças restringem o uso comercial:

| Componente | Motivo |
|---|---|
| Marker / Surya | Os pesos dos modelos têm licença própria, com restrições comerciais |
| PyMuPDF / PyMuPDF4LLM | AGPL-3.0: distribuir junto obrigaria a abrir o código do programa inteiro (ou comprar licença comercial da Artifex) |
