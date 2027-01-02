# 🎮 BDO Mode Manager

**Português** | [English](README.en.md) | [Español](README.es.md)

Aplicativo para Windows com quatro perfis para o Black Desert Online: **Batata**, **Semi Batata**, **DXVK - Normal** e **Original**. Os três primeiros usam DXVK, uma camada que traduz DirectX 11 para Vulkan; Original remove essa camada para restaurar o DirectX do jogo.

**A distribuição atual é um instalador `.exe`. Você não precisa instalar Python, Tkinter nem baixar DLLs separadamente:** os componentes necessários ao gerenciador já acompanham o pacote.

## 📥 Baixar e instalar

1. Acesse a página de [Releases](https://github.com/AirtonSerra/bdo-mode-manager/releases/latest).
2. Em **Assets**, baixe o instalador `BDO-Mode-Manager-v<VERSÃO>-Setup.exe`. Os downloads **Source code (zip)** e **Source code (tar.gz)** são destinados ao desenvolvimento.
3. Execute o instalador e autorize a solicitação de administrador.
4. Leia o aviso de uso. Para avançar, role o texto até o fim e marque o aceite. Se não concordar, cancele a instalação.
5. Escolha a pasta de destino e conclua a instalação. O destino padrão é `Arquivos de Programas\BDO Mode Manager`.
6. Abra **BDO Mode Manager** pelo menu Iniciar ou pelo atalho na área de trabalho, cuja criação vem marcada por padrão no instalador.

O instalador instala o aplicativo para todos os usuários do computador. Não é necessário extrair ZIP, executar arquivos `.vbs` ou configurar atalhos manualmente. A instalação silenciosa é recusada porque o aviso exige leitura e aceite na interface.

## 🖥️ Requisitos para usar

- Windows de 64 bits compatível com o instalador.
- Black Desert Online instalado, com acesso de gravação à sua pasta `bin64`.
- Placa de vídeo e driver com suporte a Vulkan compatível com as DLLs DXVK incluídas.
- Permissão de administrador para instalar e desinstalar o gerenciador.

Python é necessário apenas para trabalhar com o código-fonte ou gerar uma nova distribuição. As instruções ficam no [README de desenvolvimento](scripts/README.md).

## ▶️ Como usar

1. Feche o Black Desert Online.
2. Abra o gerenciador. Ele reutiliza o caminho salvo quando válido; caso contrário, procura o jogo em segundo plano e mostra o andamento da busca.
3. Se o jogo não for encontrado, use **Alterar pasta** e selecione a pasta de instalação que contém `bin64`.
4. Clique em **Aplicar** no perfil desejado. Após a confirmação de sucesso, abra o jogo normalmente.
5. Para voltar ao DirectX original do jogo, feche o jogo, clique em **Aplicar** no perfil **Original**.

| Perfil | O que aplica |
|---|---|
| 🥔 **Batata** | Usa DXVK/Vulkan com configurações que reduzem a qualidade visual: LOD de texturas elevado, MSAA desativado e ajustes de tesselação e filtragem anisotrópica. |
| **Semi Batata** | Simplificação mais moderada das texturas, priorizando o desempenho e preservando alguns detalhes. Usa DXVK/Vulkan com LOD +3, adaptado do SEMIPOTATO.nip e validado em jogo. |
| 🖼️ **DXVK - Normal** | Texturas sem simplificação, usando DXVK/Vulkan. Mantém as demais opções do perfil, incluindo ajustes de desempenho. |
| **Original** | Visual original do BDO, usando DirectX sem DXVK ou simplificação das texturas. Ao selecionar este perfil, o aplicativo remove o DXVK caso esteja instalado. |

**DXVK - Normal também usa Vulkan: ele não restaura a renderização original do BDO.** Para voltar ao DirectX original, aplique **Original**. A ordem na interface é Original, Batata, Semi Batata e DXVK - Normal. O ganho de desempenho depende do hardware, do driver e das configurações do jogo.

O aplicativo impede a aplicação e a remoção enquanto detecta o Black Desert aberto. Se não conseguir verificar os processos, também não altera os arquivos.

## 📁 O que acompanha o instalador

| Conteúdo | Finalidade |
|---|---|
| `BDO Mode Manager.exe` | Aplicativo com interface gráfica. |
| Runtime Python, Tcl/Tk e bibliotecas auxiliares | Permitem executar o gerenciador sem instalar Python ou Tkinter na máquina. |
| `bin64/d3d11.dll` e `bin64/dxgi.dll` | DLLs DXVK destinadas à pasta `bin64` do jogo. |
| `game_modes/Batata/dxvk.conf`, `game_modes/Semi Batata/dxvk.conf` e `game_modes/Normal/dxvk.conf` | Configurações dos perfis disponíveis. DXVK - Normal mantém o nome de pasta `Normal`. |
| `assets/` | Imagens e ícone do aplicativo. |
| `README.md`, `LICENSE` e `AVISO-DE-USO.txt` | Instruções, licença e aviso de uso. As instruções e o aviso também vêm em inglês (`.en`) e espanhol (`.es`). |

O EXE instalado utiliza os arquivos que o acompanham. Mantenha a pasta de instalação completa e use o instalador para escolher o destino, em vez de mover apenas o executável.

## ⚙️ Como os arquivos do jogo são alterados

Ao aplicar um perfil, o gerenciador instala seu `dxvk.conf` na pasta `bin64` do jogo e copia as DLLs ausentes. **DLLs que já existem não são sobrescritas.** Os executáveis originais do jogo não são editados.

Durante a aplicação, o gerenciador mantém temporariamente o conteúdo anterior do `dxvk.conf`. Se ocorrer uma falha, tenta restaurá-lo e remover as DLLs copiadas naquela operação. Essa cópia é mantida apenas durante a aplicação; não é um backup permanente da instalação original.

Aplicar **Original** apaga o `dxvk.conf` e os arquivos do jogo com os mesmos nomes das DLLs incluídas no `bin64` do gerenciador, atualmente `d3d11.dll` e `dxgi.dll`. A remoção pode apagar DLLs de mesmo nome que já estavam no jogo antes do uso do aplicativo. Faça uma cópia de segurança da pasta `bin64` original antes do primeiro uso. Original representa o jogo sem DXVK e não possui um `dxvk.conf` próprio. Ele também é identificado na primeira abertura quando não há configuração nem DLLs do DXVK no jogo.

## 🎨 Perfil ativo e interface

O perfil **Ativo** é identificado pelas opções do `dxvk.conf` instalado, comparadas com os perfis disponíveis. Comentários, ordem das opções, espaços ao redor delas e diferenças de quebra de linha não interferem na identificação.

Original aparece como ativo quando não há `dxvk.conf` nem DLLs com os nomes gerenciados pelo aplicativo na pasta do jogo. DLLs sem configuração não são identificadas como Original.

Quando não há correspondência única, a interface informa se a configuração está ausente, personalizada ou desconhecida, ilegível ou inválida, ou se existem perfis equivalentes. Essa identificação não confirma que o jogo esteja renderizando com Vulkan.

Na aba **Configurações**, você pode:

- escolher o tema **Igual ao Windows**, **Claro** ou **Escuro**, aplicado na hora;
- escolher o idioma **Igual ao Windows**, **Português**, **English** ou **Español**. Por padrão, o aplicativo segue o idioma do Windows e usa inglês quando não há tradução para ele;
- ligar ou desligar a procura de atualizações ao abrir o aplicativo;
- depois de aplicar um perfil, manter o gerenciador aberto (padrão), minimizar ou fechar;
- depois de aplicar um perfil, abrir o jogo, desde que o jogo e o launcher estejam fechados: **Não** (padrão), **Launcher** ou **Meu arquivo**. Na versão da Steam, o launcher é aberto pela própria Steam e pode solicitar permissão de administrador. Use **Meu arquivo** se você inicia o jogo por um arquivo próprio (`.bat`, `.cmd`, `.vbs` ou `.exe`), por exemplo para definir os núcleos do processador. Arquivos `.bat` e `.cmd` são abertos como administrador, porque sem isso o Windows não aplica esses núcleos ao launcher. Atalhos não são aceitos;
- minimizar para a bandeja do Windows, ao lado do relógio (desligado por padrão). Vale também ao minimizar depois de aplicar um perfil. Clique no ícone para reabrir a janela ou use o botão direito para abrir ou fechar o gerenciador.

Apenas uma instância fica aberta por sessão do Windows: abrir o gerenciador novamente traz a janela existente para frente e a restaura se estiver minimizada, inclusive ao executar outra cópia em uma pasta diferente.

Para fixá-lo na barra de tarefas, abra o aplicativo, clique com o botão direito em seu ícone na barra e selecione **Fixar na barra de tarefas**. Após atualizar uma versão antiga, se o item fixado continuar apontando para o aplicativo anterior, desafixe-o e fixe novamente a versão atual.

## 🔄 Configurações, atualização e desinstalação

O caminho do jogo e as preferências são salvos por usuário em:

```text
%LOCALAPPDATA%\BDOModeManager\config.json
```

Esse arquivo fica separado da instalação e é preservado nas atualizações e na desinstalação. Quando ainda não existe uma configuração nesse local, o aplicativo tenta importar um `config.json` antigo ao lado do executável. Se a versão antiga estava em outra pasta, pode ser necessário selecionar o jogo novamente.

O gerenciador consulta novas versões estáveis no GitHub em segundo plano ao abrir, a menos que essa opção seja desligada em **Configurações**. Antes de consultar, apaga os instaladores baixados por atualizações anteriores. Você também pode usar **Verificar atualização**. Quando houver uma versão nova, clique em **Atualizar para X.Y.Z** e confirme.

Na atualização rápida, o aplicativo baixa da release oficial apenas os arquivos que mudaram, confere o SHA-256 de cada um, pede a autorização do Windows, troca os arquivos e reabre sozinho. Se algo falhar durante a troca, a versão anterior é restaurada.

O instalador completo é usado quando a atualização rápida não está disponível, por exemplo quando os termos de uso mudam ou a versão instalada ainda não tem esse recurso. Nesse caso, o aplicativo baixa o instalador oficial, confere o SHA-256 publicado e abre o assistente de instalação. O gerenciador só fecha após o Windows aceitar a abertura do instalador. Autorize a solicitação de administrador e conclua as etapas e o aceite no assistente. Não há instalação silenciosa.

O instalador reutiliza a pasta do aplicativo instalado, e as configurações pessoais permanecem em `%LOCALAPPDATA%\BDOModeManager`. Atualizar o aplicativo não reaplica perfis nem modifica automaticamente o jogo. Se a consulta ou o download falhar, o app continua aberto e permite tentar novamente. O download precisa estar completo e passar na verificação de integridade; a verificação é repetida antes da execução. Como alternativa, você pode baixar a release oficial e executar o instalador manualmente.

Para desinstalar, use a opção do Windows para remover aplicativos e feche o Black Desert e o gerenciador. O desinstalador solicita permissão de administrador, consulta as pastas do BDO salvas nas configurações dos usuários e verifica sua `bin64`. Se encontrar `dxvk.conf`, `d3d11.dll` ou `dxgi.dll`, apaga esses itens antes de remover o gerenciador. Isso também funciona para instalações antigas, sem exigir um registro de propriedade dos arquivos. Outros arquivos do jogo são preservados. Arquivos com esses três nomes são removidos mesmo que já existissem antes do uso do aplicativo.

Componentes já ausentes e pastas do jogo removidas são aceitos. Se o jogo estiver aberto, o desinstalador pede que seja fechado. Erros de permissão, configuração inválida ou falha na limpeza interrompem a desinstalação, com opção de tentar novamente; os arquivos do aplicativo permanecem disponíveis para a nova tentativa. Se a pasta do jogo tiver mudado, atualize-a no gerenciador antes de desinstalar.

## 🔧 Problemas comuns

- **Jogo não encontrado:** use **Alterar pasta** e selecione a pasta que contém `bin64`.
- **Sem permissão para alterar o jogo:** verifique o acesso de gravação à pasta do jogo. Se necessário, abra o gerenciador como administrador.
- **Operação bloqueada com o jogo aberto:** feche o Black Desert e tente novamente.
- **Perfil personalizado ou desconhecido:** o `dxvk.conf` instalado não corresponde aos perfis disponíveis. Aplicar um perfil substitui essa configuração.
- **Arquivos do aplicativo ausentes:** reinstale pelo instalador para recuperar o pacote completo.

## 💬 Feedback e suporte

Dúvidas, sugestões ou problemas? Use **Enviar feedback**, ao lado das abas do aplicativo, ou entre no [Discord do BDO Mode Manager](https://discord.gg/v543T28Vpy).

## ⚠️ Aviso de uso

O aplicativo é gratuito, de código aberto e não possui vínculo com a Pearl Abyss nem autorização declarada da operadora. O aviso incluído no instalador informa que o uso de DLLs de terceiros pode contrariar as políticas do Black Desert Online e resultar em advertências, suspensão ou banimento. Consulte as regras oficiais antes de decidir utilizar o programa.

O build atual não inclui assinatura digital. Se o Windows apresentar um aviso ou bloqueio, confira a origem do arquivo na release do projeto. O arquivo `.exe.sha256` publicado junto ao instalador permite conferir sua integridade; ele não substitui uma assinatura digital.

O texto completo das condições acompanha a instalação em [AVISO-DE-USO.txt](installer/AVISO-DE-USO.txt). O software é fornecido sob a [Licença MIT](LICENSE).
