# Fôlego 0.2.0b38

Agora você pode acompanhar o saldo das contas de IA, os prazos de reposição
e a presença da Dot pela bandeja do sistema. Clique em um indicador para
abrir os detalhes da conta mesmo com a Central recolhida.

## Como escolher o que aparece

1. Abra **Opções → Aparência → Indicadores da bandeja → Limites de IA**.
2. Marque **Mostrar** para ver o saldo ou o estado. Marque **Prazo** se
   quiser um segundo ícone com a contagem regressiva. Passe o ponteiro
   sobre o ícone para consultar os horários locais.
3. Para ouvir os avisos, ligue **Avisos sonoros** e marque **Alarme** na
   linha desejada. A Dot tem apenas indicação visual.

Os sete indicadores e os cinco relógios começam desligados. As escolhas
ficam salvas. Se um item não aparecer no painel, confira a área de ícones
ocultos do Plasma.

![Opções com dados de demonstração](assets/ia-opcoes.png)

## Como interpretar os indicadores

| Ícone | Leitura |
| --- | --- |
| CDX, CLD e GRK | Menor saldo percentual entre as janelas da conta indicada do Codex, Claude ou Grok. |
| CX+ | Saldo de limites adicionais do Codex, como revisão de código. Quando o provedor só informa acesso ao modelo, o ícone mostra **OK** ou **!**. |
| TKT | Tickets de reset do Codex. Quando o provedor distingue os aplicáveis, o ícone mostra quantos podem ser usados. |
| WEB | Estado do cliente local do Codex Web e prazo de bloqueio informado manualmente. |
| DOT | **ON** quando há sinal recente de tela da Dot aberta ou sessão ativa neste computador. |

Verde indica mais de 60% de saldo. Amarelo indica mais de 20% até 60%.
Vermelho indica 20% ou menos. Um saldo positivo inferior a 1% aparece como
**<1**. Os avisos acompanham a entrada na faixa de atenção, o esgotamento
e a recuperação confirmada de cada janela. Ao vencer um prazo, o Fôlego
aguarda uma nova leitura antes de indicar saldo renovado.

O traço **—** indica que falta confirmação recente. Para a Dot, o Fôlego
verifica sinais específicos do ChatGPT em execução no Linux. Depois de
dois minutos sem um sinal válido, a presença fica indeterminada. Essa
verificação local não envia mensagens, guarda conversas ou consulta
tarefas na nuvem.

![Painel de conta com dados de demonstração](assets/ia-conta.png)

## Desempenho e instalação

Os ícones usam a coleta da Central. Os relógios são atualizados localmente
e a bandeja só redesenha o que mudou. A atualização preserva os indicadores
do host e dispensa troca de kernel, alterações no GRUB e reinicialização.
Consulte o [guia da bandeja](COMPACTO.md#limites-de-ia-na-bandeja).

Reúna os quatro anexos da prévia na mesma pasta e execute
`sha256sum -c SHA256SUMS`. Para usar a fonte completa, extraia
`Folego-0.2.0b38-source.tar.gz` e execute `./dev setup` e `./dev gui`
na pasta extraída. O wheel e o sdist exigem Python 3.14 e o extra `gui`
para a interface.
