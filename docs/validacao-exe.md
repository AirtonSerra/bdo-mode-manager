# Verificações pendentes para a próxima geração do executável

Solicitado pelo usuário: revisar a limpeza da pasta do BDO quando o `.exe` for gerado.
Não publicar nem testar remoção sobre a instalação real do jogo como parte do build.
Usar uma instalação isolada ou máquina de teste e dados de usuário separados.

## Desinstalação — issue #4

- [x] Compilar o instalador 1.3.0 com Inno Setup 6.7.3 e conferir seu SHA-256.
- [x] Instalar por cima da 1.3.0 oficial, com autorização do Windows: arquivos iguais aos do build,
      configuração mantida e jogo intocado.
- [x] Liberar o aceite somente depois de rolar os termos até o fim.
- [x] Conferir boas-vindas e termos em português, inglês e espanhol.
- [ ] Aplicar um perfil com a opção de abrir o launcher ligada, na edição da Pearl Abyss e na do Steam.
- [x] Minimizar para a bandeja, reabrir pelo ícone e fechar pelo menu (pelo código-fonte).
- [ ] Configurar uma pasta BDO de teste com `bin64` e os três componentes conhecidos.
- [x] Desinstalar e confirmar que `dxvk.conf`, `d3d11.dll` e `dxgi.dll` são apagados quando presentes,
      e que saem a pasta do app, os atalhos e o registro em Aplicativos do Windows.
- [x] Confirmar que outros arquivos e DLLs permanecem intactos.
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

## Atualização rápida

- [x] Trocar os arquivos de um build por outro com o app em execução e abrir a versão nova
      (pasta isolada, sem elevação nem rede).
- [ ] Atualizar uma instalação em Arquivos de Programas: autorização do Windows, reabertura
      sem privilégios de administrador e versão correta em Aplicativos do Windows.
- [ ] Cancelar a autorização e confirmar que nada mudou.
- [ ] Baixar os trechos de uma release real e conferir o caso sem conexão.
- [ ] Desinstalar depois de uma atualização rápida e confirmar que a pasta do app some.

As verificações marcadas em instalação e desinstalação foram feitas em 2027-01-01 com um instalador
local, a pedido do usuário e com a autorização dele no Windows. As demais continuam pendentes.
