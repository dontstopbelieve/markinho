# Tesseract do Markinho — o que montamos e como atualizar

O instalador do Windows leva um Tesseract **montado por nós** a partir do código oficial, **sem alterar o código**.
O que é nosso é só a montagem (`montar.py`), com opções que tiram tudo o que acessa a rede. As versões exatas ficam
em `versao.json`. A montagem no GitHub (`release.yml`) guarda o resultado e só refaz quando esse arquivo mudar.

## O que vai e o que fica de fora

| Opção | Valor | Por quê |
|---|---|---|
| `DISABLE_CURL` | ON | Sem libcurl: o Tesseract não abre imagem por endereço da internet |
| `GRAPHICS_DISABLED` | ON | Sem o visualizador de depuração (ScrollView), único código que usa Winsock (`src/viewer/svutil.cpp`) |
| `BUILD_TRAINING_TOOLS` | OFF | Sem ferramentas de treino (glib, pango, cairo, ICU): ficam no módulo de treino, à parte |
| `DISABLE_ARCHIVE` | ON | Sem libarchive (ler modelos compactados): o Markinho usa `.traineddata` comuns |
| `OPENMP_BUILD` | OFF | Recomendado pelo próprio Tesseract; o Markinho já roda vários Tesseracts em paralelo |
| `ENABLE_NATIVE` | OFF | Funciona em qualquer processador x64 (o Tesseract escolhe AVX/SSE sozinho ao rodar) |
| Leptonica `BUILD_PROG` / `SW_BUILD` | OFF | Só a biblioteca |

Bibliotecas de imagem (vcpkg, versão fixa): zlib, libpng, libjpeg-turbo, libtiff, libwebp, giflib, openjpeg — todas
de licença permissiva; as licenças vão em `doc/` dentro da pasta do Tesseract.

## O que o Markinho usa do Tesseract (o que conferir a cada versão nova)

- **Linha de comando** pelo `pytesseract`: `-l` (idiomas, ex. `por+eng`), `--psm`, `--oem`, `--tessdata-dir`, `stdout`.
- **Saídas**: texto, **TSV** (`image_to_data`: posição e confiança de cada palavra — config `tessdata/configs/tsv`).
- **OSD** (`--psm 0`, `osd.traineddata`): orientação e escrita da página.
- `--list-langs` e `--version` (Configurações e diagnóstico).
- Modelos `tessdata_fast` (padrão) e `tessdata_best` (modo Máxima qualidade), mesmos para qualquer versão 4/5.

## Como atualizar (roteiro)

1. Ver as versões novas: `git ls-remote --tags https://github.com/tesseract-ocr/tesseract` (e Leptonica, vcpkg).
2. Ler as notas da versão e anotar aqui, na tabela abaixo, **só o que toca a lista acima** (CLI, TSV, OSD, idiomas) e
   correções de segurança nas bibliotecas de imagem.
3. Trocar `tag` e `commit` em `versao.json` (o commit é conferido: uma marca trocada de lugar para a montagem). Use o
   **commit** para onde a marca aponta: `git ls-remote <repo> "refs/tags/<tag>*"` — se aparecer uma linha com `^{}`,
   é ela (marca “anotada”, como as do vcpkg e do Tesseract); a outra é a da própria marca, não do código.
4. Disparar os instaladores do Windows: a montagem refaz o Tesseract, a conferência garante que nada acessa a rede e um
   OCR de verdade roda antes de seguir.
5. Medir no olmOCR-bench (letra miúda e escaneados) contra a versão anterior; só publicar se não piorar.

## Histórico

| Data | Tesseract | Leptonica | vcpkg | O que mudou para nós |
|---|---|---|---|---|
| 09/12/2026 | 5.5.5 | 1.87.0 | 2026.10.16 | Primeira montagem própria (antes: distribuição da UB Mannheim pelo Chocolatey, com libcurl e ScrollView) |
