BDO Mode Manager 1.4.3 — instalador Windows x64 para todos os usuários.

**English:** fixes the border of the selected option after changing the theme or language. From 1.4.2, update in the app; from older versions, or if the app shows *Permission denied*, close it and run `BDO-Mode-Manager-v1.4.3-Setup.exe`, under Assets. Your settings are kept. See the [English README](https://github.com/AirtonSerra/bdo-mode-manager/blob/main/README.en.md).
**Español:** corrige el borde de la opción elegida al cambiar el tema o el idioma. Desde la 1.4.2, actualiza en la propia aplicación; desde versiones anteriores, o si la aplicación muestra *Permission denied*, ciérrala y ejecuta `BDO-Mode-Manager-v1.4.3-Setup.exe`, en Assets. Se conserva tu configuración. Consulta el [README en español](https://github.com/AirtonSerra/bdo-mode-manager/blob/main/README.es.md).

## Correção em relação à 1.4.2

- **Configurações:** ao trocar o tema ou o idioma com o mouse, a opção escolhida ficava com a borda branca ou preta. Agora ela mantém a borda padrão.

**Como atualizar:** quem está na 1.4.2 atualiza pelo próprio aplicativo, sem passar pelo instalador. As versões anteriores usam o instalador completo. Se o seu aplicativo mostra o erro *Permission denied*, causado pela atualização rápida da 1.4.0 e corrigido na 1.4.2, feche-o e execute o instalador abaixo; suas configurações são mantidas.

## Novidades da 1.4.1

- **Mudança de padrão:** depois de aplicar um perfil, o aplicativo agora continua aberto e não abre mais o launcher sozinho. Se você preferia como antes, escolha **Minimizar** e **Launcher** em **Configurações → Depois de aplicar um perfil**. Quem já tinha mudado essas opções na 1.4.0 mantém a sua escolha.
- **Depois de aplicar um perfil:** escolha se o gerenciador fica aberto, minimiza ou fecha.
- **Abrir o jogo pelo seu arquivo:** além do launcher, o aplicativo pode executar o arquivo que você já usa para iniciar o jogo, como um `.bat` que define os núcleos do processador. Arquivos `.bat` e `.cmd` são abertos como administrador, com a autorização do Windows.
- **Mensagem mais clara:** ao aplicar um perfil, o aplicativo informa se o jogo será aberto, se o launcher já está aberto ou se o seu arquivo não foi encontrado.
- **Enviar feedback:** novo botão que abre o [Discord do BDO Mode Manager](https://discord.gg/v543T28Vpy).
- **Animação ao minimizar para a bandeja:** a janela encolhe até o ícone ao lado do relógio e volta a partir dele.
- **Correção:** o botão de minimizar não volta mais com a cor de destaque ao reabrir a janela.

A atualização preserva a pasta do jogo configurada e não altera o perfil aplicado.

**Para instalar, baixe somente BDO-Mode-Manager-v1.4.3-Setup.exe em Assets e execute-o.**
Não é necessário baixar ou instalar Python, DLLs, ferramentas de assinatura ou qualquer outro componente separado. Tudo que o gerenciador precisa já está incluído no instalador.
Os arquivos **Source code (zip)** e **Source code (tar.gz)** gerados pelo GitHub são destinados a desenvolvedores e não são necessários para instalar ou usar o app.

O build atual não possui assinatura digital e pode receber avisos ou bloqueios do Windows.

### Se o Windows bloquear o aplicativo

Baixe somente o instalador desta release oficial. A desativação do Controle de Aplicativo Inteligente reduz a proteção contra aplicativos desconhecidos e afeta o computador inteiro, não apenas este programa. Mantenha o antivírus e a proteção em tempo real ativados.

**Windows 11 — Controle de Aplicativo Inteligente**

1. Abra **Iniciar → Configurações → Privacidade e segurança → Segurança do Windows → Abrir Segurança do Windows**.
2. Entre em **Controle de aplicativos e navegador → Configurações do Controle de Aplicativo Inteligente**.
3. Antes de alterar, leia o aviso mostrado pelo Windows: atualizações recentes permitem reativar esse controle; versões anteriores podem exigir redefinir ou reinstalar o sistema. Se sua tela informar essa restrição, não trate a mudança como temporária.
4. Se você optar por continuar e sua versão permitir a reativação, selecione **Desativado** e execute o instalador e o aplicativo desta release.
5. Ao terminar, volte à mesma tela e reative o controle. Como esta versão não é assinada, o bloqueio pode voltar nas próximas aberturas com a proteção ativa; desativar só durante a instalação não garante a execução posterior.

O Controle de Aplicativo Inteligente não oferece uma exceção por aplicativo. Se você não quiser alterar essa proteção, aguarde uma versão assinada ou use uma máquina de teste. Consulte a [orientação oficial da Microsoft](https://support.microsoft.com/en-us/windows/security/threat-malware-protection/smart-app-control-frequently-asked-questions).

**Windows 10 — aviso do Microsoft Defender SmartScreen**

O Windows 10 não possui Controle de Aplicativo Inteligente. Se aparecer **“O Windows protegeu o computador”**, confira que o arquivo veio desta release e, se decidir executá-lo, clique em **Mais informações → Executar assim mesmo**, quando essa opção estiver disponível. Isso permite essa execução sem desligar globalmente o SmartScreen. Não use esse procedimento para ignorar uma detecção de malware ou uma restrição imposta pela sua organização. Consulte a [documentação de controles de aplicativos da Microsoft](https://support.microsoft.com/en-us/windows/security/windows-security/app-browser-control-in-the-windows-security-app).

No Windows 11, esse mesmo aviso do SmartScreen também pode aparecer separadamente do Controle de Aplicativo Inteligente.

Ao desinstalar, o gerenciador verifica a pasta do BDO configurada e remove os componentes
DXVK e o perfil quando estiverem presentes. Feche o jogo e o gerenciador antes de desinstalar.

O app precisa de acesso de gravação à pasta do jogo. O uso de DLLs de terceiros pode
infringir as regras do Black Desert Online; consulte as políticas oficiais.
