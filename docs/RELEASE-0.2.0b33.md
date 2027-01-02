# Fôlego 0.2.0b33

Prévia para Linux e KDE. Corrige o aviso de falha da ventoinha no Steam Deck
com o kernel do driver da Valve. As demais funções continuam como descritas
nas [notas da b32](RELEASE-0.2.0b32.md).

## O que mudou

O controlador do Deck tem um sinal próprio de ventoinha anormal, sem critério
documentado. Ele também fica ativo com a ventoinha parada em repouso. A b32
tratava esse sinal como falha e escondia a rotação.

A b33 mostra a rotação medida e registra o sinal no histórico. Ele só vira
falha nestes casos:

- 60 °C ou mais por 60 segundos com o sinal ativo;
- 85 °C ou mais com o sinal ativo, de imediato;
- sinal ativo sem leitura válida de temperatura ou de rotação.

O histórico gravado por versões anteriores continua legível.

## Validação e limites

Os limites vêm de cerca de meia hora de uso leve em um Steam Deck LCD com
BigLinux e o kernel `7.3.11-10-big`. O uso sob carga prolongada não foi medido.

**O sinal não é apenas um engano.** Neste aparelho, ele esteve ativo em todas
as 30 amostras analisadas com a CPU no piso de 400 MHz, também com a ventoinha
acima de 2.000 RPM. Em repouso, apareceu ainda com a CPU livre. A causa do piso
não foi determinada, e esta versão não o corrige. O registro do sinal serve
para essa investigação.

Se o aparelho esquentar, confira se sai ar pela grade superior. Se a ventoinha
não girar, desligue-o. O Fôlego não controla a ventoinha.

Som audível, controles físicos, dock e suspensão não foram testados no kernel
novo. O modelo OLED não foi testado.

## Instalação

Confira os quatro anexos no mesmo diretório com `sha256sum -c SHA256SUMS`.
A fonte completa inclui o wrapper e o lockfile. Extraia-a e execute
`./dev setup` e `./dev gui`. O wheel e o sdist exigem Python 3.14 e
o extra `gui` para a interface.
