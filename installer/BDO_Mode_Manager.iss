#ifndef AppVersion
  #error AppVersion deve ser informado pelo script de build.
#endif
#ifndef BuildDir
  #define BuildDir "..\dist\BDO Mode Manager"
#endif
#ifndef OutputDir
  #define OutputDir "..\dist"
#endif

[Setup]
AppId={{63B39355-DF23-493A-A42B-C757AA533DC0}
AppName=BDO Mode Manager
AppVersion={#AppVersion}
AppPublisher=Salazas Corp
VersionInfoCompany=Salazas Corp
VersionInfoVersion={#AppVersion}.0
VersionInfoProductVersion={#AppVersion}
DefaultDirName={autopf}\BDO Mode Manager
UsePreviousAppDir=yes
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename=BDO-Mode-Manager-v{#AppVersion}-Setup
SetupIconFile=..\assets\bdo-mode-manager-spirit-outline.ico
WizardImageFile=..\assets\bdo-mode-manager-spirit-outline.png
WizardSmallImageFile=..\assets\bdo-mode-manager-spirit-outline.png
WizardImageBackColor=clWhite
WizardSmallImageBackColor=clWhite
UninstallDisplayIcon={app}\BDO Mode Manager.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
AppMutex=Local\BDOModeManager.SingleInstance
; Só pergunta o idioma quando o do Windows não tem tradução.
ShowLanguageDialog=auto

; O primeiro idioma vale para Windows sem tradução. Cada um usa idiomas\<código>.isl.
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl,idiomas\en.isl"
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl,idiomas\pt.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl,idiomas\es.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:AtalhoAreaTrabalho}"

[Files]
Source: "{#BuildDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Os avisos também vêm em BuildDir; esta linha permite extraí-los na página de aceite.
Source: "AVISO-DE-USO*.txt"; DestDir: "{app}"; Flags: ignoreversion

[UninstallDelete]
; Sobras de atualizações rápidas ainda em uso quando foram trocadas.
Type: filesandordirs; Name: "{app}\atualizacao-*"

[Icons]
Name: "{autoprograms}\BDO Mode Manager"; Filename: "{app}\BDO Mode Manager.exe"; WorkingDir: "{app}"; AppUserModelID: "BDOModeManager.App"
Name: "{autodesktop}\BDO Mode Manager"; Filename: "{app}\BDO Mode Manager.exe"; WorkingDir: "{app}"; Tasks: desktopicon; AppUserModelID: "BDOModeManager.App"

[Run]
Filename: "{app}\BDO Mode Manager.exe"; Description: "{cm:AbrirApp}"; Flags: nowait postinstall skipifsilent

[Code]
const
  SB_VERT = 1;
  SIF_TUDO = $17;

type
  TBarraRolagem = record
    cbSize: UINT;
    fMask: UINT;
    nMin: Integer;
    nMax: Integer;
    nPage: UINT;
    nPos: Integer;
    nTrackPos: Integer;
  end;

var
  PaginaAviso: TWizardPage;
  Aceite: TNewRadioButton;
  NaoAceite: TNewRadioButton;
  Termos: TNewMemo;
  Orientacao: TNewStaticText;
  TimerAviso: UINT_PTR;
  LeituraConcluida: Boolean;
  ArquivosApp: TArrayOfString;


function SetTimer(hWnd: HWND; nIDEvent: UINT_PTR; uElapse: UINT;
  lpTimerFunc: UINT_PTR): UINT_PTR;
  external 'SetTimer@user32.dll stdcall';
function KillTimer(hWnd: HWND; nIDEvent: UINT_PTR): BOOL;
  external 'KillTimer@user32.dll stdcall';
function GetScrollInfo(hWnd: HWND; nBar: Integer; var lpsi: TBarraRolagem): BOOL;
  external 'GetScrollInfo@user32.dll stdcall';

procedure PararTimerAviso;
begin
  if TimerAviso <> 0 then begin
    KillTimer(0, TimerAviso);
    TimerAviso := 0;
  end;
end;

function TermosNoFim: Boolean;
var
  Barra: TBarraRolagem;
begin
  Barra.cbSize := 28;
  Barra.fMask := SIF_TUDO;
  // Sem barra de rolagem, o texto inteiro já está visível.
  if GetScrollInfo(Termos.Handle, SB_VERT, Barra) then
    Result := (Barra.nMax <= 0) or (Barra.nPos + Barra.nPage > Barra.nMax)
  else
    Result := True;
end;

procedure AtualizarAviso;
begin
  if WizardForm.CurPageID <> PaginaAviso.ID then Exit;
  // Depois de chegar ao fim, o usuário pode voltar o texto sem perder a liberação.
  if not LeituraConcluida then LeituraConcluida := TermosNoFim;
  Aceite.Enabled := LeituraConcluida;
  if LeituraConcluida then begin
    Orientacao.Caption := CustomMessage('AvisoMarque');
    PararTimerAviso;
  end else
    Orientacao.Caption := CustomMessage('AvisoRole');
  WizardForm.NextButton.Enabled := LeituraConcluida and Aceite.Checked;
end;

procedure TimerAvisoProc(hWnd: HWND; uMsg: UINT; idEvent: UINT_PTR; dwTime: DWORD);
begin
  AtualizarAviso;
end;

procedure AceiteAlterado(Sender: TObject);
begin
  AtualizarAviso;
end;

function InitializeSetup: Boolean;
begin
  // Instalação silenciosa não pode ignorar o aviso nem o aceite explícito.
  Result := not WizardSilent;
  if not Result then
    Log('Instalação cancelada: o aviso de riscos exige leitura e aceite na interface.');
end;

procedure InitializeWizard;
var
  Destaque: TNewStaticText;
  Conteudo: AnsiString;
  Paragrafos: String;
begin
  // Mantém o ícone quadrado e centralizado, sem esticar na faixa lateral.
  with WizardForm.WizardBitmapImage do begin
    Top := Top + (Height - Width) div 2;
    Height := Width;
  end;
  with WizardForm.WizardBitmapImage2 do begin
    Top := Top + (Height - Width) div 2;
    Height := Width;
  end;
  WizardForm.Caption := FmtMessage(CustomMessage('TituloJanela'), ['{#AppVersion}']);
  WizardForm.WelcomeLabel1.Caption := CustomMessage('BoasVindasTitulo');
  WizardForm.WelcomeLabel2.Caption := CustomMessage('BoasVindasTexto');
  PaginaAviso := CreateCustomPage(wpWelcome, CustomMessage('AvisoTitulo'),
    CustomMessage('AvisoDescricao'));

  Destaque := TNewStaticText.Create(PaginaAviso);
  Destaque.Parent := PaginaAviso.Surface;
  Destaque.SetBounds(0, 0, PaginaAviso.SurfaceWidth, ScaleY(40));
  Destaque.AutoSize := False;
  Destaque.WordWrap := True;
  Destaque.Font.Style := [fsBold];
  Destaque.Font.Color := clRed;
  Destaque.Caption := CustomMessage('AvisoDestaque');

  Termos := TNewMemo.Create(PaginaAviso);
  Termos.Parent := PaginaAviso.Surface;
  Termos.SetBounds(0, ScaleY(44), PaginaAviso.SurfaceWidth,
    PaginaAviso.SurfaceHeight - ScaleY(134));
  Termos.ReadOnly := True;
  Termos.ScrollBars := ssVertical;
  Termos.WordWrap := True;
  ExtractTemporaryFile(CustomMessage('AvisoArquivo'));
  if not LoadStringFromFile(ExpandConstant('{tmp}\') + CustomMessage('AvisoArquivo'), Conteudo) then
    RaiseException('Não foi possível carregar o aviso de riscos.');
  Paragrafos := UTF8Decode(Conteudo);
  // TMemo do Windows exige CRLF para preservar os parágrafos.
  StringChangeEx(Paragrafos, #13#10, #10, True);
  StringChangeEx(Paragrafos, #10, #13#10, True);
  Termos.Text := Paragrafos;

  Orientacao := TNewStaticText.Create(PaginaAviso);
  Orientacao.Parent := PaginaAviso.Surface;
  Orientacao.SetBounds(0, PaginaAviso.SurfaceHeight - ScaleY(84),
    PaginaAviso.SurfaceWidth, ScaleY(26));
  Orientacao.AutoSize := False;
  Orientacao.WordWrap := True;

  Aceite := TNewRadioButton.Create(PaginaAviso);
  Aceite.Parent := PaginaAviso.Surface;
  Aceite.SetBounds(0, PaginaAviso.SurfaceHeight - ScaleY(54),
    PaginaAviso.SurfaceWidth, ScaleY(26));
  Aceite.Caption := CustomMessage('AvisoAceito');
  Aceite.Checked := False;
  Aceite.OnClick := @AceiteAlterado;

  NaoAceite := TNewRadioButton.Create(PaginaAviso);
  NaoAceite.Parent := PaginaAviso.Surface;
  NaoAceite.SetBounds(0, PaginaAviso.SurfaceHeight - ScaleY(26),
    PaginaAviso.SurfaceWidth, ScaleY(26));
  NaoAceite.Caption := CustomMessage('AvisoNaoAceito');
  NaoAceite.Checked := True;
  NaoAceite.OnClick := @AceiteAlterado;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  PararTimerAviso;
  // Preserva Instalar e Concluir nas páginas nativas.
  if (CurPageID <> wpReady) and (CurPageID <> wpFinished) then
    WizardForm.NextButton.Caption := CustomMessage('Avancar');
  if CurPageID = PaginaAviso.ID then begin
    Aceite.Checked := False;
    NaoAceite.Checked := True;
    // O foco no texto permite rolar também pelo teclado.
    WizardForm.ActiveControl := Termos;
    AtualizarAviso;
    if not LeituraConcluida then begin
      TimerAviso := SetTimer(0, 0, 200, CreateCallback(@TimerAvisoProc));
      if TimerAviso = 0 then
        RaiseException('Não foi possível acompanhar a leitura do aviso.');
    end;
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = PaginaAviso.ID) or (CurPageID = wpReady) then
    Result := LeituraConcluida and Aceite.Checked;
end;

procedure DeinitializeSetup;
begin
  PararTimerAviso;
end;

// A atualização rápida pode ter criado arquivos que o desinstalador não registrou.
procedure RemoverArquivosDaLista;
var
  I: Integer;
  Nome, Pasta: String;
begin
  for I := 0 to GetArrayLength(ArquivosApp) - 1 do begin
    Nome := Trim(ArquivosApp[I]);
    if (Nome = '') or (Pos('..', Nome) > 0) or (Pos(':', Nome) > 0) or
      (Nome[1] = '/') or (Nome[1] = '\') then Continue;
    StringChangeEx(Nome, '/', '\', True);
    DeleteFile(ExpandConstant('{app}\') + Nome);
    Pasta := ExtractFileDir(Nome);
    while (Pasta <> '') and RemoveDir(ExpandConstant('{app}\') + Pasta) do
      Pasta := ExtractFileDir(Pasta);
  end;
  RemoveDir(ExpandConstant('{app}'));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Codigo: Integer;
  Mensagem: String;
begin
  if CurUninstallStep = usPostUninstall then RemoverArquivosDaLista;
  if CurUninstallStep <> usUninstall then Exit;
  LoadStringsFromFile(ExpandConstant('{app}\arquivos-instalados.txt'), ArquivosApp);
  // Executa depois da confirmacao, antes de apagar o gerenciador e seus componentes.
  while True do begin
    if not Exec(ExpandConstant('{app}\BDO Mode Manager.exe'),
      '--uninstall-cleanup', ExpandConstant('{app}'), SW_HIDE,
      ewWaitUntilTerminated, Codigo) then
      RaiseException(CustomMessage('LimpezaNaoIniciou'));
    if Codigo = 0 then Exit;
    case Codigo of
      2: Mensagem := CustomMessage('LimpezaJogoAberto');
      3: Mensagem := CustomMessage('LimpezaAppAberto');
    else
      Mensagem := CustomMessage('LimpezaFalhou');
    end;
    if UninstallSilent then RaiseException(Mensagem);
    if MsgBox(Mensagem, mbError, MB_RETRYCANCEL) <> IDRETRY then Abort;
  end;
end;
