# BDO Mode Manager — guia de desenvolvimento

App Windows (Python + Tkinter, só biblioteca padrão) que troca perfis DXVK do Black Desert Online
e é distribuído como instalador Inno Setup. O código e a documentação interna são em português do Brasil;
a interface, o instalador e o README existem em português, inglês e espanhol. O repositório é público: não registre aqui caminhos ou dados pessoais.

Uso: [README.md](README.md). Build e publicação em detalhe: [scripts/README.md](scripts/README.md).

## Padrão para todo código novo

Aplique sempre, sem esperar que o usuário peça: antes de implementar, escolha a camada em
[Onde colocar código novo](#onde-colocar-código-novo); ao terminar, inclua testes do que mudou, rode a suíte
(com `tests/test_arquitetura.py`) e atualize este guia se a estrutura mudar.

## Segurança: não toque no jogo real

- **Nunca execute `--uninstall-cleanup` nesta máquina**, nem pelo `.pyw` nem pelo EXE. Ele apaga
  `dxvk.conf`, `d3d11.dll` e `dxgi.dll` do jogo configurado. Trocar `LOCALAPPDATA` **não isola**:
  a limpeza lê as configurações de todos os perfis Windows pelo registro e também o
  `config.json` ao lado do app.
- Ao abrir o app para testes, não aplique perfis (inclusive Original) sem pedido do usuário.
- Teste alterações de arquivos do jogo em pastas temporárias, como em `tests/test_componentes_jogo.py`.
- **Todo teste ou roteiro que chame a limpeza ou monte o app deve trocar também `PASTA_APP`**, além da pasta de
  dados: o `config.json` da raiz do checkout é lido como configuração legada e pode apontar para o jogo real.
- Instalação, atualização e desinstalação reais só em ambiente de teste, seguindo
  [docs/validacao-exe.md](docs/validacao-exe.md).

## Comandos (PowerShell, na raiz)

```powershell
# Testes: usam unittest e abrem janelas Tk por instantes; exigem Windows com área de trabalho
.\.venv-build\Scripts\python.exe -m unittest discover -s tests -v
# Um único arquivo (sempre a partir da raiz: os testes importam módulos dela)
.\.venv-build\Scripts\python.exe -m unittest tests.test_update_flow -v
# Abrir pelo código-fonte
python BDO_Mode_Manager.pyw
# Build; use --iscc quando o Inno Setup não estiver instalado no local padrão
.\.venv-build\Scripts\python.exe scripts/build_windows.py --iscc "C:\caminho\ISCC.exe"
# Verificar o EXE gerado, com o app fechado
.\.venv-build\Scripts\python.exe scripts/smoke_windows.py "dist/BDO Mode Manager/BDO Mode Manager.exe"
```

Se `.venv-build` não existir, crie com Python 3.12 (a versão do CI) e instale `requirements-build.txt`.
`build/`, `dist/`, `.venv-build/` e `config.json` são locais e ignorados pelo Git. O build sobrescreve
o instalador de mesma versão em `dist/`.

## Arquitetura

`BDO_Mode_Manager.pyw` só chama `bdo_manager.aplicativo.main`. O pacote segue Clean Architecture: as
dependências apontam para dentro, e `tests/test_arquitetura.py` falha se alguém inverter a direção.

| Camada | Papel | Pode importar |
|---|---|---|
| `dominio/` | Regras puras: ordem, nome e identificação de perfis, processos do jogo, erros. | nada do projeto |
| `aplicacao/` | Casos de uso (`ServicoJogo`, `ServicoPerfis`, `ServicoPreferencias`, `ServicoAtualizacao`, `ServicoLauncher`). Recebem os adaptadores prontos. | `dominio` |
| `infraestrutura/` | Disco, rede, processos, registro e Win32. Sem Tk. | `dominio` |
| `interface/` | Tk. Páginas só desenham; controladores ligam as páginas aos casos de uso. | `dominio`, `aplicacao` |
| `aplicativo.py` | Ponto de composição: o único que conhece tudo. Trata `--apply-update`, mutex e `--uninstall-cleanup`. | todas |

Módulos que mais importam:

- `infraestrutura/componentes_jogo.py`: aplica e remove arquivos no `bin64`; limpeza da desinstalação.
- `infraestrutura/releases.py` e `atualizacao_rapida.py`: consulta, download validado e troca rápida de arquivos.
- `dominio/textos.py`: `tr`, registro de idiomas (`IDIOMAS`) e idioma padrão. `textos_<código>.py`: catálogos.
- `interface/janela.py`: ciclo de vida, troca de tema e serviços aos controladores. `visao.py`: árvore de widgets.
- `interface/controlador_*.py`: threads, filas e mensagens. `dialogos.py`: todas as janelas modais.
- `interface/paletas.py`, `desenho.py`, `componentes.py`: cores, formas e widgets arredondados.

Fora do pacote: `game_modes/<Perfil>/dxvk.conf` (perfis), `bin64/` (DLLs destinadas ao jogo, nunca à raiz do EXE),
`BDO_Mode_Manager.spec` e `installer/*.iss` (PyInstaller onedir e Inno Setup). `launch.vbs`, `setup_shortcuts.vbs`,
`scripts/package_release.py` e `.lnk` são o fluxo legado em ZIP.

### Onde colocar código novo

- Regra que não depende de Windows, disco ou tela: `dominio`. Sequência de passos do app: `aplicacao`.
- Acesso ao sistema: `infraestrutura`, passado ao serviço pelo construtor em `aplicativo.py`.
- Tela nova: uma página em `interface/`, montada em `visao.py`. Página não guarda estado do app nem chama serviços
  com I/O; isso é do controlador, que expõe `apresentar()` para repor tudo após a troca de tema.
- Falha prevista vira `ErroParaUsuario(titulo, mensagem)`; só a interface exibe mensagens.
- Um módulo por responsabilidade. O teste de arquitetura limita cada um a 450 linhas: divida em vez de aumentar o limite.
- Evite camada, classe base ou interface abstrata sem um segundo uso real. Simplicidade vale mais que o padrão.
- Nos testes, importe o módulo e injete `Mock` ou pastas temporárias pelo construtor.

## Invariantes

- **Textos:** escreva em português dentro de `tr("... {valor}", valor=...)`, chamado ao exibir e nunca em constante de
  módulo, e inclua a tradução em todos os catálogos. Erros de atualização da infraestrutura ficam em português e são
  traduzidos em `ServicoAtualizacao`. Controladores guardam a mensagem sem traduzir, para a troca de idioma alcançá-la.
  `tests/test_idiomas.py` falha se faltar ou sobrar tradução.
- **Idioma padrão:** segue o idioma de exibição do Windows, nunca a região ou o país, e ignora a variante
  (qualquer espanhol é espanhol). Sem tradução, usa inglês. Vale igual no app e no instalador.
- **Launcher:** só abre com o jogo e o launcher fechados, a opção em `launcher` (o padrão é `nao`) e o EXE na pasta do jogo; se a consulta de processos falhar, não abre.
  Com `abrir_jogo` em `arquivo`, executa o arquivo do usuário no lugar do launcher, com as mesmas condições. Se o arquivo sumir, a mensagem de sucesso avisa e o app fica aberto. `.bat` e `.cmd` abrem
  como administrador, senão o Windows ignora o `start /affinity` no launcher. Atalhos são recusados: o seletor do Tk devolve só o destino, sem os parâmetros.
  Instalação da Steam abre por `steam://`; a outra, pelo EXE. Recusar a autorização do Windows não é erro. Nunca abra o launcher real em testes.
- **Feedback:** o botão na linha das abas abre o convite de `infraestrutura/comunidade.py`, gravado nas versões instaladas; o convite não pode ser apagado no Discord.
- **Threads:** rede, busca em disco e download rodam em thread e publicam em `queue.Queue`. Só a thread
  Tk acessa widgets, por `app.agendar`.
- **Diálogos:** use `Dialogos`, não o `messagebox` do Tkinter.
- **Cores:** vêm do dicionário `cores` recebido pelo widget (`paletas.py`); confira os temas claro e escuro. `tests/test_visual.py`
  exige contraste de 4,5 nos textos e 3 nos contornos de botões.
- **Sem piscar:** não destrua e recrie widgets para atualizar o painel. `ListaPerfis.atualizar` altera os cards
  existentes, as abas ficam sempre montadas e a troca de tema monta a interface nova por baixo da atual.
  O Windows pinta botões nativos de cinza-claro antes do Tk: janelas novas nascem com `-alpha` 0 e só aparecem
  depois de pintadas (`JanelaPrincipal._revelar`, `_Popup.exibir`).
- **Bandeja:** `JanelaNativa` só esconde a janela se o ícone for registrado; senão, minimiza. O Windows só anima em direção à barra de
  tarefas: `animacao_bandeja.py` move uma imagem da janela até o ícone e de volta, e respeita a opção de efeitos de animação do
  Windows. Clique no ícone, segunda abertura e qualquer mensagem de `Dialogos` a trazem de volta. `bandeja.py` e
  `animacao_bandeja.py` rodam dentro do procedimento da janela: somente Win32, sem chamadas Tk.
- **Botões:** use `componentes.Botao`. O Tk cobre com uma trama a imagem de botões nativos desativados.
- **Preferências:** grave com `ServicoPreferencias.mudar` ou `RepositorioConfiguracao.salvar`, que preserva os demais campos do `config.json`.
- **Jogo aberto:** toda alteração passa por `ServicoPerfis.aplicar`, que consulta os processos antes. Se a consulta de
  processos falhar, nada é alterado. Após uma confirmação do usuário, verifique de novo.
- **Arquivos do jogo:** DLLs existentes não são sobrescritas ao aplicar; gravação é atômica e com
  rollback; somente os três nomes em `COMPONENTS` são removidos.
- **Original** não é uma pasta em `game_modes/`: significa ausência de DXVK, e aplicá-lo remove os componentes.
  Para o usuário ele se comporta como qualquer perfil: sem confirmação e com a mesma mensagem de sucesso.
  A pasta `Normal` é exibida como "DXVK - Normal".
- **Atualizador:** mantenha a lista de hosts, HTTPS, nome exato dos assets, tamanho, SHA-256 e a nova
  verificação antes de abrir. O formato `BDO-Mode-Manager-vX.Y.Z-Setup.exe[.sha256]` é um contrato com
  versões já instaladas.
- **Atualização rápida:** o processo elevado (`--apply-update`) não confia em quem o chamou: baixa o manifesto
  oficial de novo e confere cada arquivo já dentro da pasta de instalação. Roda antes do mutex e só no EXE.
  Mudança em `LICENSE` ou em um `AVISO-DE-USO*.txt` já instalado exige o instalador, pelo aceite. Se uma versão precisar do instalador
  por outro motivo, aumente `FORMAT`.
  Na pasta de instalação, crie pastas com `permissoes.criar_pasta`, nunca `tempfile.mkdtemp`: ele as deixa privadas e os arquivos
  movidos de lá ficam ilegíveis para o usuário comum. Por esse defeito na 1.4.0 e na 1.4.1, nunca publique assets `-files.json`/`-files.bin`. `arquivos-instalados.txt` também é lido pelo desinstalador.
- **Não altere** o `AppId` do instalador, o nome do mutex (repetido em `AppMutex`), `BDOModeManager.App` nem
  `%LOCALAPPDATA%\BDOModeManager\config.json` sem planejar a migração.
- **Códigos de `--uninstall-cleanup`:** 0 concluído, 1 falha, 2 jogo aberto, 3 app aberto. O `.iss` depende deles.
- O instalador recusa modo silencioso de propósito, para exigir o aceite dos riscos.

## Mudanças que exigem vários arquivos

- **Novo perfil:** `ordenar_perfis` (`dominio/perfis.py`), ícone PNG de 36 a 42 px em `assets/` e descrição em
  `interface/recursos.py`, `MAXIMO_SEM_ROLAGEM` em `janela.py`, lista obrigatória em `build_windows.py`, `FILES` em
  `package_release.py`, textos do `.iss` e README.
- **Novo idioma:** `dominio/textos_<código>.py` e uma linha em `IDIOMAS` (`dominio/textos.py`); bandeira
  `assets/idioma-<código>.png` (20x14); `installer/idiomas/<código>.isl`, `installer/AVISO-DE-USO.<código>.txt` e uma linha
  em `[Languages]` do `.iss`; `README.<código>.md` e os links no topo dos READMEs. Os testes apontam o que faltar; build,
  pacote e tela de configurações incluem o idioma sozinhos.
- **Novo texto no instalador:** chave em todos os `installer/idiomas/*.isl`, usada por `CustomMessage` ou `{cm:}`.
- **Mudança no README ou no aviso de uso:** repita em todos os idiomas.
- **Nova imagem:** `FILES` em `package_release.py` e `build_windows.py`. Módulos em `bdo_manager/` entram sozinhos.
- **Nova preferência:** `ServicoPreferencias` e, em `pagina_configuracoes.py`, `_OPCOES` (liga e desliga) ou `_montar_escolha` (várias opções); a explicação vai em `_ajuda` (o "?"). A aba está no limite de altura para
  telas de 768 px (`tests/test_idiomas.py`): outra opção exige rolagem ou reorganização.
- **DLLs DXVK:** `COMPONENTS`, listas de build e pacote, e `docs/semi-potato.md`. A DLL incluída é modificada e
  aceita LOD até 100000; a oficial limita a +1, o que quebraria Batata e Semi Batata.

## Git e publicação

- Commits no padrão Conventional Commits com escopo, como `feat(updater): ...` ou `fix(installer): ...`.
- Commit, push, tag e release somente quando o usuário pedir.
- **`.github/release-notes.md` é publicado imediatamente:** um push em `main` que o altere substitui as notas da
  release indicada em `VERSION`. Só inclua notas da próxima versão junto com a mudança de `VERSION`.
- Para publicar: atualizar `VERSION`, notas e README; rodar testes, build e smoke; enviar `main` e, em seguida,
  a tag `vX.Y.Z` igual a `VERSION`. A tag dispara a publicação para todos os usuários, pelo atualizador.
  Uma release existente não é substituída; corrija com uma nova versão.
- O EXE e o instalador não têm assinatura digital.
