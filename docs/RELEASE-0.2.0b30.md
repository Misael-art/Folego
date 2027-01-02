# Fôlego 0.2.0b30

Prévia para Linux e KDE. O Steam Deck LCD ganha duas visões para
investigar quedas de frequência. O Fôlego também pode identificar a
falta do driver da Valve e, a pedido do usuário, preparar outra opção
de inicialização no BigLinux.

**Instalar ou abrir o Fôlego mantém o kernel e o GRUB como estão.**
Nenhuma opção persiste autorização para uma troca futura. A ventoinha,
a potência e os limites de frequência continuam sob o controle do host.

## Como investigar uma queda

Abra **Opções → Diagnóstico → Gráficos do host**. Clique no gráfico ou
use as setas para comparar a mesma leitura nas diferentes visões.
Também é possível selecionar um registro crítico em **Auditoria → Gráficos**.

- **APU e núcleos** mostra frequência da CPU, temperatura do núcleo
  mais quente e potência média da APU. No ponto selecionado, confira
  os quatro clocks e os sinais de potência, temperatura ou corrente da
  AMD. O marcador de proximidade compara eventos em até 30 segundos
  da entrada na faixa de 400 MHz. Proximidade não estabelece a causa.
  A ausência de um sinal em uma amostra não descarta uma proteção
  externa, um evento entre leituras ou um problema de refrigeração.
- **Resposta do KDE** compara frequência, entrega da CPU em relação ao
  nominal e resposta do KWin pelo D-Bus. O detalhe separa o atraso da
  interface. A resposta do compositor pode aparecer só em alguns pontos
  quando o histórico está ativo. Uma leitura antiga não preenche uma lacuna.
- **Refrigeração** e **USB-C e bateria** mantêm os
  [critérios da b29](RELEASE-0.2.0b29.md). A potência da APU, a potência
  negociada com o carregador e o fluxo da bateria são grandezas distintas.

No Jupiter com a GPU integrada ativa, o Fôlego lê apenas quadros
[Van Gogh v2.4](https://github.com/torvalds/linux/blob/v6.18/drivers/gpu/drm/amd/pm/swsmu/smu11/vangogh_ppt.c#L1736-L1805)
recentes. Compara os [bits do chip](https://github.com/torvalds/linux/blob/v6.18/drivers/gpu/drm/amd/pm/swsmu/inc/pmfw_if/smu11_driver_if_vangogh.h#L144-L154)
com a [representação comum da AMD](https://github.com/torvalds/linux/blob/v6.18/drivers/gpu/drm/amd/pm/swsmu/inc/amdgpu_smu.h#L42-L78).
Bits incompatíveis deixam o motivo indeterminado. O cálculo
[CPPC](https://docs.kernel.org/admin-guide/acpi/cppc_sysfs.html) usa
a mediana das razões entre os deltas dos contadores de entrega e
referência nas oito CPUs, corrigidas pela razão entre desempenho de
referência e nominal. Exige duas leituras válidas em até 15 segundos.
Um valor de 14% expressa uma proporção do desempenho nominal, diferente
de ocupação da CPU. Essas medições independem do driver do controlador.

A consulta opcional da APU tem limite de espera de 90 ms. Leituras
demoradas ou indisponíveis espaçam as tentativas em até 60 segundos.
No piso de frequência, a coleta adaptativa espaça inventários de processos
e tmpfs em 45 segundos. A auditoria adia inventários de pacotes, serviços,
discos e outros levantamentos. As métricas, os incidentes e a última
referência confirmada continuam disponíveis. A cobertura parcial é indicada.
A redução de custo não fecha aplicativos nem desativa proteções térmicas.

## Driver da Valve e kernel opcional

1. Abra **Opções → Diagnóstico → Steam Deck · driver da Valve e kernel**.
   A consulta verifica modelo, dispositivo ACPI `VLV0100`, associação do
   controlador e suporte no kernel ativo. A falta de RPM isoladamente
   não justifica trocar o kernel. Se o suporte existe e falta a associação,
   investigue o carregamento dos módulos e o journal.
2. Quando o suporte está ausente, use **Revisar kernel**. Confira o alvo,
   a entrada de retorno, o tamanho e a origem. Salve o trabalho e prepare
   uma cópia independente, além de um meio de recuperação do sistema.
   Mantenha alimentação externa estável e ventilação livre. Aguarde
   pelo menos 40% de bateria sem descarga e condições estáveis do host.
3. Para prosseguir, marque a autorização e clique em **Instalar e definir
   padrão**. Se o pacote compatível já estiver presente, a revisão pode
   oferecer apenas **Definir padrão**. A revisão expira em dez minutos.
   O Polkit pode pedir autenticação em mais de uma etapa. O Fôlego
   continua sem privilégios administrativos.
4. Espere o recibo. O assistente verifica a entrada atual, protege o
   retorno, usa o Pacman e os ganchos da distribuição, confere ambas
   as imagens, a raiz, o conteúdo dos initramfs e os módulos `steamdeck`
   e `steamdeck_hwmon`. Só então seleciona o ID da entrada avançada do
   kernel novo e relê a escolha pelo GRUB. Preserva a ordem UEFI e
   não edita `grub.cfg` diretamente.
5. Se o resultado estiver incerto, **não reinicie nem repita a operação**.
   Use **Consultar → Conferir com Polkit**. A conferência lê o estado
   sem repetir gravações no sistema. Se não for possível comprová-lo,
   revise o Pacman, o menu e as imagens com assistência na sessão aberta.
6. Depois da confirmação, reinicie manualmente quando for conveniente.
   Confira o kernel em uso, o driver, RPM e USB-C. Teste com uso leve
   rede, áudio, tela, carregamento e controles. Caso necessário, escolha
   o kernel anterior nas opções avançadas do GRUB. No Fôlego, use
   **Revisar retorno** e **Restaurar padrão** para voltar à entrada
   preservada. Uma alteração externa do padrão bloqueia a sobrescrita.
   A recuperação mantém ambos os kernels.

### Compatibilidade desta prévia

A revisão atende a Steam Deck Valve identificado como Jupiter ou Galileo
com o controlador comprovado, BigLinux x86-64 em UEFI, GRUB prioritário
com `GRUB_DEFAULT=saved`, menu com tempo de escolha e `/boot` na raiz.
Exige Secure Boot já desativado. A ferramenta não o altera. A validação
de sensores e gráficos no equipamento alvo é específica do Jupiter.
Compatibilidade física do novo kernel, inicialização, rotação e contrato
USB-C dependem de ensaio posterior no equipamento. A troca não garante
eliminar a limitação da CPU.

O alvo revisado é o [pacote estável do BigLinux](https://packages.biglinux.com.br/biglinux-stable/x86_64/)
`linux-big73-7.3.11-10-x86_64.pkg.tar.zst`, com 157.577.123 bytes,
kernel `7.3.11-10-big` e SHA-256
`c3abd9b12122ccfb2bc43316173e66cd4dd892d8497181a186e7b452978dc106`.
A [receita da distribuição](https://github.com/biglinux/big-kernel/blob/8c097fc356c856a894277321351bb39bb76979f5/linux-big73/PKGBUILD#L394-L417)
mantém uma imagem distinta do kernel Manjaro e inclui o
[driver específico](https://github.com/biglinux/big-kernel/blob/8c097fc356c856a894277321351bb39bb76979f5/linux-big73/0001-steam-deck.patch).
Outro pacote, catálogo divergente, atualização pendente, dependências extras,
DKMS pendente ou [política de assinatura](https://man.archlinux.org/man/pacman.conf.5.en)
insuficiente impedem a instalação. Faça a manutenção completa da distribuição
separadamente. Uma revisão nova do pacote exige nova conferência do Fôlego.

Acima de 70 MB o download é manual por padrão. Quando o catálogo estiver
compatível, o usuário pode preparar o cache `/var/cache/pacman/pkg`
com `sudo pacman -Sw biglinux-stable/linux-big73=7.3.11-10`. Esse passo
[só baixa o pacote](https://man.archlinux.org/man/pacman.8.en).
Na rede com exceção, o assistente verifica a autorização antes de baixar.
O Pacman exige assinatura confiável na instalação, feita em processo
isolado da rede. A reserva participante estima 2 GiB de RAM e 2 GiB
em disco além da margem de segurança. O Modo Auditor bloqueia alterações.

### CLI

```bash
folego deck-kernel status --json
folego deck-kernel plan
folego deck-kernel apply --confirmar ID_DA_REVISAO
folego deck-kernel reconcile --confirmar ID_DA_OPERACAO
folego deck-kernel plan-restore
```

Cada linha corresponde a uma decisão separada. Use `apply` apenas com
o código emitido pela revisão desejada. `reconcile` serve exclusivamente
para uma operação incerta. O recibo privado fica em `deck-kernel.json`
no diretório de estado do Fôlego.

## Instalação do Fôlego

Confira os quatro anexos no mesmo diretório com `sha256sum -c SHA256SUMS`.
A fonte completa inclui o wrapper e o lockfile. Extraia-a e execute
`./dev setup` e `./dev gui`. O wheel e o sdist exigem Python 3.14 e
o extra `gui` para a interface.
