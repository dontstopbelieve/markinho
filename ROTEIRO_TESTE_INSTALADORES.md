# Roteiro de teste dos instaladores (Windows e Mac)

Para você fazer antes de criar a tag v1.0.0. Leva uns 30 minutos por sistema. Anote o que der errado
(print da tela + o que você estava fazendo) e me mande.

## 0. Preparação

**Onde pegar o instalador** (aba **Actions** do GitHub › **Instaladores** › a execução › **Artifacts**):
- **Mac:** já existe, da execução de 20/12/2026 (`markinho-macos-latest`, 1,1 GB). **Some em 22/12**: baixe antes.
  Dentro vem o `.dmg`.
- **Windows:** não há um recente (o último expirou). Peça e eu disparo o build (grátis, uns 20–30 min). Dentro vem
  o `…-windows-x64-setup.exe`.

**Arquivos para testar** (use os seus, sem dado sigiloso): um PDF com texto, um PDF de tabelas, um Word, uma foto
ou PDF escaneado, e um Excel. Opcional: um PDF com senha.

## 1. Instalar

- [ ] **Windows:** abra o `.exe`. Se aparecer “O Windows protegeu o computador”: **Mais informações › Executar
  assim mesmo** (esperado, não pagamos assinatura). Escolha o idioma, o tipo de documento e instale.
- [ ] **Mac:** abra o `.dmg` e arraste para **Aplicativos**. Na primeira vez: botão direito no app › **Abrir ›
  Abrir** (esperado, pelo mesmo motivo).
- [ ] O programa abre sem mensagem de erro, no idioma escolhido, na tela “Arraste seus documentos para cá”.
- [ ] Na primeira abertura aparece o **Assistente inicial**; dá para escolher o tipo de documento e fechar.

## 2. Converter (o essencial)

- [ ] Arraste o **PDF com texto**: converte sozinho, aparece ✔ e o texto na tela.
- [ ] Clique em **Copiar** e cole num bloco de notas: o texto está inteiro, com acentos certos.
- [ ] **Salvar .md**: o arquivo abre, com acentos certos (UTF-8).
- [ ] O **PDF de tabelas**: as tabelas aparecem; surge o aviso informativo “Tabelas nas páginas…” (sem ⚠).
- [ ] O **Word** e o **Excel**: convertem; as tabelas do Excel saem como tabela.
- [ ] A **foto ou PDF escaneado**: o OCR lê em português. Confira se o texto faz sentido.
- [ ] **Ver original ao lado** funciona e acompanha a página.
- [ ] (Opcional) PDF com senha: pede a senha numa janela.

## 3. Recursos principais

- [ ] **Exportar…** para Word e PDF: os arquivos abrem no Word/leitor de PDF.
- [ ] **Mais formatos** aparece na lista de exportação (depois do separador).
- [ ] **Anonimizar**: esconde CPF, e-mail e telefone de um texto de teste.
- [ ] **Novo documento**: abre um Markdown vazio; escreva algo e exporte.
- [ ] **Páginas (opcional)**: digite `1-2` num PDF grande e converta; só essas páginas saem.
- [ ] Modo **Simples** e **Completo** (Ctrl+1 e Ctrl+2) trocam sem travar.
- [ ] **F1** abre o Guia; a busca acha “como escondo o CPF”. A seção “Recursos que passam despercebidos” aparece.
- [ ] Os três idiomas (português, inglês, espanhol) mostram menus e Guia sem texto cortado.

## 4. Sem internet

- [ ] Desligue o Wi-Fi/cabo e repita uma conversão de PDF e de escaneado: funciona igual, sem mensagem de rede.

## 5. Pacotes extras

- [ ] **Ferramentas › Pacotes extras** lista os 5 pacotes (IA de layout, Fórmulas, Idiomas do OCR, Nomes,
  Manuscrito).
- [ ] (Opcional, gasta ~100 MB) instale **Nomes** com a internet ligada: baixa, confere e aparece como instalado.
- [ ] (Opcional, ~530 MB) instale **IA de layout** e reconverta o PDF de tabelas com o motor **Docling**: as
  tabelas devem sair melhores.

## 6. Só no Windows

- [ ] Botão direito num PDF › **Markinho** (no Windows 11: **Mostrar mais opções**) › converte sem abrir a janela e
  cria o `.md` ao lado.
- [ ] Ao arrastar vários arquivos de uma vez, a lista e a barra de progresso andam sem travar.

## 7. Só no Mac

- [ ] O ícone do app aparece certo no Dock e a janela abre no tamanho normal.
- [ ] Os atalhos principais funcionam com **Cmd** (copiar, colar, abrir arquivo).
- [ ] O menu **Markinho** (barra do topo) mostra **Sobre** e **Sair**.

## 8. Atualizar e desinstalar

- [ ] Instale **por cima** de novo: configurações e pacotes continuam (o programa não pergunta tudo de novo).
- [ ] **Desinstalar** (Windows: Configurações › Aplicativos; Mac: arrastar para a Lixeira) remove o programa. Suas
  pastas de conversões ficam intactas.

## 9. O que me mandar

- O que passou e o que falhou (use os números acima, ex.: “2, 5 falharam”).
- Print da mensagem de erro, se houver, e o arquivo que você usou (se não for sigiloso).
- O texto de **Ajuda › Gerar relatório de erro…** (não leva o conteúdo dos seus documentos e nada é enviado; confira o
  texto antes de me mandar).
