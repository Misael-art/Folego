# Fôlego 0.2.0b29

Prévia para Linux e KDE de 30 de dezembro de 2026. Compare quedas de
frequência da CPU com refrigeração, alimentação externa e bateria, ao
vivo e no histórico. O diagnóstico é local e somente de leitura.

## Onde consultar

Abra **Opções → Diagnóstico → Gráficos do host** ou **Disco → Saúde do
host → Ver gráficos**. No seletor ao lado dos registros, escolha a visão.

| Visão | Séries alinhadas no tempo |
| --- | --- |
| Visão geral | Frequência da CPU, temperatura e uso da CPU |
| Refrigeração | Frequência da CPU, temperatura e rotação da ventoinha |
| USB-C e bateria | Frequência da CPU, potência negociada e carga da bateria |

Clique no gráfico ou use as setas para inspecionar uma leitura. Mudar
de visão preserva a seleção e a imagem fixada. **Voltar ao vivo** retoma
as atualizações. Para comparar cinco minutos antes e depois de um evento,
escolha um marcador ou selecione o registro em **Auditoria → Gráficos**.

## O que significam as leituras

- **Ventoinha.** No Steam Deck LCD (Jupiter), o Fôlego procura o tacômetro
  do controlador interno. Uma indicação de falha invalida a rotação e
  aparece como um traço no alto da faixa. Uma leitura válida de 0 RPM
  fica na base. Três ou mais leituras de 0 RPM ao longo de pelo menos
  dez segundos na margem térmica do mesmo sensor sugerem verificar a
  refrigeração. Uma leitura isolada ou a ausência de dados não dispara
  esse aviso. A bandeja agrupa alertas simultâneos de calor e refrigeração,
  com intervalo mínimo de cinco minutos para repetir o de refrigeração.
- **USB-C.** A tensão em mV e a corrente em mA vêm dos canais identificados
  do contrato USB Power Delivery. O produto dividido por 1.000.000 dá
  os watts negociados. Por exemplo, 9 V × 3 A correspondem a 27 W.
  É um exemplo de contrato. O consumo instantâneo do Deck pode variar.
  O percentual, a tensão, a corrente e a potência da bateria são exibidos
  conforme o sistema os informa. A potência da APU é outra medição.
- **Confirmação.** O Fôlego exige duas leituras consecutivas iguais do
  mesmo controlador, na mesma inicialização, com uma única entrada do
  sistema identificada e ativa. Uma desconexão, fonte ambígua, falha,
  troca do dispositivo, descontinuidade dos relógios ou intervalo acima
  de 15 segundos interrompe a confirmação. Mudanças de tensão e corrente
  são registradas mesmo se os watts permanecerem iguais.
- **Limites do sistema.** Se o kernel não associar um driver compatível ao
  controlador ou o sensor não estiver exposto, o Fôlego mostra o motivo
  disponível e deixa a série sem valores. Os outros sinais continuam
  disponíveis. A prévia não instala módulos, não modifica o kernel nem
  escreve em ventoinha, TDP, frequência ou limites de carga.

## Como interpretar um incidente

No Jupiter, uma entrada observada na faixa mínima significa que pelo
menos sete das oito CPUs lógicas estavam em até 450 MHz após uma leitura
acima dessa faixa. Um marcador compara essa entrada com conexão ou perda
da fonte, renegociação USB-C e alertas de refrigeração até 30 segundos
antes ou depois. O instante da renegociação é o da **confirmação**. A
comparação exige registros da mesma inicialização e relógios coerentes,
sem lacunas acima de 20 segundos. Proximidade no tempo não demonstra causa
física nem comprova limitação sustentada sob carga.

O gravador tenta conservar a amostra imediatamente anterior, a do evento
e a próxima que chegar. A amostra anterior recuperada entre gravações
contém sinais do host, sem inventário de processos. A entrada na faixa
mínima e os alertas de refrigeração antecipam gravações no máximo uma
vez por minuto por tipo. Conexões, desconexões e renegociações confirmadas
ficam registradas no momento da observação. Continuam valendo as cotas
do histórico e da janela rotativa. Um travamento pode impedir a próxima
coleta. Eventos entre leituras podem escapar.

A consulta opcional ao controlador compartilha o ciclo da Central. Há
uma única leitura em andamento por processo e um orçamento de 120 ms.
Uma resposta tardia é descartada. Leituras de 60 ms ou mais, tempo
esgotado ou falhas repetidas nos dois canais levam a pausas de 10, 20,
40 e até 60 segundos. As consultas voltam ao ritmo normal após uma
leitura útil e rápida. A interface não abre outro monitor.

Também é possível consultar `folego disk timeline --samples 20 --json`
e `folego disk health --json`. Uma consulta isolada pode mostrar
`pending`. Acompanhe as confirmações na linha do tempo da Central.
Dados antigos sem contrato continuam legíveis.

## Instalação

Baixe os quatro anexos no mesmo diretório e confira `sha256sum -c SHA256SUMS`.
Para usar o ambiente gerenciado, extraia a fonte completa, entre na pasta do
projeto e execute `./dev setup` e `./dev gui`. O wheel e o sdist exigem
Python 3.14 e o extra `gui` para a interface. O controle da ventoinha
permanece com o firmware ou com o responsável já configurado no sistema.
