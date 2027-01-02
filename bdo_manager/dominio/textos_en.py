"""Catálogo em inglês: texto em português usado no código -> tradução."""

EN = {
    # Perfis
    "Batata": "Potato",
    "Semi Batata": "Semi Potato",
    "Texturas simplificadas, com foco no desempenho.": "Simplified textures, focused on performance.",
    "Simplificação moderada das texturas, preservando alguns detalhes.":
        "Moderately simplified textures that keep some detail.",
    "Texturas completas, sem simplificação.": "Full textures, no simplification.",
    "Visual original do jogo, sem DXVK.": "The game's original look, without DXVK.",
    "Perfil personalizado do DXVK.": "Custom DXVK profile.",
    "Jogo não selecionado": "No game selected",
    "Sem configuração instalada": "No configuration installed",
    "Reconhecido": "Recognized",
    "Configuração ilegível ou inválida": "Unreadable or invalid configuration",
    "Perfis equivalentes: {nomes}": "Equivalent profiles: {nomes}",
    "Configuração personalizada ou desconhecida": "Custom or unknown configuration",
    # Janela e aba Perfis
    "Escolha o visual do jogo": "Choose how the game looks",
    "Mais desempenho ou mais detalhes no Black Desert": "More performance or more detail in Black Desert",
    "Perfis": "Profiles",
    "Configurações": "Settings",
    "Perfis disponíveis": "Available profiles",
    "Alterar pasta": "Change folder",
    "Aplicar": "Apply",
    "Ativo": "Active",
    "Black Desert encontrado": "Black Desert found",
    "Black Desert não encontrado": "Black Desert not found",
    "Localizando a instalação do Black Desert…": "Looking for your Black Desert installation…",
    "Aguardando a localização do jogo…": "Waiting for the game to be found…",
    "Não foi possível concluir a busca. Selecione a pasta do jogo.":
        "The search could not be completed. Select the game folder.",
    "BDO não encontrado. Clique em Alterar pasta para selecionar.":
        "BDO not found. Click Change folder to select it.",
    "Selecione a pasta do Black Desert": "Select the Black Desert folder",
    "BDO Mode Manager - Caminho inválido": "BDO Mode Manager - Invalid path",
    "A pasta selecionada não é uma instalação válida do Black Desert.\n\n"
    "A pasta precisa conter:\n\nbin64\n\nPasta selecionada:\n{pasta}":
        "The selected folder is not a valid Black Desert installation.\n\n"
        "The folder must contain:\n\nbin64\n\nSelected folder:\n{pasta}",
    # Aplicação de perfis
    "Perfil aplicado com sucesso": "Profile applied",
    "Você já pode abrir o Black Desert.": "You can open Black Desert now.",
    "BDO Mode Manager - Erro de permissão": "BDO Mode Manager - Permission error",
    "O Windows não permitiu alterar os arquivos.\n\nPossíveis causas:\n\n"
    "• O Black Desert está aberto.\n• A pasta bin64 não permite gravação.\n"
    "• Execute o programa como administrador.":
        "Windows did not allow the files to be changed.\n\nPossible causes:\n\n"
        "• Black Desert is running.\n• The bin64 folder is not writable.\n"
        "• The app needs to be run as administrator.",
    "BDO Mode Manager - Erro": "BDO Mode Manager - Error",
    "Não foi possível aplicar o perfil '{nome}'.\n\nDetalhes do erro:\n\n{erro}":
        "The profile '{nome}' could not be applied.\n\nError details:\n\n{erro}",
    "A pasta do Black Desert não foi definida.\n\nSelecione a pasta do BDO antes de aplicar um perfil.":
        "The Black Desert folder is not set.\n\nSelect the BDO folder before applying a profile.",
    "A pasta do Black Desert configurada é inválida.\n\nEla precisa conter uma pasta chamada:\n\nbin64":
        "The configured Black Desert folder is invalid.\n\nIt must contain a folder named:\n\nbin64",
    "Não foi possível verificar o jogo": "Could not check the game",
    "Não foi possível verificar se o Black Desert está aberto.\n\n"
    "Nenhum arquivo foi alterado. Tente novamente antes de continuar.":
        "Could not check whether Black Desert is running.\n\nNo files were changed. Please try again.",
    "Black Desert está aberto": "Black Desert is running",
    "Feche o Black Desert antes de aplicar um perfil.\n\nNenhum arquivo foi alterado.":
        "Close Black Desert before applying a profile.\n\nNo files were changed.",
    "A pasta do perfil '{nome}' não foi encontrada.": "The folder for the profile '{nome}' was not found.",
    "O perfil '{nome}' não possui o arquivo '{arquivo}'.\n\nArquivo esperado:\n{caminho}":
        "The profile '{nome}' is missing the file '{arquivo}'.\n\nExpected file:\n{caminho}",
    "A pasta bin64 do programa não foi encontrada.\n\nPasta esperada:\n{caminho}":
        "The app's bin64 folder was not found.\n\nExpected folder:\n{caminho}",
    "A pasta bin64 do programa não possui nenhuma DLL.\n\nPasta verificada:\n{caminho}":
        "The app's bin64 folder does not contain any DLL.\n\nFolder checked:\n{caminho}",
    # Feedback
    "Enviar feedback": "Send feedback",
    "Abre o Discord do BDO Mode Manager.": "Opens the BDO Mode Manager Discord server.",
    "Discord não aberto": "Discord not opened",
    "Não foi possível abrir o navegador. Acesse este endereço para enviar seu feedback:\n\n{endereco}":
        "The browser could not be opened. Visit this address to send your feedback:\n\n{endereco}",

    # Abertura do jogo
    "O jogo não será aberto, porque este arquivo não foi encontrado:\n\n{arquivo}\n\n"
    "Escolha outro em Configurações.":
        "The game will not open, because this file was not found:\n\n{arquivo}\n\n"
        "Choose another one in Settings.",
    "O Black Desert será aberto depois que você clicar em OK.":
        "Black Desert will open after you click OK.",
    "O launcher do Black Desert já está aberto.":
        "The Black Desert launcher is already open.",
    "Escolha o arquivo que inicia o Black Desert":
        "Choose the file that starts Black Desert",
    "Arquivos de inicialização":
        "Startup files",
    "Arquivo não aceito":
        "File not accepted",
    "Escolha o arquivo .bat, .cmd, .vbs ou .exe que você usa para iniciar o "
    "jogo.\n\nAtalhos não funcionam aqui. Se você usa um atalho com parâmetros, "
    "copie o comando dele para um arquivo .bat.":
        "Choose the .bat, .cmd, .vbs or .exe file you use to start the "
        "game.\n\nShortcuts do not work here. If you use a shortcut with parameters, "
        "copy its command into a .bat file.",
    "Black Desert não aberto":
        "Black Desert not opened",
    "O perfil foi aplicado, mas não foi possível executar:\n\n{arquivo}\n\nConfira se "
    "o arquivo ainda existe ou escolha outro em Configurações.":
        "The profile was applied, but this file could not be run:\n\n{arquivo}\n\nCheck "
        "that the file still exists or choose another one in Settings.",
    "Abrir o jogo":
        "Open the game",
    "Launcher":
        "Launcher",
    "Meu arquivo":
        "My file",
    "O perfil foi aplicado, mas não foi possível abrir o launcher do Black Desert.\n\n"
    "Abra o jogo como você costuma fazer.":
        "The profile was applied, but the Black Desert launcher could not be opened.\n\n"
        "Open the game the way you usually do.",
    # Configurações
    "Aparência e idioma": "Appearance and language",
    "Tema": "Theme",
    "Idioma": "Language",
    "Igual ao Windows": "Match Windows",
    "Claro": "Light",
    "Escuro": "Dark",
    "Comportamento": "Behavior",
    "Procurar atualizações ao abrir": "Check for updates on startup",
    "Apenas avisa. Nada é baixado sem a sua confirmação.":
        "Notifies you only. Nothing downloads until you confirm.",
    "Depois de aplicar um perfil": "After applying a profile",
    "Gerenciador": "Manager",
    "Não: você abre o jogo quando quiser.\n"
    "Launcher: abre o launcher do Black Desert.\n"
    "Meu arquivo: executa o arquivo que você usa para iniciar o jogo. "
    "Arquivos .bat e .cmd abrem como administrador. Clique de novo para trocar.\n\n"
    "O jogo só é aberto se ele e o launcher estiverem fechados.":
        "No: you open the game whenever you like.\n"
        "Launcher: opens the Black Desert launcher.\n"
        "My file: runs the file you use to start the game. "
        ".bat and .cmd files run as administrator. Click again to change it.\n\n"
        "The game only opens if it and the launcher are both closed.",
    "Arquivo escolhido: {arquivo}": "Chosen file: {arquivo}",
    "Manter aberto": "Keep open",
    "Minimizar": "Minimize",
    "Minimizar para a bandeja": "Minimize to the tray",
    "O gerenciador fica só ao lado do relógio do Windows.":
        "The manager stays only next to the Windows clock.",
    # Ícone da bandeja
    "Abrir": "Open",
    "Fechar": "Close",
    # Diálogos
    "Sim": "Yes",
    "Não": "No",
    # Atualização: rodapé
    "Versão {versao}": "Version {versao}",
    "indisponível": "unavailable",
    "Verificar atualização": "Check for updates",
    "Instalar atualização": "Install update",
    "Atualizar para {versao}": "Update to {versao}",
    "Verificando atualizações…": "Checking for updates…",
    "Baixando atualização…": "Downloading update…",
    "Baixando atualização… {valor}%": "Downloading update… {valor}%",
    "Preparando atualização…": "Preparing update…",
    "Abrindo instalador…": "Opening installer…",
    "Aguardando autorização do Windows…": "Waiting for Windows authorization…",
    "Use o instalador para atualizar.": "Use the installer to update.",
    "Não foi possível atualizar. Tente novamente.": "Could not update. Please try again.",
    "Nova versão disponível: {versao}": "New version available: {versao}",
    "Você está na versão mais recente.": "You have the latest version.",
    # Atualização: diálogos
    "Versão indisponível": "Version unavailable",
    "Reinstale o gerenciador para recuperar a identificação da versão.":
        "Reinstall the manager to restore its version information.",
    "Atualizar aplicativo": "Update app",
    "Deseja atualizar para a versão {versao}?\n\nSó o que mudou será baixado. Autorize o Windows "
    "quando solicitado; o gerenciador reabre sozinho, com suas configurações preservadas.":
        "Update to version {versao}?\n\nOnly what changed will be downloaded. Allow the Windows prompt "
        "when it appears; the manager reopens by itself and keeps your settings.",
    "Deseja baixar e instalar a versão {versao}?\n\nO gerenciador será fechado quando o instalador "
    "abrir. Suas configurações serão preservadas. Conclua a atualização no assistente e autorize o "
    "Windows quando solicitado.":
        "Download and install version {versao}?\n\nThe manager will close when the installer opens. "
        "Your settings will be kept. Finish the update in the wizard and allow the Windows prompt "
        "when it appears.",
    "Usar o instalador completo?": "Use the full installer?",
    "{motivo}\n\nO aplicativo continua funcionando. Deseja baixar o instalador completo desta versão?":
        "{motivo}\n\nThe app still works. Download the full installer for this version?",
    "Atualização não concluída": "Update not completed",
    "Aplicativo atualizado": "App is up to date",
    "Você já está usando a versão mais recente disponível.":
        "You are already using the latest available version.",
    # Atualização: falhas
    "Não foi possível concluir a atualização. Verifique a conexão e tente novamente.":
        "The update could not be completed. Check your connection and try again.",
    "A versão informada não é válida.": "The version number is not valid.",
    "O endereço da atualização não é um endereço oficial permitido.":
        "The update address is not an allowed official address.",
    "O GitHub limitou as consultas. Tente novamente mais tarde.":
        "GitHub is limiting requests. Please try again later.",
    "Não foi possível acessar a atualização. Tente novamente mais tarde.":
        "Could not access the update. Please try again later.",
    "Não foi possível conectar ao GitHub. Verifique sua conexão e tente novamente.":
        "Could not connect to GitHub. Check your connection and try again.",
    "A resposta da atualização é maior que o esperado.": "The update response is larger than expected.",
    "A resposta do GitHub não é válida.": "The GitHub response is not valid.",
    "A versão publicada não segue o formato esperado.":
        "The published version does not follow the expected format.",
    "A atualização ainda não está disponível para download.":
        "The update is not available for download yet.",
    "O instalador oficial ou a verificação de integridade não está disponível.":
        "The official installer or its integrity check is not available.",
    "O tamanho do instalador não é válido.": "The installer size is not valid.",
    "Não foi possível interpretar os dados da atualização.": "Could not read the update data.",
    "A verificação de integridade publicada não é válida.": "The published integrity check is not valid.",
    "O download demorou mais que o esperado. Tente novamente.":
        "The download took longer than expected. Please try again.",
    "O download não corresponde ao instalador publicado.":
        "The download does not match the published installer.",
    "O download está incompleto ou falhou na verificação. Tente baixar novamente.":
        "The download is incomplete or failed verification. Please download it again.",
    "Não foi possível concluir o download. Verifique a conexão e o espaço disponível e tente novamente.":
        "The download could not be completed. Check your connection and free space, then try again.",
    "O instalador baixado não está mais disponível. Baixe novamente.":
        "The downloaded installer is no longer available. Please download it again.",
    "O instalador foi alterado após o download. Baixe novamente.":
        "The installer was changed after the download. Please download it again.",
    "A pasta de instalação não é válida.": "The installation folder is not valid.",
    "A instalação não foi iniciada. Autorize a solicitação do Windows para continuar ou tente novamente.":
        "The installation did not start. Allow the Windows prompt to continue, or try again.",
    "Os dados da atualização rápida não são válidos.": "The quick update data is not valid.",
    "Esta versão precisa do instalador completo.": "This version needs the full installer.",
    "Os termos de uso mudaram e precisam de um novo aceite.":
        "The terms of use changed and must be accepted again.",
    "Esta instalação precisa do instalador completo.": "This installation needs the full installer.",
    "O download está incompleto. Tente novamente.": "The download is incomplete. Please try again.",
    "O download falhou na verificação. Tente novamente.":
        "The download failed verification. Please try again.",
    "O servidor não ofereceu a atualização rápida.": "The server did not offer the quick update.",
    "Os arquivos da atualização ficariam sem as permissões da pasta do aplicativo.":
        "The update files would not get the permissions of the app folder.",
    "Um arquivo da atualização foi alterado após o download.":
        "An update file was changed after the download.",
    "A pasta do aplicativo contém um atalho não esperado.": "The app folder contains an unexpected link.",
    "Não foi possível trocar os arquivos do aplicativo.": "The app files could not be replaced.",
    "A pasta temporária da atualização não é válida.": "The temporary update folder is not valid.",
    "A atualização foi cancelada na autorização do Windows. Nada foi alterado.":
        "The update was cancelled at the Windows prompt. Nothing was changed.",
}
