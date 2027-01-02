# Fôlego 0.2.0b39

A bandeja pode acompanhar os clientes de IA que você abriu no computador
ou manter uma lista fixa. O seletor fica em **Opções → Aparência →
Indicadores da bandeja → Limites de IA**.

## Como escolher

- **Somente ativos** é o padrão para perfis sem escolha anterior de IA.
  Ao abrir o Codex, Claude, Grok ou Codex Web, o Fôlego passa a exibir o
  cliente detectado e os prazos disponíveis. Uma conta salva ou uma cota
  recente sozinha não faz o ícone aparecer.
- **Escolha manual** mostra apenas o que você marcou. Por exemplo, marque
  **Mostrar** e **Prazo** no Codex e **Mostrar** na Dot para acompanhar
  esses três itens mesmo com os clientes fechados.

Se você já configurou indicadores de IA na b38, a atualização preserva sua
escolha manual, inclusive se desmarcou todos. Alterar uma caixa de IA ativa
o modo manual. Alternar entre os modos mantém as marcações, os alarmes e
os quatro indicadores do host como estavam.

## Como interpretar os ícones

O modo automático usa a consulta de IA existente, normalmente uma vez por
minuto. Após abrir ou fechar um cliente, aguarde a próxima leitura. O sinal
de cliente aberto vence em dois minutos. A Dot só aparece nesse modo quando
o ChatGPT informa a tela da Dot aberta ou uma sessão local ativa.

O saldo, o relógio e o clique apontam para a mesma conta aberta. Um traço
indica leitura indisponível. **0** indica esgotamento confirmado. O Codex
Web usa o prazo do seu lembrete pessoal. Pausar o monitoramento ou ativar
o Modo Auditor recolhe os indicadores automáticos de IA.

## Instalação

Reúna os quatro anexos na mesma pasta e execute `sha256sum -c SHA256SUMS`.
Para usar a fonte completa, extraia `Folego-0.2.0b39-source.tar.gz` e
execute `./dev setup` e `./dev gui` na pasta extraída. O wheel e o sdist
exigem Python 3.14 e o extra `gui` para a interface.

A atualização dispensa troca de kernel, alterações no GRUB e reinicialização.
Consulte o [guia dos indicadores](COMPACTO.md#limites-de-ia-na-bandeja).
