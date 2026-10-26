# Semi Batata: adaptacao do SEMIPOTATO.nip

Arquivo convertido: `game_modes/Semi Batata/dxvk.conf`.
Estado: adaptacao parcial validada em jogo pelo usuario em 26/10/2026 com LOD +3.0.
O usuario aprovou o resultado visual. Nao ha equivalencia garantida para todos os
controles exclusivos do driver NVIDIA.
O aplicativo descobre automaticamente a nova pasta de perfil no checkout.

## Conversao

| Origem NVIDIA | Destino DXVK | Limite |
| --- | --- | --- |
| LOD Bias, ID 7573135, valor 24 (0x18) = +3.0 | `d3d11.samplerLodBias = 3.0` | Mesmo valor numerico do NIP; soma ao bias do jogo no DXVK. Aceito pela DLL modificada incluida. Nao garante imagem identica ao driver NVIDIA. |
| Negative LOD bias = 0 (permitir) | `d3d11.clampNegativeLodBias = False` | Correspondencia de intencao. |
| Anisotropic filtering mode = 0 (aplicacao) | `d3d11.samplerAnisotropy = -1` | Nao forca AF desligado; preserva controle do jogo. |
| Vertical Sync = 138504007 (0x08416747, desligado) | `dxgi.syncInterval = 0` | Desliga VSync na apresentacao DXGI. |
| Maximum pre-rendered frames = 1 | `dxgi.maxFrameLatency = 1` | Aproximacao: os controles de fila nao sao identicos. |

Nao ha conversao direta para os controles NVIDIA de qualidade de filtragem
(valor 20, high performance), otimizacoes trilinear/anisotropicas, LOD automatico
para SGSSAA, gamma de AA, modos de AA e supersampling de transparencia, energia,
taxa de atualizacao preferida, G-SYNC/VRR, smooth AFR, threaded optimization e
triple buffering. O controle de tearing do driver nao foi mapeado isoladamente.
A configuracao sem nome (ID 541081465) foi omitida por falta de semantica verificada.
Os executaveis listados no NIP nao sao configuracoes de dxvk.conf: o app aplica
o arquivo ao bin64 do jogo. Opcoes sem equivalente foram omitidas mesmo quando
seus valores representam padroes do driver.

Nao foram importadas as otimizacoes experimentais dos outros perfis: elas nao
constam no NIP. Tambem nao se inferiu que AA mode ou transparencia equivalem a
desativar todo MSAA, nem se adicionou limite de tessellation.

## Verificacao da DLL incluida

Em 26/10/2026, a inspecao estatica de `bin64/d3d11.dll` encontrou a string
`v2.4.1+` e o simbolo COFF `D3D11Options::D3D11Options`. A leitura de
`samplerLodBias` grava o membro no deslocamento 0x10. No mesmo construtor,
as instrucoes nos RVAs 0x309db e 0x309e8 carregam os limites -2.0 e
100000.0, antes da gravacao final desse membro em 0x30a02.
Isso difere do codigo upstream v2.4.1, cujo limite superior e 1.0.
O perfil foi corrigido de +1.0 para +3.0 com base nessa verificacao.
Nenhuma DLL foi alterada nesta correcao.
SHA-256 da DLL inspecionada:
`CB2CA3771EC676B73CF768A110BB743A1C642A6419CE369FE43F07F6DFD978B9`.

A aplicacao preserva DLLs que ja existem no jogo. Se o jogo estiver usando
outra versao, especialmente upstream, o LOD pode continuar limitado a +1.0.
Conferir a DLL efetivamente carregada e o log antes de concluir a comparacao.

## Validacao pendente para inclusao definitiva

- Confirmar no jogo a DLL efetivamente carregada; o nome do fork nao foi identificado.
- Conferir o log do DXVK e comparar texturas, aliasing, estabilidade e frametimes
  no mesmo cenario com Normal, Semi Batata e Batata.
- Ajustar o LOD somente dentro dos limites comprovados da versao distribuida.
- Nome, descricao e documentacao integrados; perfil incluido no build e no pacote legado.

## Referencias

- [Tabela do NVIDIA Profile Inspector](https://github.com/Orbmu2k/nvidiaProfileInspector/blob/master/nvidiaProfileInspector/CustomSettingNames.xml)
- [Definicoes NVAPI](https://github.com/NVIDIA/nvapi/blob/main/NvApiDriverSettings.h)
- [Configuracao oficial DXVK](https://github.com/doitsujin/dxvk/blob/master/dxvk.conf)
- [Construtor D3D11Options upstream v2.4.1](https://github.com/doitsujin/dxvk/blob/v2.4.1/src/d3d11/d3d11_options.cpp)
