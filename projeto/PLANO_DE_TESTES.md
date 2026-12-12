# Plano de testes

Três camadas: o que roda sozinho a cada mudança, o que mede qualidade antes de juntar, e o que alguém confere à
mão antes de cada versão.

## 1. Automático, a cada mudança (GitHub Actions `tests.yml`)

| O quê | Como |
|---|---|
| Testes do programa (~1035) | `QT_QPA_PLATFORM=offscreen python -m pytest -q --cov` (cobertura mínima em `pyproject.toml`) |
| Sem internet | os testes de conversão rodam de novo numa máquina **sem rede**; algo que tente conectar falha |
| Regras de negócio ≥ 90% de cobertura | textfix, chunker, exporter, anonymize, mcp_server |
| Nada entra no Markinho | `tests/test_nada_entra.py`, acesso negado do MCP, selo do `mcp.json` |
| Sem código de download no programa | `tests/test_safety.py::test_programa_nao_baixa_modelos` |
| Traduções completas | `tests/test_i18n.py` (en/es) |
| Documentos do projeto em dia | `tests/test_projeto.py` (este plano, mapas e contrato) |
| Código sem uso | `vulture markinho --min-confidence 61` e `python -m pyflakes markinho tests` (alarmes falsos conhecidos no CLAUDE.md) |

Regra: **função nova = teste novo**.

## 2. Qualidade, antes de juntar mudança na conversão

- **opendataloader-bench** (200 PDFs) e **olmOCR-bench** (este com `--limpar`), no ambiente oficial
  (`MARKINHO_LANG=pt`, `MARKINHO_SLANET=…`, `OMP_THREAD_LIMIT=1`).
- Só entra o que **não piora nenhum dos dois**. Nunca ajustar olhando um teste só; nunca treinar nos dados deles.
- Versão nova de algo de fora: portão em `packaging/atualizar/portao.py` (testes, rede, telemetria, licença, qualidade).
- Manuscrito: medir em páginas inteiras separadas (210 páginas); só entra se errar menos que a versão atual.

## 3. Montagem (GitHub Actions `release.yml`, em cada versão)

Sozinho, em cada sistema: montagem, trava de telemetria (`sem_telemetria.py`), conversão de teste com o programa
montado, OCR com a rede desligada, Tesseract sem bibliotecas de rede (`sem_rede_unix.py`), pacotes atuais
publicados (a montagem para se faltar), `VERSOES.md` gerado.

## 4. À mão, antes de publicar uma versão

Em pelo menos um computador de cada sistema (Windows 10/11, macOS, Linux), com a versão anterior instalada:

1. **Instalar por cima** da versão anterior: abre, configurações e pacotes continuam lá.
2. **Instalar do zero** num usuário novo: o assistente da primeira abertura aparece e recomenda pacotes.
3. Converter: um PDF digital, um PDF escaneado, um Word, uma planilha, uma foto. Conferir lado a lado com o original.
4. Anonimizar um documento com CPF e nomes; conferir o aviso do que ainda identifica.
5. Documento com texto escondido (exemplo dos testes): a faixa vermelha aparece e nada é gravado sem decidir.
6. Botão direito (Windows): “Converter para Markdown aqui” com 1 e com vários arquivos.
7. Exportar para Word e PDF.
8. Ferramentas › Pacotes extras: instalar um pacote do `.zip`; a versão aparece.
9. Servidor MCP: ligar num assistente, listar e converter numa pasta autorizada; fora dela, recusa.
10. Desligar a internet e repetir o passo 3: tudo funciona.
11. Ajuda › Sobre: versão certa; `VERSOES.md` na pasta do programa.
12. Trocar idioma para inglês e espanhol: nada sem tradução nas telas principais.
13. **Voltar** para a versão anterior instalando por cima: abre e converte (ver PLANO_DE_VOLTA.md).

Anotar o resultado em `SEGURANCA.md` (“Rotina antes de cada versão”) junto com o `pip-audit`.
