BDO Mode Manager 1.4.0 — instalador Windows x64 para todos os usuários.

**English:** now available in English and Spanish. Download `BDO-Mode-Manager-v1.4.0-Setup.exe` under Assets; see the [English README](https://github.com/AirtonSerra/bdo-mode-manager/blob/main/README.en.md).
**Español:** ahora disponible en inglés y español. Descarga `BDO-Mode-Manager-v1.4.0-Setup.exe` en Assets; consulta el [README en español](https://github.com/AirtonSerra/bdo-mode-manager/blob/main/README.es.md).

## Novidades em relação à 1.3.0

- **Três idiomas:** aplicativo, instalador e instruções em português, inglês e espanhol. O idioma segue o do Windows e pode ser trocado nas configurações.
- **Aba Configurações:** tema claro, escuro ou igual ao Windows, idioma, procura de atualizações ao abrir e as opções abaixo.
- **Abrir o launcher:** depois de aplicar um perfil, o aplicativo abre o launcher do Black Desert, se o jogo e o launcher estiverem fechados. Funciona também com a versão da Steam. Vem ligado; pode ser desligado nas configurações.
- **Minimizar depois de aplicar um perfil:** vem ligado; pode ser desligado nas configurações.
- **Minimizar para a bandeja:** opção para deixar o aplicativo só ao lado do relógio do Windows. Vem desligada.
- **Atualização rápida:** a partir desta versão, as próximas atualizações podem baixar só os arquivos que mudaram, sem passar pelo instalador. Para chegar à 1.4.0, ainda é usado o instalador completo.
- **Visual renovado:** novos ícones de perfil, abas, tema claro mais legível e janelas que abrem sem piscar.
- **Original como os demais perfis:** aplicado com um clique e destacado quando está ativo.
- **Instalador:** o aceite é liberado ao rolar os termos até o fim, sem a espera de 15 segundos.

A atualização preserva a pasta do jogo configurada e não altera o perfil aplicado.

**Para instalar, baixe somente BDO-Mode-Manager-v1.4.0-Setup.exe em Assets e execute-o.**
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
