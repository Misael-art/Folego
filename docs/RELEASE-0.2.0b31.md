# Fôlego 0.2.0b31

Prévia para Linux e KDE. Corrige a instalação opcional do kernel com o
driver da Valve no Steam Deck com BigLinux. Na b30, a revisão podia ser
recusada em um sistema em bom estado. As demais funções continuam como
descritas nas [notas da b30](RELEASE-0.2.0b30.md).

**Instalar ou abrir o Fôlego mantém o kernel e o GRUB como estão.**
A troca exige revisão, confirmação única e autenticação do Polkit.

## O que mudou

- **Sem exigir a atualização completa.** A b30 pedia nenhuma atualização
  pendente e o índice local já na revisão fixada. O Pacman agora recebe o
  arquivo revisado, com SHA-256 fixado e assinatura conferida. Os índices e
  os outros pacotes ficam como estão. A instalação para se o Pacman propuser
  qualquer mudança além desse pacote.
- **O Fôlego faz o download.** A revisão mostra arquivo, origem, tamanho e
  SHA-256. A confirmação autoriza só essa transferência de 158 MB, também em
  rede sem exceção. Outros downloads seguem a regra por rede. Um arquivo já
  salvo na pasta de downloads é reaproveitado. A cópia baixada pelo Fôlego é
  descartada depois que o cache do Pacman guarda a versão verificada.
- **Uma autenticação.** Um auxiliar administrativo com lista fixa de
  operações substitui cerca de vinte pedidos de senha. Ele não recebe
  programas, opções nem destinos. O pacote passa por nova conferência de
  SHA-256 no momento em que é copiado para o cache.
- **Disco comprovado antes de virar padrão.** O kernel novo só é selecionado
  no GRUB se o initramfs tiver o driver do disco raiz (NVMe ou cartão/eMMC).
  Outro tipo de disco raiz é recusado antes da instalação.
- **Falhas mais claras.** Cancelar a senha encerra a operação sem pendência.
  Uma falha do Pacman mostra a última mensagem. A conferência de uma operação
  incerta não depende mais da margem térmica.

## Como usar

1. Conecte uma fonte estável, com pelo menos 40% de bateria, e salve o trabalho.
2. Abra **Opções → Diagnóstico → Steam Deck · driver da Valve e kernel** e
   clique em **Revisar kernel**.
3. Confira a revisão, marque a autorização, clique em **Instalar e definir
   padrão** e digite a senha em até 5 minutos.
4. Espere o recibo e reinicie quando for conveniente. Se houver problema,
   escolha a entrada anterior nas opções avançadas do GRUB. Para voltar de
   vez, use **Revisar retorno**.

Pela CLI, use `folego deck-kernel plan` e depois
`folego deck-kernel apply --confirmar ID_DA_REVISAO`.

## Validação e limites

O fluxo corrigido instalou `linux-big73` 7.3.11-10 em um Steam Deck LCD com
BigLinux, com uma autenticação e as etapas de download, proteção do retorno,
instalação e seleção confirmadas. Assinatura, imagem, initramfs, módulos da
Valve e as duas entradas do GRUB foram conferidos.

**A inicialização nesse kernel ainda não foi testada** no momento desta
publicação. Leitura da ventoinha, USB-C, áudio, rede, controles e suspensão
no kernel novo também dependem desse ensaio. O modelo OLED não foi testado.
A troca não garante o fim da limitação da CPU em 400 MHz.

Continuam valendo os requisitos de Secure Boot desativado, GRUB com padrão
salvo e menu visível, `/boot` na raiz e ausência de componentes DKMS. Uma
revisão nova do pacote exige nova conferência do Fôlego. Depois de instalado,
o kernel é atualizado pelo BigLinux junto com os demais pacotes.

## Instalação do Fôlego

Confira os quatro anexos no mesmo diretório com `sha256sum -c SHA256SUMS`.
A fonte completa inclui o wrapper e o lockfile. Extraia-a e execute
`./dev setup` e `./dev gui`. O wheel e o sdist exigem Python 3.14 e
o extra `gui` para a interface.
