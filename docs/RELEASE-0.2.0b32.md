# Fôlego 0.2.0b32

Prévia para Linux e KDE. Restaura a proteção térmica no Steam Deck com o
kernel do driver da Valve. **Quem instalou esse kernel com a b31 deve
atualizar.** As demais funções continuam como descritas nas
[notas da b31](RELEASE-0.2.0b31.md).

## O que mudou

O kernel 7.3 com o driver da Valve mostra um segundo sensor de temperatura
da CPU, o `k10temp`. A b31 passou a usá-lo, mas o limite passivo do Deck
pertence só ao sensor ACPI. Sem limite para comparar, a proteção térmica
ficava desconhecida. Com isso, a b31:

- recusa cargas iniciadas por `folego session run`;
- não calcula o alívio térmico;
- bloqueia **Revisar retorno**, que devolve o kernel anterior.

A b32 mantém no Steam Deck o sensor que tem o limite. Outros computadores
continuam com o sensor da CPU. Se o limite não puder ser comprovado, a
proteção continua desconhecida e a carga é recusada.

Depois de atualizar, o Fôlego pede cerca de 40 segundos de frequência e
temperatura estáveis antes de liberar cargas.

## Validação e limites

O kernel `7.3.11-10-big` iniciou em um Steam Deck LCD com BigLinux, com
`steamdeck` e `steamdeck_hwmon` associados. Rede, vídeo, áudio e entradas
foram reconhecidos, sem serviços em falha. Os sensores ACPI e `k10temp`
diferiram em menos de 1 °C em repouso. A comparação sob carga não foi feita.

**Neste aparelho, o controlador sinaliza ventoinha anormal, mas ela girou.**
O driver mostrou até 893 RPM após um aquecimento breve e 0 RPM com o aparelho
frio, sempre com o aviso de falha ativo. O motivo do aviso não foi
determinado. Enquanto ele estiver ativo, o Fôlego não mostra a rotação e
informa que o sensor indicou falha. Se esse aviso aparecer, confira se sai ar
pela grade superior com o aparelho morno. Se a ventoinha não girar, desligue-o.

Som audível, controles físicos, dock e suspensão não foram testados no
kernel novo. O modelo OLED não foi testado. A troca de kernel não garante o
fim da limitação da CPU em 400 MHz.

## Instalação

Confira os quatro anexos no mesmo diretório com `sha256sum -c SHA256SUMS`.
A fonte completa inclui o wrapper e o lockfile. Extraia-a e execute
`./dev setup` e `./dev gui`. O wheel e o sdist exigem Python 3.14 e
o extra `gui` para a interface.
