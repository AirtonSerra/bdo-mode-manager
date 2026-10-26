# Verificações pendentes para a próxima geração do executável

Solicitado pelo usuário: revisar a limpeza da pasta do BDO quando o `.exe` for gerado.
Não publicar nem testar remoção sobre a instalação real do jogo como parte do build.
Usar uma instalação isolada ou máquina de teste e dados de usuário separados.

## Desinstalação — issue #4

- [x] Compilar o instalador 1.3.0 com Inno Setup 6.7.3 e conferir seu SHA-256.
- [ ] Instalar em um ambiente de teste.
- [ ] Configurar uma pasta BDO de teste com `bin64` e os três componentes conhecidos.
- [ ] Desinstalar pelo Windows e confirmar que `dxvk.conf`, `d3d11.dll` e `dxgi.dll`
      são apagados quando presentes, incluindo uma instalação antiga sem registro.
- [ ] Confirmar que outros arquivos e DLLs permanecem intactos.
- [ ] Repetir com componentes ausentes e pasta do jogo já removida.
- [ ] Verificar que jogo ou gerenciador abertos impedem a limpeza e permitem nova tentativa.
- [ ] Simular falta de permissão e configuração inválida; a desinstalação deve parar,
      sem declarar conclusão, e preservar o aplicativo para tentar novamente.
- [ ] Conferir configurações de outros perfis Windows e a configuração legada ao lado
      do executável, sem usar dados reais do usuário no teste.

## Atualização — issue #2, opção 2

- [ ] Conferir `VERSION` incluído no bundle e correspondência com a versão do instalador.
- [ ] Confirmar consulta automática e manual sem bloquear a interface.
- [ ] Verificar ausência de atualização, versão mais recente e indisponibilidade de rede.
- [ ] Validar download e rejeição de pacote incompleto ou checksum incorreto.
- [ ] Verificar que o aplicativo continua aberto se a autorização do Windows for cancelada.
- [ ] Atualizar uma instalação de teste em uma pasta personalizada e confirmar que a
      pasta é reutilizada e o caminho/configuração do BDO permanece salvo.
- [ ] Concluir o assistente interativo e verificar abertura da versão nova e dos quatro perfis.
- [ ] Confirmar que uma atualização não chama a limpeza de desinstalação nem reaplica
      qualquer perfil no jogo.

As verificações de instalação, elevação e desinstalação ainda não foram executadas
com um instalador compilado nesta sessão.
