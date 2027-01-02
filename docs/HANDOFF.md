# Passagem para o próximo agente — atualizada em 02/01/2027

## Bandeja de IA por atividade e seleção manual · 02/01/2027

A [prévia v0.2.0b39](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b39) saiu às 2h26 de Brasília. A tag anotada, a instalação e a branch de continuidade `codex/audit-profile` apontam para [ca6ef96](https://github.com/Misael-art/Folego/commit/ca6ef96581ec2bcc9b708134c5bffcb989aaa8dc). O avanço foi por fast-forward. O [PR #17](https://github.com/Misael-art/Folego/pull/17) permanece aberto. As dez execuções no GitHub passaram, incluindo a [CI da branch](https://github.com/Misael-art/Folego/actions/runs/53251019876), a [CI do PR](https://github.com/Misael-art/Folego/actions/runs/53251014098) e a [CI da tag](https://github.com/Misael-art/Folego/actions/runs/53253708963). Foram 2.485 testes com Qt e 1.960 sem Qt, com dois pulados em cada ambiente. A página e os quatro anexos públicos responderam com HTTP 200 e os quatro SHA-256 conferiram. [Notas de uso e instalação](RELEASE-0.2.0b39.md).

1. A [detecção de cliente por conta](https://github.com/Misael-art/Folego/commit/32547ce9ef64e880fb5482a9e34febb7fb4e1044) aproveita o inventário local do worker de IA. O [seletor](https://github.com/Misael-art/Folego/commit/308f32e2570850ee1decbb097b1d17f1786d2852) fica em **Opções → Aparência → Indicadores da bandeja → Limites de IA**. [Guia e captura](COMPACTO.md#limites-de-ia-na-bandeja). **Somente ativos** é o padrão se o perfil ainda não escolheu ícones de IA. **Escolha manual** prevalece para marcações anteriores, inclusive quando o usuário já havia desligado todos. O seletor mantém a seleção manual e as preferências de som. Nenhuma gravação na abertura.
2. O modo automático exige processo identificado na conta, mesmo se outra conta tiver saldo. O relógio e o clique seguem a conta indicada. A Dot usa o sinal local do ChatGPT independentemente do Codex. Falta de sinal não prova encerramento. A consulta habitual tem intervalo de 60 segundos e a evidência local vence em 120 segundos. A pausa e o Modo Auditor recolhem os itens automáticos. O seletor não cria outro timer nem solicita novas consultas de cota.
3. No Deck, três casos novos falharam antes da implementação. Com Python 3.14.7 e Qt 6.12, o ambiente gerenciado e temporários exclusivos em disco, passaram 81 testes sem Qt e 16 da interface. A regressão ampliada passou com 273 testes em 43,73 s, sem somar os lotes sobrepostos. Para reproduzir, usar `./dev test-headless` e `./dev test` na fonte da prévia. O lote focado usou `tools/dev_session.py` e `python -m pytest` nos testes de IA, bandeja, entregas, Dot, cotas, mini e janela principal. As suítes completas rodaram no GitHub pelo wrapper. As verificações locais usaram `folego session capacity` e `folego session run` com um job, reserva de 4 GiB de RAM e 10 GiB de disco. Houve adiamentos por concorrência, temperatura e paginação.
4. Na sessão KDE Plasma em Wayland, um perfil descartável mostrou e retirou os ícones automáticos, alternou os modos, preservou as marcações e abriu por D-Bus a conta exibida com a Central recolhida. O primeiro ensaio do pacote com ambas as saídas em repouso não comprovou a exposição da janela. A repetição com KWin virtual isolado e depois com o monitor ativo passou. As capturas do painel coincidiram com o guia. O ensaio chegou a 17 itens no Plasma e encerrou todos os seus itens temporários. Usou dados de demonstração e interceptou o áudio. Uma leitura local separada com consultas de cota bloqueadas detectou o Codex em execução. Não certifica a posição dos ícones no painel, a reprodução pelos alto-falantes ou uma sessão prolongada.
5. O wheel da CI teve 250 arquivos de produção conferidos contra a árvore Git. Somente seis mudaram em relação à b38. Foram conferidos também os 444 arquivos da distribuição de origem e os 1.168 da fonte completa. Na instalação, preserve o ambiente gerenciado de Qt, o wheel e o recibo em `releases/0.2.0b39`, a cópia anterior em `before/` e a b38 para retorno. A interface e o monitor entraram em serviço separadamente. Ao terminar a troca da interface, o launcher já não confirmou a identidade da reserva. Uma consulta isolada de capacidade também terminou interrompida. Antes da troca do monitor, uma nova reserva comprovou a margem e a identidade do serviço foi revalidada em repouso.
6. A configuração do perfil manteve o mesmo SHA-256. O Plasma confirmou oito itens com imagem, incluindo o principal, quatro do host, o saldo e o prazo do Codex e a Dot. O histórico de 52 leituras permaneceu intacto. A projeção de seis novas amostras conferiu com os sensores e a simulação de vencimento removeu os valores. O monitor manteve o perfil Steam. O boot e o kernel `7.3.11-10-big` permaneceram os mesmos. Conferidos os módulos Valve, a linha do kernel e os metadados do GRUB. Não foi necessário acesso privilegiado ao conteúdo de `grub.cfg`.
7. Pelos deltas de `CPUUsageNSec` das duas unidades em 806,4 s, a média na b39 foi de 10,84% de um núcleo. A soma de PSS dos processos principais foi de 154,1 a 168,1 MiB entre as duas leituras. A b38 registrou 10,95% em 1.750 s e PSS de 181,4 a 159,1 MiB. Sem reinícios automáticos. As cargas concorrentes e durações variaram. Para isolar o custo do modo automático, comparar janelas equivalentes com os mesmos clientes abertos em perfil descartável, preservando a escolha manual do perfil real.

## Instalação e prévia b38 — 02/01/2027

1. A [prévia v0.2.0b38](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b38) foi publicada às 1h31 de Brasília. A tag anotada, a instalação e `codex/audit-profile` apontam para [9b967c5](https://github.com/Misael-art/Folego/commit/9b967c504478a954ca050ad7e2122802b65d78db). A branch avançou por fast-forward. O [PR #17](https://github.com/Misael-art/Folego/pull/17) continua aberto. O [guia da bandeja](COMPACTO.md#limites-de-ia-na-bandeja) e as [notas da prévia](RELEASE-0.2.0b38.md) explicam as escolhas e os prazos.
2. As dez verificações do commit passaram. A [CI da tag](https://github.com/Misael-art/Folego/actions/runs/53248120522) registrou 2.479 testes aprovados com Qt e 1.957 sem Qt, com dois pulados em cada ambiente. Passaram também [o PR](https://github.com/Misael-art/Folego/actions/runs/53244050934), [a branch de continuidade](https://github.com/Misael-art/Folego/actions/runs/53248116196), os contratos da CLI, os pacotes e a [verificação do Windows](https://github.com/Misael-art/Folego/actions/runs/53248120536). O wheel e o sdist vieram da [CI do commit publicado](https://github.com/Misael-art/Folego/actions/runs/53244045391). Foram conferidos os 250 arquivos do aplicativo instalado, os 1.166 da fonte completa e os SHA-256 e tamanhos dos quatro anexos no rascunho e após a publicação. Página pública e quatro URLs dos anexos responderam HTTP 200.
3. No Deck, Python 3.14.7 e Qt 6.12.0 em ambiente de usuário. Um lote por vez com `folego session capacity` e `folego session run`, estimativas máximas de 640 MiB de RAM adicional e 120 MiB de disco. Preservadas as reservas de 4 GiB e 10 GiB. A admissão adiou etapas com paginação, concorrência ou recuperação térmica pendente. O envio sinalizou atividade de swap e terminou com os quatro arquivos íntegros. As 15 edições locais anteriores foram verificadas por hash e ficaram fora dos pacotes.
4. KDE/Wayland, perfil de demonstração e pacote instalado. O Plasma registrou 1 → 2 → 4 → 17 → 4 → 3 → 1 → 0 itens do teste. A ativação do CDX por D-Bus abriu a conta com a Central recolhida. Foram conferidos os saldos simulados, cinco prazos, presença local da Dot, alerta interceptado, pausa e remoção dos ícones. Sem clique físico, reprodução de som ou ensaio de longa duração. Na sessão em uso, o Plasma confirmou 17 itens ativos com imagens, inclusive as 12 imagens distintas de IA. Uma seleção posterior reduziu o conjunto para oito itens. Essa seleção foi preservada e conferida separadamente.
5. A primeira tentativa de ativar a interface restaurou a entrada anterior antes de solicitar a troca do processo. O aviso agregado não identifica qual condição mudou. Foram conferidos os dois processos originais, quatro entradas gerenciadas e o recibo da reversão. Após a recarga, com verificações separadas e ACPI em 66, 65 e 64 °C, a interface iniciou às 1h11. O monitor de entrada foi atualizado em repouso às 1h26, após três leituras com folga. Conferidos menu, área de trabalho, autostart, monitor, leitura das oito CPUs e as 52 amostras do incidente anterior. O boot, o kernel `7.3.11-10-big`, os módulos do Deck, os parâmetros de boot e os metadados do GRUB foram preservados.
6. Pela variação de `CPUUsageNSec`, a interface e o monitor juntos usaram 10,65% de um núcleo em 376,4 s na b38 e 8,50% em 377,6 s na b37. A soma de PSS dos processos principais foi de 171,2 a 180,3 MiB na b38 e de 136,9 a 134,5 MiB na b37. Nenhuma unidade reiniciou automaticamente. A carga concorrente, a idade dos processos e a configuração de ícones variaram. As janelas curtas não isolam o custo dos ícones. Para comparar desempenho, repetir a observação com carga e tempo de sessão equivalentes, sem estresse.
7. Para revisão ou retorno, consultar o `receipt.json` da b38, o wheel, a prova da primeira ativação e as cópias em `before/`. Revalidar processos, versões e preferências atuais antes de qualquer efeito. A b37 segue disponível para recuperação. Preservar alterações posteriores de preferências.

## Cotas de IA e Dot na bandeja antes da publicação — 02/01/2027

1. O [PR #17](https://github.com/Misael-art/Folego/pull/17) continua aberto em `codex/thermal-relief-20261126`. O [núcleo b7e83f5](https://github.com/Misael-art/Folego/commit/b7e83f58b941f16e9a284fc8fde63be6f0687c0f), a [interface 5e3ba11](https://github.com/Misael-art/Folego/commit/5e3ba119fe7fac3425ad88cb3a240819dc0698c5) e a [retomada do Auditor a0fcabe](https://github.com/Misael-art/Folego/commit/a0fcabe701fe89f5288759df3b52d52e09def86a) estão no GitHub. A instalação e a prévia permanecem na b37. Não avançamos `codex/audit-profile`. As 15 edições anteriores de acessibilidade e empacotamento foram conferidas por hash e preservadas.
2. [Guia dos indicadores](COMPACTO.md#limites-de-ia-na-bandeja). Bandeja, painel e mini compartilham a coleta. A CLI usa o mesmo leitor. Percentuais fracionários, bloqueio, janelas individuais, modelos e tickets têm validade própria. A contagem regressiva expirada aguarda nova leitura. O ícone DOT exige sinal local específico e recente do ChatGPT. Sinal ausente ou antigo não comprova desconexão. Revisar o reconhecimento se mudar o formato de diagnóstico do aplicativo.
3. No Deck com Python 3.14.7 e PySide6 6.12.0, os lotes focados de `pytest -q` passaram em série nos ambientes de `./dev`, com HOME/XDG privados. Foram 149 testes sem Qt de leitura, CLI, entregas, consumo e indicadores, e 173 em Qt offscreen de painel, alarmes, bandeja, mini, barras, efeitos visuais e preferências. A primeira verificação remota detectou uma regressão na retomada do Auditor. Após corrigir a chamada, o lote complementar de 37 testes com `test_ui_audit.py`, indicadores, captura, atalhos e workers passou, inclusive no cenário com a coleta pausada pelo usuário. Há sobreposição entre os lotes locais. Os testes de cotas usaram dados sintéticos. À parte, uma consulta de uso do Codex conferiu o complemento do percentual semanal, o prazo e a disponibilidade separada do modelo. O Deck também forneceu um sinal de sessão da Dot. Nenhum envio, troca de conta ou resgate de ticket.
4. Validação no KDE/Wayland com perfil descartável, sem som e dados de demonstração. O menu transitório não se sustentou com a janela principal oculta e foi substituído por um diálogo para a bandeja. O observador de StatusNotifierItem confirmou apenas os itens do PID de teste, com contagens 1 → 2 → 4 → 3 → 1 → 0. A chamada D-Bus `Activate` no CDX exibiu a conta no compositor. Conferidos Escape, pausa, preferências e retirada dos ícones. Sem clique físico, reprodução de alarme ou ensaio de longa duração.
5. `folego session capacity` e `folego session run` da b37, um processo de teste por vez, estimativas até 560 MiB de RAM adicional e 88 MiB de disco. As verificações adiaram as tentativas com pressão ou concorrência. Reservas de 4 GiB de RAM e 10 GiB em disco, limite preventivo local de 80 °C na admissão, passivo de 100 °C. Ao encerrar o lote de 173 testes, o wrapper avisou que não comprovou a sessão. Saída zero, log completo, registro encerrado e filhos ausentes. Antes do teste seguinte houve nova admissão e revalidação. Os logs e perfis descartáveis ficaram em área privada sob `.scratch/`.
6. A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/53242188751) e a [do PR](https://github.com/Misael-art/Folego/actions/runs/53242193658) passaram em `a0fcabe`. No PR, `./dev test-headless` aprovou 1.957 testes e `./dev test` aprovou 2.479. Cada ambiente pulou dois testes. Pacote Python, contratos da CLI e verificações nativas de Windows [da branch](https://github.com/Misael-art/Folego/actions/runs/53242188875) e [do PR](https://github.com/Misael-art/Folego/actions/runs/53242193676) passaram.
7. Se houver pedido de instalação, empacotar o SHA conferido em ambiente limpo, respeitando a reserva de carga e mantendo o PR aberto. Não levar as edições alheias do checkout ao pacote.

## Bandeja do sistema por padrão e prévia b37 — 01/01/2027

1. A [prévia v0.2.0b37](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b37) foi instalada no Deck e publicada às 22h53 de Brasília. A tag anotada e `codex/audit-profile` apontam para [205f05a](https://github.com/Misael-art/Folego/commit/205f05a0cf4bf2e32b7999bc78af4132085d4e0b). A branch avançou por fast-forward. O [PR #17](https://github.com/Misael-art/Folego/pull/17) continua aberto. A b36 foi uma etapa local. As edições anteriores no checkout ficaram fora dos pacotes.
2. O [commit 8a9b196](https://github.com/Misael-art/Folego/commit/8a9b196fa86fb1a179f5676c871b7fbcb8938b26) acrescenta **Bandeja do sistema** abaixo de **Barra de tarefas** na Central. A primeira abertura usa a bandeja. O botão recolhe as janelas e mantém a escolha em **Opções → Sessão → Modo de abertura**. Uma escolha desconhecida, um erro de leitura ou a falta de bandeja ao usá-la deixam a Central acessível. O caminho reutiliza o ícone e o monitoramento existentes.
3. A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/53226936777), a [do PR](https://github.com/Misael-art/Folego/actions/runs/53226941028) e a [da tag](https://github.com/Misael-art/Folego/actions/runs/53231889227) aprovaram 1.929 testes sem Qt e 2.445 com Qt, com dois pulados por perfil. Também passaram os contratos da CLI, os pacotes e as verificações Windows. O wheel da CI e os 247 arquivos instalados foram confrontados com a árvore de origem. A fonte completa contém 1.156 arquivos. Os quatro anexos, inclusive `SHA256SUMS`, tiveram tamanho e SHA-256 conferidos no rascunho e depois da publicação.
4. No Deck, 14 testes focados de abertura e retorno passaram com `pytest` no ambiente gerenciado de Python 3.14.7 e PySide6 6.12.0, com HOME e XDG privados. A CI executou `./dev test-headless` e `./dev test`. Os testes do pacote no KDE Wayland confirmaram abertura só na bandeja, retorno à Central, quatro botões em 800 × 600 sem rolagem horizontal, preferência independente e retorno seguro sem bandeja. O Plasma registrou 1 → 5 → 4 → 5 → 1 → 0 itens no perfil de teste. Com seis amostras de demonstração por caso, a mediana de CPU na atualização dos quatro itens foi de 2,19 ms com todos os números mudando e 0,15 ms com valores iguais. A medição exclui a coleta, o compositor e o som. O áudio foi validado com saída simulada.
5. O trabalho local foi serializado por `folego session capacity` e `folego session run`, com até 640 MiB adicionais de RAM e 170 MiB de disco estimados por etapa. As etapas que encontraram concorrência, paginação ou a guarda de recuperação da CPU aguardaram a liberação de recursos. A interface foi ativada às 22h47 e o monitor às 22h49, após confirmação de repouso. O KWin informou zero janelas da interface e o Plasma registrou o ícone principal e as quatro leituras. Neste Deck, a preferência de abertura passou de **Mini horizontal** para **Bandeja do sistema**. As demais opções, as 52 leituras anteriores ao travamento, o boot, o kernel `7.3.11-10-big`, os módulos do Deck e a configuração do GRUB foram preservados.
6. As unidades da interface e do monitor somaram 10,49% de um núcleo em 256 s pela variação de `CPUUsageNSec`. A soma de PSS dos dois processos principais foi de 151,7 MiB no início e 158,3 MiB no fim. Os valores incluem o funcionamento normal do Fôlego. A janela curta não permite atribuir diferenças aos indicadores nem certificar estabilidade prolongada. Nenhuma unidade registrou reinício automático no período.
7. Para revisão ou retorno, consultar `receipt.json`, o wheel e as cópias em `before/` no diretório de usuário da b37. Conferir versão, identidade dos processos, estado atual dos arquivos e eventuais novas preferências antes de qualquer restauração. A b36 continua disponível. Em caso de dúvida sobre os números, conferir os horários e as fontes em **Disco → Saúde do host**. As [notas da b37](RELEASE-0.2.0b37.md) descrevem as cores e os alarmes.

## Indicadores numéricos da bandeja — 01/01/2027

1. **Implementação.** O [commit 47fcb2c](https://github.com/Misael-art/Folego/commit/47fcb2c99f10b36ca7dfe748efc2b622ca4a0b9a) no [PR #17](https://github.com/Misael-art/Folego/pull/17) dá a cada leitura uma escolha persistente de exibição e alarme em **Opções → Aparência → Indicadores da bandeja**. O menu da bandeja abre o painel. Os quatro itens começam desligados. A imagem no [README](../README.md) mostra a interface Qt com dados de demonstração.
2. **Proteções.** Só a leitura `acpitz` pode ser apresentada como temperatura ACPI. No Jupiter, a CPU usa a segunda maior frequência dos oito processadores lógicos. A cor vermelha requer queda sustentada. A memória segue os limites da Central. Na bateria, a tensão crítica prevalece sobre o percentual. Se o alarme de bateria da bandeja estiver ativo, ele assume o aviso crítico para não duplicar o som. Permanecem os demais avisos e a proteção do perfil de energia.
3. **Custo e escopo.** Sem outro temporizador, coleta, daemon ou consulta ao histórico. Os itens reutilizam as amostras da janela. Em seis atualizações com as quatro leituras mudando, a mediana de CPU na chamada de apresentação dos itens foi 3,09 ms. Com seis quadros iguais foi 0,15 ms, sem recriação dos ícones. Medição com `process_time_ns` em dados de teste no KDE Wayland. Exclui o custo posterior do Plasma, a coleta e a reprodução sonora.
4. **Validação local.** Python 3.14.7 com os ambientes gerenciados. Lotes focados por `folego session capacity` e `folego session run`, um processo de teste por vez, com HOME e XDG privados. Foram aprovados 103 testes sem Qt e 150 com Qt offscreen. No Wayland, o registro do Plasma confirmou 1 → 5 → 4 → 5 → 1 → 0 itens do processo de teste. Foram exercitados o menu, a pausa, a retomada e a remoção individual. O Plasma pode ocultar itens. O áudio usou saída simulada. Não houve reprodução física nem teste de estresse.
5. **Validação no GitHub.** A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/53216615457) e a [CI do PR](https://github.com/Misael-art/Folego/actions/runs/53216620911) aprovaram 1.929 testes sem Qt e 2.441 com Qt, com dois pulados por perfil. Também passaram os contratos da CLI, o pacote Python e as verificações Windows. O limite local de 20 áreas de QA estava atingido. Foram preservadas as áreas anteriores e as suítes completas usaram os wrappers na CI.
6. **Continuidade.** Esta validação inicial ocorreu com a b35 ainda instalada. A instalação dos indicadores e a abertura por padrão na bandeja estão registradas na seção da b37 acima.

## Diagnóstico de travamento e custo de coleta — 01/01/2027

1. **Incidente no Jupiter.** O usuário encontrou o aparelho travado e forçou o desligamento pelo botão de energia. Não foi possível verificar o que ainda respondia. A última amostra tinha 1.620 MHz, 58 °C, 5.109 RPM e contrato de 42,9 W. A janela recuperada cobre 890,1 s em 52 leituras, sem intervalo acima de 35 s. Nenhuma leitura estava na faixa de 400 MHz. A temperatura variou entre 52 e 74 °C. O intervalo até o próximo boot não mede a duração do travamento. A causa continua desconhecida.
2. **P0.** O Fôlego reconhece sinais críticos do kernel sem copiar mensagens, separa o pstore do journal de cada boot e mantém a cópia curta mesmo quando a janela ampliada não pode ser criada. Quando o piso de 400 MHz coincide com um sinal da ventoinha ou de restrição da APU, o Fôlego pode guardar até duas leituras extras a cada dois minutos. A contagem não representa duração.
3. **P1.** Em **Disco → Saúde do host**, a comparação por kernel sob demanda exclui a sessão atual. Os gráficos distinguem consultas ao sistema, ao KWin e aos sensores gráficos. Registros de pedido de encerramento não certificam conclusão. Falta de ponto ou resposta não identifica a causa do travamento.
4. **Validação incremental.** A b34 foi uma candidata local. A busca inicial, limitada às 32 páginas mais recentes, não alcançava o boot anterior. A b35 percorre até 96 páginas e encerra a busca assim que cobre o intervalo. A regressão com 42 páginas novas passou. A cópia original e os arquivos do usuário foram preservados. A consulta de entrada no KWin identificou os mesmos 20 dispositivos pelos dois caminhos de leitura.
5. **Testes.** Lotes locais de 192 e 110 testes na candidata e 85 na correção, com um processo de teste por vez pelo launcher participante. O limite de retenção local do wrapper já tinha sido atingido. As suítes completas rodaram no GitHub em ambientes isolados. A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/53175666008) e a [CI do PR](https://github.com/Misael-art/Folego/actions/runs/53175668373) aprovaram 1.918 testes sem Qt e 2.423 com Qt, com dois pulados em cada perfil, além dos contratos da CLI e do pacote. As verificações do Windows também passaram.
6. **Instalação e prévia.** A tag anotada da [v0.2.0b35](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b35), a instalação e `codex/audit-profile` apontam para [`39236b7d6f8dc766c8372376dc665680f6f8d951`](https://github.com/Misael-art/Folego/commit/39236b7d6f8dc766c8372376dc665680f6f8d951). A branch avançou por fast-forward. O [PR #17](https://github.com/Misael-art/Folego/pull/17) continua aberto. A [CI da tag](https://github.com/Misael-art/Folego/actions/runs/53176621552) confirmou as contagens. Foram verificados os 244 arquivos de execução do wheel, os 1.149 da fonte completa e os SHA-256 dos quatro anexos publicados.
7. **BigLinux no Deck.** Python 3.14.7, Qt 6.12.0 e KDE Wayland. O botão de comparação e a navegação no gráfico com dados de teste foram exercitados em 744 × 520. A janela e o monitor de entrada estão na b35. O boot, o kernel `7.3.11-10-big`, os módulos `steamdeck` e `steamdeck_hwmon` e o GRUB foram preservados. Mantivemos as reservas de 4 GiB de RAM e 10 GiB de disco e o limite preventivo de 90 °C. Sem teste de estresse nem reinicialização.
8. **Custo observado.** Somando os deltas de `CPUUsageNSec` das duas unidades de usuário, a b33 usou 14,07% de um núcleo em 263 s e a b35 usou 9,63% em 313 s. Os dois processos principais somaram 150,9–169,0 MiB de PSS na b33 e 157,5–163,6 MiB na b35. A leitura lógica caiu de 3.421 para 2.424 KiB/s. O volume lógico escrito subiu de 23,6 para 25,4 KiB/s. Esses contadores não medem o desgaste físico do disco. As janelas foram curtas e as cargas diferentes. Não há comprovação de economia de memória ou de estabilidade prolongada.
9. **Continuidade.** O pstore EFI estava desativado, a leitura direta não foi confirmada e o arquivo do systemd estava vazio. O histórico rotativo está parcial. Em nova ocorrência, consultar **Disco → Saúde do host → Ver gráficos**, escolher o boot anterior e o período de 15 minutos. Comparar horários dos sinais com a última amostra, sem tomar um erro antigo do mesmo boot como evidência da causa. Manter o kernel atual e preservar os dados locais.

## Reavaliação do host — 31/12/2026

1. **Dois boots sem encerramento normal no kernel 7.3.** O journal parou em 30/12 às 15h35min00s e em 31/12 às 01h29min38s, sem sequência de desligamento nem mensagem do kernel. No primeiro, a última amostra tinha 86 °C, 2.800 MHz e bateria em 100%, depois de 64 °C 36 s antes. A causa é desconhecida. Falta o relato do usuário sobre tela congelada ou desligamento pelo botão.
2. **O segundo ocorreu sem o Fôlego.** A unit da janela encerrou às 18h50min29s de 30/12, sem falha registrada e sem autor identificado. Não há telemetria nas 6h39 anteriores ao fim do boot. Somente admissões pela CLI continuaram na auditoria.
3. **A fonte de 43 W não elimina o piso.** Entre 16h48 e 18h50, 111 das 317 amostras com 42,9 W confirmados estavam no piso. No mesmo período houve também contratos de 27 W e trechos na bateria.
4. **O sinal da ventoinha continua coincidindo com o piso.** Nas 410 amostras desse período com leitura da ventoinha, as 177 no piso tinham o sinal e as 233 livres não tinham. No boot de 31/12, foram quatro no piso com sinal e uma livre com sinal.
5. **Turbo ativo em 31/12.** O perfil está em `balanced`, com máximo de 3,5 GHz. Em 30/12, em `power-saver`, o máximo era 2,8 GHz. A origem da mudança não foi identificada, e a guarda do Fôlego não tem recibo pendente. A auditoria deste boot registrou picos de 91 °C e 95 °C. Em leitura a cada 2 s, o ACPI foi de 61 °C a 81 °C entre duas amostras, com a CPU em 3,5 GHz e a ventoinha a 3.700 RPM.
6. A capacidade informada da bateria passou de 3.542 para 3.931 mAh, com 5.200 de projeto. O medidor não é estável o bastante para concluir desgaste. Somente leituras foram feitas nesta reavaliação.

## Consulta após iniciar no kernel do Deck — 30/12/2026

1. A b33 instalada repetia a instrução de reinício do recibo mesmo com o kernel em uso e o driver ativo. O [commit 44f54f4](https://github.com/Misael-art/Folego/commit/44f54f488497a758bcf99553596602153e66462e) corrige a orientação que a janela e a CLI exibem. O recibo continua histórico. Uma operação incerta mantém o aviso de segurança. O [PR #17](https://github.com/Misael-art/Folego/pull/17) continua aberto. Nenhuma nova prévia foi distribuída.
2. A [CI do push](https://github.com/Misael-art/Folego/actions/runs/52817695605) passou com 1.888 testes sem Qt e 2.390 com Qt, dois pulados por perfil. A [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52817706726) confirmou as contagens. Com as 20 áreas locais de QA ocupadas, as suítes completas usaram os wrappers na CI. Os seis casos novos cobrem instalação, seleção, outro kernel, falta de associação, boot desconhecido com proteção de operação pendente e retorno.
3. No Jupiter, a CLI reproduziu o aviso antigo e confirmou a correção com o mesmo recibo, preservado por SHA-256. O diálogo aberto em processo separado com Qt Wayland e janela não exibida fez uma única consulta e ofereceu o retorno sem pedir instalação. Ensaio breve com o Python gerenciado, uma CPU lógica, 8.857 MiB disponíveis, 215.424 MiB em disco, sem atividade de swap e ACPI a 65 °C, passivo a 100 °C e crítico a 105 °C. O teste não certifica interação física com o compositor.
4. A falha na revisão da b30 já havia sido resolvida pela b31. O Pacman confirma a instalação assinada de `linux-big73` 7.3.11-10 às 12h15. O arquivo em cache corresponde ao SHA-256 fixado. Os boots das 12h24 e 15h36 usaram a imagem nova. `steamdeck` e `steamdeck_hwmon` estão associados. O 6.18.63-3-MANJARO continua instalado. As duas imagens no boot conferem com os pacotes. Nenhum pacote foi reinstalado e nenhuma opção de inicialização foi alterada nesta conferência.
5. O GRUB é a primeira opção da UEFI, sem BootNext. A seleção legível coincide com o recibo e a raiz real. O menu e os dois initramfs têm datas anteriores à confirmação da instalação. A leitura sem privilégios avisou que não abriu o dispositivo. No [Btrfs, o ambiente do GRUB pode ficar em um bloco reservado](https://www.gnu.org/software/grub/manual/grub/html_node/Environment-block.html). A autenticação do KDE expirou sem confirmação. Para atestar a seleção atual, aguardar o usuário diante do Deck e repetir somente a conferência de leitura pelo Polkit, incluindo menu, padrão efetivo, retorno e initramfs. Não repetir a instalação nem aplicar uma revisão de retorno para consultar.
6. O registro anterior termina sem sequência normal de desligamento visível. A última amostra às 15h35min04s registrou ACPI a 86 °C, 3.730 RPM, fonte de 42,9 W e proteções da AMD sem sinal nesse quadro. A causa da interrupção não foi determinada. Os registros locais da verificação estão em `.scratch/verify-boot-Anjg1f/`.

## Instalação e publicação da b33 — 30/12/2026

1. A [prévia v0.2.0b33](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b33) foi publicada a pedido do usuário. Tag anotada, instalação e `codex/audit-profile` apontam para `cc13c75d7203d82b20b0e41aa681c1e5e16649b0`, por fast-forward. O [PR #17](https://github.com/Misael-art/Folego/pull/17) permanece aberto.
2. A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/52787910591) e a [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52787918362) passaram, com 1.882 testes sem Qt e 2.384 com Qt na branch, dois pulados por perfil. Os 242 arquivos do wheel e do sdist, os 1.143 da fonte e os quatro anexos foram conferidos.
3. A instalação esperou a fonte externa, reconhecida às 13h35 com a bateria em 30%. A janela da b33 registrou de 2.785 a 3.093 RPM sem acusar falha. O sinal do controlador não ficou ativo depois da ativação. O caso com sinal ativo foi visto no Jupiter com o código antes do empacotamento e nos testes. O monitor de entrada em execução ainda é o da b31 e passa à b33 no próximo início. Evidência privada em `.scratch/kernel-b33/`.
4. **Sinal e piso coincidem por completo na janela de 12h54 a 13h40.** As 56 amostras no piso tinham o sinal, e as 134 fora do piso não tinham. A coincidência não mostra qual vem primeiro nem a causa.
5. **Fonte de 42,9 W.** Desde 13h35, o contrato é de 15 V e 2,86 A, no lugar dos 27 W anteriores. Nas 18 amostras com fonte dessa janela, houve uma no piso. É pouco para concluir. Próximo passo: comparar alguns dias de histórico com essa fonte.
6. A página pública da b32 foi corrigida a pedido do usuário. Ela não afirma mais que o sinal se apaga acima de 1.967 RPM e aponta para a b33. Tag e anexos não mudaram.

## Sinal da ventoinha e piso de 400 MHz — 30/12/2026

1. **Aviso corrigido e distribuído na b33.** A b32 tratava `fan1_fault=1` como falha e descartava o RPM. Agora o Fôlego mostra a rotação medida e registra `fan_flag` no histórico. O sinal vira falha após 60 s a 60 °C ou mais, de imediato a partir de 85 °C, ou sem temperatura ou RPM legível. Os limites vêm de meia hora de uso leve neste Deck, em que o sinal acima de 50 °C durou até 40 s. O uso sob carga prolongada não foi medido.
2. **O sinal acompanha o piso da CPU.** No histórico de 12h25 a 12h56, as 30 amostras com a CPU no piso tinham o sinal ativo. Depois de 12h43, nenhuma das 27 amostras fora do piso o tinha. Em 52 leituras seguidas, de segundo em segundo, sinal e piso ocorreram juntos, com cerca de 2.200 RPM e 53 °C. Antes de 12h43, houve 58 amostras com o sinal ativo e a CPU livre, com a ventoinha em repouso ou acelerando. O sinal sozinho não indica o piso.
3. **O piso ocorre também sem fonte.** Às 12h54 a alimentação externa foi desconectada, sem causa identificada, e o piso continuou na bateria. Isso enfraquece a hipótese da fonte de 27 W como causa única. A ligação com o controlador é a pista mais forte. A causa e a ordem dos eventos seguem em aberto.
4. **Queda rápida da bateria.** Sem fonte, a carga informada foi de 88% às 12h54 a 67% às 13h02 e 59% às 13h05, com cerca de 2,2 A e 7,5 V. A corrente explicaria perto de 8 pontos nos primeiros 8 minutos. O medidor informa 3.542 mAh de capacidade para 5.200 mAh de projeto. Bateria gasta e medidor impreciso são hipóteses. Tratar como risco de desligamento antes de 0%.
5. A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/52786965417) e a [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52786972764) aprovaram `e778eef`, com 1.882 testes sem Qt e 2.384 com Qt na branch, dois pulados por perfil. No host, com a CPU no piso, três testes de `test_ui_compact.py` falharam uma vez em execução cortada por tempo. As 65 funções passaram nas duas repetições. A mensagem das falhas não foi capturada.
6. Próximo passo sugerido: com a correção instalada, comparar `fan_flag`, RPM e clock no histórico durante alguns dias. Um reinício completo do controlador, com o aparelho desligado, é uma verificação que só o usuário pode fazer.

## Instalação e publicação da b32 — 30/12/2026

1. A [prévia v0.2.0b32](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b32) foi publicada a pedido do usuário. Tag anotada, instalação e `codex/audit-profile` apontam para `a550d6adaf5cf711f9f0a2e2321dc0c841783617`, por fast-forward. O [PR #17](https://github.com/Misael-art/Folego/pull/17) permanece aberto. As notas foram atualizadas depois da tag com a medição da ventoinha, na página da prévia e nesta branch.
2. A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/52782785354) e a [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52782797927) passaram. A da branch registrou 1.879 testes sem Qt e 2.381 com Qt, dois pulados por perfil. Os 242 arquivos do wheel e do sdist, os 1.142 da fonte e os quatro anexos foram conferidos. Só `core/sysfs.py` mudou no programa em relação à b31.
3. Com a b32 instalada e o estado real, a janela voltou a registrar `acpitz` com limite de 100 °C, `folego session capacity` chegou a `ready` e `folego deck-kernel plan-restore` gerou a revisão do retorno, sem aplicar. O monitor de entrada em execução ainda é o da b31 e passa à b32 no próximo início. Evidência privada em `.scratch/kernel-b32/`.
4. **A ventoinha gira.** Ela acelerou de 718 para 1.284 RPM entre 12h43 e 12h44 e passou de 2.300 RPM às 12h47. A leitura inicial, de que o sinal do controlador dependia só de rotação baixa, foi desmentida depois. Ver a seção acima.
5. **Piso de 400 MHz continua neste kernel.** Houve três episódios em 20 minutos, sempre segundos após um pico curto a 2,8 GHz com 60 °C a 64 °C: 12h26, 12h37 e 12h43. Duraram de cerca de 20 s a 2min40s. Nos três, a fonte negociava 9 V e 3 A (27 W), e a bateria carregava. É uma correlação temporal. A causa segue em aberto. Próximo passo sugerido: repetir a observação com uma fonte de 45 W (15 V e 3 A).

## Primeiro boot no kernel 7.3.11-10-big — 30/12/2026

1. O Jupiter iniciou às 12h24 em `7.3.11-10-big` pela entrada padrão do GRUB, na raiz Btrfs do NVMe. `folego deck-kernel status` confirmou `steamdeck` e `steamdeck_hwmon` associados. O retorno 6.18.63-3-MANJARO continua disponível.
2. **Ventoinha a verificar no hardware.** Nas 24 leituras diretas entre 12h28 e 12h30, `fan1_fault` foi 1 e `fan1_input` e `fan1_target` foram 0, com a CPU entre 29 °C e 31 °C. Todas as amostras do Fôlego neste boot, inclusive a de 63,5 °C, trazem `fan_status=fault`, que descarta o RPM. No [código do driver](https://github.com/neptune-mirror/linux-neptune/blob/1dfe9391e071f2fa87a4c0bc248b6ae53764a0d8/drivers/hwmon/steamdeck-hwmon.c), esse campo é o inverso de `FANC`, a checagem de ventoinha do controlador, em que 0 é anormal. O espelho consultado não é a fonte exata do pacote. O 6.18 não oferecia essa leitura, então não há base anterior de comparação. Às 12h36, a 46 °C, o RPM marcou 80 e às 12h37 chegou a 893, caindo a 0 com a CPU a 37 °C, sempre com `fan1_fault=1`. O motor e o tacômetro respondem, portanto o aviso do controlador não equivale a ventoinha parada. O ensaio da b32, acima, mostrou quando ele se apaga. Não se conhece relação com os cortes ou com o piso de 400 MHz.
3. Contrato USB-C de 9 V e 3 A, temperatura da bateria e potência da APU são lidos. Wi-Fi, Bluetooth ligado, vídeo por RADV e radeonsi, alto-falante e microfone internos enumerados. Uma reprodução em silêncio terminou com código 0 e uma captura curta gravou dados. Controles, trackpads e tela de toque foram enumerados, sem toque físico.
4. Sem unidades em falha nem coredumps. Os erros do kernel são os mesmos do boot anterior (opt3001, I2C e sondagem de `mmcblk0p4`), mais o aviso informativo de TDX ausente.
5. GUI e monitor de entrada rodam pela b31, sem reinícios. A CI da passagem `59a6562`, da tag e de `codex/audit-profile` passou. Som audível, controles físicos, dock e suspensão não foram testados. Nenhuma carga foi gerada para aquecer o host.
6. **Regressão da b31 neste kernel, corrigida no código.** O 7.3 também expõe `k10temp`. O Fôlego o preferia ao `acpitz`, único sensor com o limite passivo de 100 °C, e a proteção térmica ficava desconhecida. Com isso, a b31 recusa `session run`, não calcula o alívio térmico e bloqueia **Revisar retorno**. A entrada do 6.18 no GRUB segue disponível. No Jupiter, `read_temperature` passa a manter o `acpitz` quando ele tem limite passivo. Os dois sensores diferiram em menos de 1 °C em oito leituras em repouso. O teste novo falhou antes da mudança. Com o código corrigido, o Deck leu 100/105 °C e banda normal. A janela da b31 regrava a trava de recuperação compartilhada, por isso a admissão só foi conferida com uma cópia privada desse estado. A correção foi distribuída na b32.

## Instalação e publicação da b31 — 30/12/2026

1. A [prévia v0.2.0b31](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b31) foi publicada a pedido do usuário. Tag anotada, instalação e `codex/audit-profile` apontam para `0392f81337a025dc6aacf219664578e6518a2f61`. A continuidade avançou por fast-forward. O [PR #17](https://github.com/Misael-art/Folego/pull/17) permanece aberto. Esta passagem segue separada do commit distribuído.
2. A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/52779146239) e a [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52779151319) aprovaram 1.878 testes com `./dev test-headless` e 2.380 com `./dev test`, dois pulados por perfil. Os 242 arquivos do wheel e do sdist, os 1.141 da fonte completa e os quatro anexos foram conferidos com o Git e por SHA-256, no rascunho e na publicação.
3. Instalação offline ao lado da b30, com um job e estimativa de 192 MiB de RAM e 24 MiB em disco. Menu, atalho, início automático e unit do monitor apontam para a b31. O monitor em execução ainda é o da b30 e passa à b31 no próximo início. Recibo e cópias em `~/.local/share/folego/releases/0.2.0b31/`. Evidência privada em `.scratch/kernel-b31/`.
4. O diálogo de revisão da b31 não foi percorrido no KDE/Wayland com a instalação já concluída. A janela não mudou de estrutura e os testes offscreen passaram. O próximo passo é o ensaio físico do kernel novo descrito abaixo.

## Kernel do Deck instalado e fluxo corrigido — 30/12/2026

1. O usuário não conseguia instalar o kernel pela b30. A revisão das 11h39 foi recusada antes de qualquer efeito. O plano exigia nenhuma atualização pendente (havia 611) e o índice local já em 7.3.11-10 (estava em 7.3.9-1, de 17/12). A instrução manual com `pacman -Sw` falhava pelo mesmo motivo. Se passasse, cada uma das cerca de vinte chamadas `pkexec` pediria senha própria, com prazo de 120 s. O driver do disco no initramfs não era conferido, e o NVMe é módulo nesse kernel.
2. O Pacman agora recebe o arquivo fixado com `-U`, SHA-256 e assinatura conferidos, sem sincronizar índices. `adapters/deck_kernel_root.py` atende verbos fixos com uma autenticação. O driver do disco raiz precisa estar no initramfs antes da seleção. O esquema do recibo não mudou, e a b30 consegue lê-lo.
3. O usuário autorizou o Fôlego a baixar o pacote após a confirmação da revisão, mesmo em rede sem exceção. Registro em `AGENTS.md`. Outros downloads seguem a regra por rede.
4. Instalação real com o código da branch, operação `45e9ba682d674da7b219def7a0de8d07`, das 12h13 às 12h15min52s. Uma autenticação, quatro etapas confirmadas, temperatura ACPI máxima observada de 44 °C e pelo menos 9.792 MiB de RAM disponíveis. `linux-big73` 7.3.11-10 validado por assinatura. Padrão do GRUB em 7.3.11-10-big, retorno em 6.18.63-3-MANJARO, instantâneo do Timeshift das 08h com o `/boot` anterior.
5. Conferência independente: imagem igual à do pacote, `steamdeck` com alias `acpi*:VLV0100:*`, `steamdeck_hwmon`, `leds_steamdeck` e `extcon_steamdeck` presentes. Dos 182 módulos em uso no 6.18, seis não existem como módulo no 7.3. `nfnetlink` e a criptografia foram embutidos, `bpf_preload` está desligado e `snd_rpl_pci_acp6x` é de outra APU.
6. A inicialização no kernel novo foi conferida depois, no ensaio registrado acima. O estado da ventoinha e a suspensão continuam pendentes. A troca não garante o fim da limitação em 400 MHz. A correção foi distribuída na b31.
7. Testes locais focados com Python gerenciado e HOME/XDG privados, fora do wrapper porque a cota de 20 áreas de QA está cheia. Três casos de `test_ui_options.py` e os de `test_job_layout.py` falham nesse ambiente improvisado. Os três primeiros falham igual no HEAD anterior, e todos passam na CI do commit `a7334e4`, aprovada na branch e no PR. As 15 edições locais anteriores seguem separadas.

## Instalação e publicação da b30 — 30/12/2026

1. A [prévia v0.2.0b30](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b30) foi publicada às 11h32min03s de Brasília. A tag anotada `954303e663e7871bed0201e3cf578700cb296eba`, a instalação e a branch `codex/audit-profile` apontam para `948897e00c0e758d8579169f2fd497f05787746b`. A continuidade avançou por fast-forward. O [PR #17](https://github.com/Misael-art/Folego/pull/17) permanece aberto. Esta passagem segue separada do commit distribuído.
2. A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/52764429636) aprovou 1.869 testes com `./dev test-headless` em 43,03 s e 2.371 com `./dev test` em 138,41 s, dois pulados por perfil. A [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52764438443) confirmou as contagens. As execuções na [continuidade](https://github.com/Misael-art/Folego/actions/runs/52769551110) e na [tag](https://github.com/Misael-art/Folego/actions/runs/52769589436) também passaram. O GitHub Actions concluiu 25 verificações com sucesso em dez execuções. CodeRabbit e Sourcery foram pulados. A troca do padrão do GRUB por outro programa provocava uma recusa classificada como incerta na simulação. O teste de regressão agora verifica que o Fôlego preserva a escolha externa e recusa a operação antes de escrever no GRUB.
3. As [notas da b30](RELEASE-0.2.0b30.md) descrevem o diagnóstico da APU, CPPC, KWin, o adiamento de inventários e a manutenção opcional do Deck. A verificação cobriu o SHA-256 do ZIP da CI, os 241 arquivos de execução do wheel e do sdist, os 1.138 arquivos da fonte completa e os quatro anexos por tamanho e SHA-256 no rascunho e na publicação. As 15 edições locais anteriores ficaram separadas, conferidas por hash e, para a CLI, pelas linhas alteradas no diff anterior.
4. O build e as suítes completas ficaram na CI. No Deck, os testes focados com Python gerenciado incluíram 22 casos de reconhecimento do driver e do menu sintético. Cada etapa usou um único job, sem testes de estresse. A instalação offline em diretório isolado usou uv, Python 3.14.7, Qt 6.12.0 e o wheel de 822.915 bytes. No início da instalação havia 7.395 MiB disponíveis, 218.157 MiB livres, delta de swap zero e ACPI a 71 °C, passivo 100 °C e crítico 105 °C. Estimativa de 192 MiB de RAM e 24 MiB em disco. Havia atividade Gradle. A instalação usou uma CPU lógica em prioridade ociosa. A ativação aguardou o fim da compilação.
5. O ensaio de usuário em KDE/Wayland começou sem compilação concorrente identificada. Uma nova compilação do Gradle começou durante a observação. A janela manteve 744 × 524 nas quatro visões de sensores e resposta. O ensaio incluiu dados sintéticos, troca de visão, marcador, teclado, pausa, Central, Disco, Auditoria, Opções e revisão do kernel sem autorizar a operação. Abertura em 7.589 ms, atraso máximo observado de 1.377,1 ms, RSS máximo de 156.632 KiB. O ensaio breve não comprova fluidez ou estabilidade prolongada.
6. A interface b30 ficou ativa às 11h23min28s. A troca ocorreu após o encerramento da compilação concorrente, com 8.006 MiB disponíveis, sem movimentação de swap na amostra e temperatura ACPI de 69 °C. As 21 identidades de processos observadas foram preservadas. O menu, o atalho, o início automático e a unidade de entrada apontam para a b30. O monitor da b27 continuou ativo com o mesmo PID e passará à b30 no próximo início normal. Recibo em `~/.local/share/folego/releases/0.2.0b30/receipt.json` e cópias das quatro entradas em `before/`. A b29 foi preservada. Evidência privada em `.scratch/apu-b30-9yC0on/`.
7. A consulta real `folego deck-kernel status --json` identificou o Jupiter, o kernel 6.18.63-3-MANJARO, suporte ausente a VLV0100 e catálogo local 7.3.9-1. O único candidato conferido é `linux-big73` 7.3.11-10 do repositório estável. Com a bateria em 40%, a consulta voltou a apontar a proteção da CPU e a divergência do catálogo. Nada foi baixado ou instalado para o kernel, não houve autenticação administrativa nem alteração do GRUB. Transações, falhas, recibos e retorno foram validados por simulação. A inicialização alternativa, a leitura física da ventoinha e a negociação USB-C dependem de uma solicitação futura, quando o host tiver margem e os pré-requisitos forem atendidos.
8. Às 11h07, com alimentação externa, a leitura real da b30 confirmou quatro núcleos a 400 MHz, GPU a 200 MHz, entrega CPPC de 14,3% do nominal e APU a 3,06–3,08 W. As duas máscaras estavam zeradas nessas leituras. A causa da limitação da CPU continua em aberto. Duas consultas excederam o prazo e uma foi adiada. A interface registrou a primeira leitura válida da APU às 11h24min16s, com 2,965 W, pico de 69,25 °C e CPPC de 14,28%. No teste offscreen com o histórico real, 737 pontos foram lidos em 1,85 s. As quatro visões e o marcador de desconexão da fonte das 10h23min35s foram conferidos. Os dados de RPM e USB-C permaneceram indisponíveis com o controlador sem driver. O painel exibiu a cobertura parcial da linha do tempo e da auditoria.
9. A CLI da versão instalada leu 31 amostras entre 11h23min34s e 11h31min21s. Das 28 medições válidas da APU, todas indicaram 400 MHz nos quatro núcleos, potência entre 2,649 e 3,022 W e nenhum sinal de restrição da AMD. A entrega CPPC foi de 14,28 a 14,29% em 26 delas. A ausência de sinais nas amostras não descarta uma proteção externa ou um evento entre coletas. Acompanhar a próxima transição natural de frequência, a versão do monitor de entrada após login normal e a estabilidade prolongada sem induzir carga.

## Instalação e publicação da b29 — 30/12/2026

1. A [prévia v0.2.0b29](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b29) foi publicada às 09h35 de Brasília. A tag anotada `d314e257c4ad4f056872ae7dc5837a57dd0d716d`, a instalação e `codex/audit-profile` têm por alvo `0b7a568cacffb14de647284970f9729d4881582d`. A branch de continuidade avançou por fast-forward. O [PR #17](https://github.com/Misael-art/Folego/pull/17) continua aberto. O registro de entrega segue na branch do PR, separado do commit distribuído.
2. A [CI da branch](https://github.com/Misael-art/Folego/actions/runs/52749178586) aprovou 1.816 testes em 34,09 s com `./dev test-headless` e 2.314 em 111,32 s com `./dev test`, dois pulados por perfil. A [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52749187445) confirmou as contagens. A [continuidade](https://github.com/Misael-art/Folego/actions/runs/52750162820) e a [tag](https://github.com/Misael-art/Folego/actions/runs/52750242169) também passaram. As 25 verificações das dez execuções do GitHub Actions passaram. CodeRabbit e Sourcery foram pulados.
3. A [documentação da b29](RELEASE-0.2.0b29.md) descreve os sinais, a confirmação do contrato USB-C, a preservação das amostras e o recuo após demora do controlador. A conferência de integridade incluiu o digest do artefato do push, os 235 arquivos da aplicação no wheel, no sdist e na instalação, os 1.126 arquivos da fonte completa e os quatro anexos por tamanho e SHA-256 no rascunho e na publicação. As 15 edições locais anteriores ficaram separadas e conferidas por hash, inclusive `pyproject.toml`, `uv.lock` e a CLI.
4. As suítes completas e o build ficaram na CI. No host houve verificações focadas com Python gerenciado, sensores e estados descartáveis e instalação de usuário com uv offline, Python 3.14.7 e Qt 6.12.0. Cada etapa local usou um único job. Para instalar o wheel de 796.087 bytes foram estimados 192 MiB de RAM e 24 MiB de disco. Havia 7.991 MiB de RAM disponíveis, 218.269 MiB de disco, delta de swap zero, sem build concorrente identificado e ACPI a 58 °C com limites passivo e crítico de 100 e 105 °C.
5. A primeira candidata cresceu até 580 px com legendas longas e foi preservada sem ativação. Após corrigir a altura pelo espaço disponível e repetir os gates, o ensaio no KDE/Wayland em uma CPU lógica manteve 744 × 524 nas duas visões. Central, Disco, Opções, Auditoria, seleção, teclado, pausa e retomada passaram com dados sintéticos. A abertura da janela de teste levou 5.146 ms e o pico de atraso observado foi 672 ms com a CPU perto de 400 MHz. RSS máximo de 150.312 KiB. Esse ensaio breve não certifica desempenho prolongado.
6. A GUI da b29 está ativa desde 09h28. A troca preservou as 20 identidades de trabalho e desktop acompanhadas. O menu, o atalho do desktop, o início automático e a unit de entrada apontam para a b29. O monitor já ativo da b27 foi preservado e passará à b29 no próximo início normal. A b28 continua disponível para retorno. Recibo e cópias verificadas em `~/.local/share/folego/releases/0.2.0b29/`, registros privados em `.scratch/sensores-b29/final/`.
7. A janela instalada leu 447 pontos reais com cobertura parcial e encontrou uma desconexão registrada antes da atualização. `folego disk timeline --samples 8 --json` confirmou a janela rotativa, o estado de alimentação e a ausência de RPM. A frequência da CPU já estava na faixa de 400 MHz antes da desconexão intencional e continuou nessa faixa depois dela. A causa permanece indeterminada. O kernel permaneceu inalterado e o dispositivo VLV0100 sem driver associado. RPM positivos e contratos PD foram exercitados com sensores simulados. Para manutenção futura, validar a transição do monitor após login normal, fazer observação prolongada com os gráficos e, somente após uma decisão separada sobre o kernel, verificar os canais físicos. Preservar o arquivo histórico existente.

## Instalação e publicação da b28 — 30/12/2026

1. A [prévia v0.2.0b28](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b28) foi publicada às 07h55 de Brasília com o commit `453fddefcb7af5dea434a8b69851df49abfd4867`. A branch `codex/audit-profile` avançou por fast-forward até esse commit. A tag anotada `3cc2b81f1a7230871354b9296d1ad255eec4d73e` aponta para ele. O [PR #17](https://github.com/Misael-art/Folego/pull/17) continua aberto. O commit posterior de passagem mantém a versão distribuída no SHA testado.
2. Na [CI da branch](https://github.com/Misael-art/Folego/actions/runs/52733520475), `./dev test-headless` aprovou 1.799 testes em 39,70 s e `./dev test` aprovou 2.293 em 143,29 s. Dois testes pulados por perfil. A [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52733528880), a [continuidade](https://github.com/Misael-art/Folego/actions/runs/52734701478) e a [tag](https://github.com/Misael-art/Folego/actions/runs/52734786697) passaram. No SHA publicado, 25 verificações aprovadas. CodeRabbit e Sourcery foram pulados.
3. O artefato do push passou pela conferência do SHA-256. O wheel e o sdist contêm os 234 arquivos da aplicação conferidos com o Git. Os 1.123 arquivos da fonte completa correspondem ao commit. Tamanhos e SHA-256 dos quatro anexos conferidos no rascunho e na prévia pública. Os 15 arquivos de trabalho anterior foram verificados por hash e continuam separados, incluindo a edição local da versão em `pyproject.toml` e `uv.lock`.
4. Instalação de usuário em `~/.local/share/folego/releases/0.2.0b28/`. Python 3.14.7 e Qt 6.12.0 do ambiente gerenciado, uv offline com o wheel pronto, sem compilação local nem dependências globais. Um job, estimativas de 192 MiB de RAM e 24 MiB em disco para instalar, 270 MiB e 6 MiB para a janela de teste. Havia 9.747 MiB de RAM disponíveis, 218.363 MiB em disco, sem atividade de swap e com ACPI a 55 °C, limites passivo e crítico de 100 e 105 °C. Conferidos os 234 arquivos instalados. A b27 foi conservada. As cópias de retorno ficam em `before/` e `autostart-before.desktop` na pasta da b28, junto de `receipt.json`.
5. Na janela isolada de 744 × 524 no KDE/Wayland, a navegação com dados sintéticos passou pela Central, Disco, Opções e Auditoria, incluindo pico térmico, fixação, leitura nova, pausa e retomada. A abertura de teste levou 1.484 ms, com pico de atraso observado de 125,9 ms. A ativação reiniciou apenas a interface do Fôlego. Permaneceram as 18 identidades de trabalho e desktop acompanhadas e o processo do monitor de entrada da b27. Menu, área de trabalho, início automático e unit do monitor apontam para a b28. O monitor passará ao novo executável no próximo início normal.
6. A janela da versão instalada conseguiu abrir um episódio real da própria b28, com cobertura parcial. A queda de frequência reapareceu e a recuperação continua intermitente. Evidência privada em `.scratch/graficos-b28/`. Preservar os registros e verificar a transição do monitor no próximo login. Segue pendente a observação de duas horas em condições normais, com o orçamento original.

## Gráficos do diagnóstico para Linux e KDE — 30/12/2026

1. O [PR #17](https://github.com/Misael-art/Folego/pull/17) continua aberto em `codex/thermal-relief-20261126`. Em `d6a6eb2`, o gravador antecipa a entrada na margem térmica com os limites de armazenamento existentes e no máximo uma antecipação térmica por minuto. Em `29e680b`, o leitor separa as inicializações, cruza a auditoria com a linha do tempo e omite da projeção as amostras sem identidade ou sem informação de qualidade. A interface e a documentação estão em `8a7ea8bf4d1c72fdd69beef9be6f3eb81045e47f`.
2. A janela abre por Opções → Diagnóstico, Disco → Saúde do host ou pela linha selecionada na Auditoria. A série ao vivo usa a leitura da Central. Fixar o gráfico não pausa o monitoramento. Selecionar um incidente mostra cinco minutos antes e depois dele. A janela indica cobertura parcial e omite valores antigos da APU. Novas entradas do journal são consultadas ao reabrir ou atualizar. Os dados ficam no host.
3. Reprodução inicial com `./dev test-headless tests/test_host_timeline.py::test_short_thermal_spike_reaches_history_between_pulses`. Perdiam-se duas entradas na margem térmica. O ambiente atingiu a cota de 20 execuções locais. Preservamos os resultados. Com a CPU do Jupiter limitada, os testes completos ficaram no GitHub. Em Python 3.14.7 dos ambientes gerenciados, chamadas diretas isoladas e sequenciais passaram em quatro casos da linha do tempo, cinco de dados, quatro da interface e dois de layout. Qt offscreen e verificação da navegação em janela própria no KDE/Wayland, incluindo as três entradas, pausa e retomada. As verificações de navegação usaram dados sintéticos. Leituras históricas reais apenas para conferência visual, com cobertura parcial em dois boots. Evidência privada em `.scratch/graficos-20261230/`.
4. Para `8a7ea8b`, a [CI da branch](https://github.com/Misael-art/Folego/actions/runs/52728764488) e a [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52728772025) passaram, incluindo pacote e CLI. No push, `./dev test-headless` aprovou 1.799 casos em 42,69 s e `./dev test` aprovou 2.293 em 107,85 s. Dois testes pulados por perfil. A verificação da prévia Windows também passou na [branch](https://github.com/Misael-art/Folego/actions/runs/52728764529) e no [PR](https://github.com/Misael-art/Folego/actions/runs/52728772053). A nova interface é a aplicação Qt do Linux.
5. A b27 permanece instalada. Este incremento não alterou o perfil de energia, a ventoinha, o início automático, a branch de continuidade nem a versão distribuída. Os 15 arquivos locais anteriores de acessibilidade e empacotamento continuam separados e conferidos por hash. Ficam para acompanhamento o uso prolongado com a janela aberta em condições normais e a revisão da retenção dos testes locais. A verificação curta não certifica duas horas de uso.

## Distribuição e verificação da b27 — 30/12/2026

1. A [prévia v0.2.0b27](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b27) usa o commit `285661624b14e4779047068410e0d0efd2aff861`. O [push](https://github.com/Misael-art/Folego/actions/runs/52712758487) executou `./dev test-headless` com 1.792 aprovados em 35,24 s e `./dev test` com 2.282 aprovados em 110,28 s. Dois testes pulados por perfil. O [PR #17](https://github.com/Misael-art/Folego/pull/17) continua aberto. Após o fast-forward de `codex/audit-profile` e a tag anotada `3906ab6a8aa39ce47104fe8c2190768c2e453dca`, o mesmo SHA registrou 25 verificações aprovadas. CodeRabbit e Sourcery foram pulados.
2. Verificação local de baixo custo na raiz registrada. `git diff --check 1299a95..2856616`, revisão das mudanças e conferência por conteúdo dos 15 arquivos com trabalho anterior. No Python gerenciado, chamadas diretas em ambientes descartáveis cobriram 6 casos de frequência, 23 de admissão e recuperação, 7 de sensores, 4 de vídeo e 4 da janela e CLI. Os testes completos ficaram no GitHub devido à limitação contínua do processador.
3. O artefato do push passou pela conferência de SHA-256. O wheel e o sdist correspondem aos 230 arquivos da aplicação. A fonte compactada do GitHub corresponde aos 1.116 arquivos do commit. Os quatro anexos da publicação conferem por tamanho e SHA-256. Versão anterior e arquivos de retorno preservados. As evidências locais ficaram em `.scratch/release-b27/` com cerca de 26 MiB, separadas dos arquivos distribuídos.
4. Instalação de usuário em `~/.local/share/folego/releases/0.2.0b27/` com Python 3.14.7 e Qt 6.12.0. Um wheel já construído, uv offline sem compilação e sem instalar dependências globais, um job. Antes da instalação havia 8.672 MiB disponíveis, 218.456 MiB livres em disco, sem atividade de swap, ACPI a 66 °C e limites passivo e crítico de 100 e 105 °C. Estimativas de 192 MiB de RAM e 24 MiB de disco para instalar e 270 MiB de RAM e 6 MiB de disco para a navegação privada. A GUI foi a única unidade reiniciada. Os 17 processos de trabalho e de desktop acompanhados permaneceram. O monitor de entrada conserva o processo b26 e passa à b27 na próxima inicialização normal. Atalhos, autostart, monitor e identidade das unidades conferidos.
5. `folego disk health --json` confirmou a ausência de driver associado ao controlador de RPM. `folego session capacity --ram-mib 512 --disk-mib 128 --destination . --rechecks 0 --json` devolveu `wait` pelo piso de 400 MHz, sem consultar a raiz de temporários e sem lançar carga. Em janela Wayland isolada, Central → Disco mostrou os dados e o aviso foi testado com destino local. Primeira pintura em 6.062,4 ms, atraso máximo de 890,1 ms, acima da referência de 500 ms. A navegação funcional não certifica o ensaio prolongado.
6. No monitor instalado, a sequência das 05h40min42s às 05h41min07s foi `floor`, `observing`, `low`. O agente recebeu o pedido de alívio. Às 05h46, `disk timeline --boot-id ID --samples 60 --json` retornou 28 leituras em ordem sem duplicação, com quatro páginas na janela rotativa e cota principal saturada. Das 23 leituras da b27, uma teve timeout inicial de vídeo e 22 trouxeram GPU a 200 MHz e APU entre 2,652 e 3,839 W. A temperatura ACPI variou de 66 a 68 °C e a proteção permaneceu em espera. Os campos incompletos do DRM continuam identificados como parciais.
7. Próxima validação em uso normal após recuperação física. Conferir a primeira retomada real e a transição do monitor no próximo login. O teste contínuo de duas horas continua pendente com o orçamento original. Preservar o trabalho separado de microfone, as evidências de incidente e os limites de armazenamento.

## Proteção do Jupiter e histórico b27 — 30/12/2026

1. Os P0 estão em `3488638` (piso desde o primeiro boot), `5156185` (admissão), `a0f5200` (telemetria da APU) e `9cdda2c` (tacômetro). Os P1 estão em `c3c92c9` (margens térmicas), `a9c0ecc` (recuperação compartilhada) e `6b58702` (janela rotativa). O aviso da bandeja está em `fee51c2`. O [push](https://github.com/Misael-art/Folego/actions/runs/52712097991) e o [PR](https://github.com/Misael-art/Folego/actions/runs/52712104656) de `b4fe4ae` passaram em dez verificações, com duas revisões externas puladas.
2. A amostra das 05h30min36s motivou a correção `54570e2`. A segunda maior frequência de oito CPUs evita considerar um pico isolado como recuperação. Consulte o [diagnóstico](ROADMAP-RESILIENCIA-HOST.md) e os [limites da prévia](RELEASE-0.2.0b27.md). A origem da restrição física permanece desconhecida.
3. O host operava perto de 400 MHz. Mantive builds e suítes completas nos runners do GitHub. No ambiente gerenciado, executei em série funções de teste isoladas de frequência, admissão, vídeo, ventoinha e rotação, com estados privados e sem carga sintética. As alterações anteriores de microfone e as versões locais em 15 arquivos ficam fora dos commits. Não usar o checkout com essas mudanças para criar o pacote.

## Validação e distribuição da b26 — 28 e 29/12/2026

1. O commit de distribuição `3a695d74003c5028cbff72d6b6458ea2b43d39ae` passou nas dez verificações do [push](https://github.com/Misael-art/Folego/actions/runs/52432229525) e do [PR #17](https://github.com/Misael-art/Folego/actions/runs/52432235386). CodeRabbit e Sourcery foram pulados.
2. O primeiro `./dev check` que obteve reserva no checkout com as alterações locais da b25 parou na etapa sem Qt. Foram 11 falhas nos testes novos de ganho do microfone e uma de prazo no teste de backup (419,82 ms na primeira tentativa e 13,29 ms na repetição para limite de 200 ms). Esse resultado permanece em `.scratch/release-b26/full2.log`. Não incluí a b25 na distribuição nem alterei os limites.
3. No Deck, a fonte completa extraída para QA privada passou em `./dev check` com os mesmos resultados do GitHub. Foram 1.756 testes sem Qt em 72,17 s e 2.244 com Qt offscreen em 233,38 s, dois pulados por perfil. `git diff --check 8922e3e 3a695d7` conferido no checkout. Python 3.14.7, PySide6 6.12.0, um job offline com `folego session run`, estimativa de 1.750 MiB de RAM e 3.300 MiB em disco. Na admissão havia 7.887 MiB de RAM disponível, 231.136 MiB livres em disco e 58 °C, passivo a 100 °C. Na telemetria a cada 18 s, mínimo de 7.476 MiB e máximo de 78 °C. O checkpoint liberou a etapa gráfica e o launcher avisou sobre paginação e recuperação. Prova em `.scratch/release-b26/clean.log`.
4. A fonte completa confere com 1.113 arquivos do commit. O wheel e o sdist conferem com os 228 arquivos da aplicação. A instalação usa um ambiente de usuário exclusivo e as dependências Qt gerenciadas.
5. No KDE/Wayland com monitor externo ligado, o pacote instalado abriu uma janela isolada sem pedir foco. A navegação do painel para a saúde do host mostrou corretamente os 6,5 s após o journal. A primeira pintura ocorreu em 1.398,3 ms e o primeiro pulso em 2.024,7 ms. A abertura real pela bandeja registrou o primeiro pulso em 2.093 ms. São observações pontuais. A tentativa de ativação que encontrou uma consulta em curso parou antes de alterar o início automático. Verificados o processo anterior, o recibo e o backup, a troca reiniciou apenas a interface do Fôlego. O monitor de entrada manteve o PID e as 33 identidades acompanhadas foram preservadas. A b24 e o backup do início automático continuam disponíveis. Conferidos os 228 arquivos instalados contra o wheel.
6. A b26 salvou seis amostras do incidente em diretório privado. Após conferir o plano de um único boot encerrado, `disk timeline-archive` arquivou 4.193.186 bytes sem perda. Hash e consulta histórica conferidos. A linha do tempo ativa voltou a gravar a cada 15 s com qualidade `ok` e cerca de 4 MiB de margem. A cota segue em atenção. A GPU AMD e a resposta do KWin foram observadas. O diagnóstico de vídeo indica cobertura parcial por falta de estado de conexão no conector Writeback. A saída externa estava conectada e habilitada. As evidências continuam insuficientes para atribuir a origem do travamento.
7. Avanço por fast-forward da branch `codex/audit-profile` para o commit testado. A tag anotada `c8bd0ab6b124aac6982141ab1d211ae18845a5bf` aponta para esse commit. A [prévia v0.2.0b26](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b26) foi publicada em 29/12 às 00h05 de Brasília. Os quatro anexos conferem em tamanho e SHA-256 no rascunho e após a publicação. Foram 25 verificações aprovadas no total, incluindo [tag](https://github.com/Misael-art/Folego/actions/runs/52437344329) e [branch de continuidade](https://github.com/Misael-art/Folego/actions/runs/52437308798). O PR #17 continua aberto. O commit posterior de passagem mantém a tag no SHA testado.
8. Próximos passos incluem revisar a cota em uso normal, separar a conclusão das alterações locais de microfone e avaliar a estabilidade por duas horas com o orçamento original. Os arquivos privados de QA da fonte distribuída ficam em `.scratch/q26/.scratch/dev-tests/`. O instalador manteve a versão anterior. Nenhum teste forçou o travamento.

## Resiliência do host e diagnóstico de vídeo b26 — 28/12/2026

1. PR #17 aberto. O diagnóstico do congelamento com perda de sinal no monitor externo e desligamento pelo botão permanece inconclusivo. A amostra das 22h00min45s ficou 6,543 s depois do último evento retido do journal no mesmo boot. Essa diferença não mede a duração do congelamento. A linha do tempo tinha apenas 47 bytes livres na cota interna e operava em contingência.
2. Começamos pela cota e pela preservação das últimas amostras em 77a220b e df6cb82. A ordem dos eventos e os sinais de vídeo estão em 71e8408 e 510405e. Atribuição de CPU, paginação, medição de concorrência e reavaliação entre lotes estão em 979c0cd e 1722ceb. A coleta retoma após o arquivamento em a256fe1. A abertura escalonada e os tempos da interface estão em acf8147. O último commit de código 7f93e0f exige identidade do boot e recupera a janela mesmo quando restou um JSONL mais antigo. Consulte as [notas da b26](RELEASE-0.2.0b26.md).
3. O trabalho local anterior da b25 em acessibilidade foi preservado separado. A origem para distribuição é o commit limpo da b26. Os primeiros testes remotos detectaram dez falhas no perfil sem Qt. Após as correções, [push](https://github.com/Misael-art/Folego/actions/runs/52430575121) e [PR](https://github.com/Misael-art/Folego/actions/runs/52430580716) passaram em 09ad5f9, com 1.754 testes sem Qt e 2.242 com Qt, dois pulados por perfil. A validação da regressão de rotação está registrada acima.
4. No Deck, 107 testes direcionados passaram em 7,78 s com Python 3.14.7 e Qt offscreen. Comando `./dev test tests/test_host_timeline.py tests/test_host_guard.py tests/test_host_audit.py tests/test_display_health.py tests/test_workload_capacity.py tests/test_ui_host_guard.py tests/test_ui_history.py`. Um job lançado por `folego session run`, estimativas de 930 MiB de RAM e 600 MiB em disco. Disponíveis 8.162 MiB, 231.225 MiB em disco e 59 °C com passivo a 100 °C. A checagem integral local foi inicialmente adiada para preservar outro trabalho participante. Provas privadas em `.scratch/release-b26/`.
5. Manter o monitor de entrada e a sessão de trabalho. Acompanhar a cota, a resposta do KWin e o pulso da interface. Ainda falta um ensaio contínuo de duas horas na b26 segundo o orçamento original. O ensaio da b24 abaixo continua reprovado.

## Release Linux b24 — 27/12/2026

1. Retomada com checkout limpo em `f2269fddf83023155e94ca46be04829f4aa81d47`, mesmo SHA da branch do PR 17. Só o documento de passagem difere do commit de produto `13c1606`. A prévia b23 ficou como rascunho independente. Scripts e provas privadas ficam em `.scratch/release-b24/`.
2. `bash .scratch/release-b24/wait.sh live ~/.local/share/folego/releases/0.2.0b24/venv/bin/python -I .scratch/release-b24/live.py`. PID instalado 1947156, menu do Plasma identificado por PID e serviço SNI. Ações reais Copiar e Colar enviadas via D-Bus ao menu, recebidas pelo campo Qt descartável em foco com memória própria, texto conferido. Teclado abriu sem roubar foco, sem mudança no hash das regras do KWin e fechou. A área de transferência pessoal continha conteúdo formatado e foi preservada. Prova em live.log.
3. `bash .scratch/release-b24/wait.sh releasecheck bash .scratch/release-b24/check.sh`. No clipboard offscreen privado, os 16 modelos coincidiram integralmente e o texto Custom de exemplo retornou 123. Instância nativa isolada com saída ativa, abertura em bandeja e entrega via D-Bus. Conferi um modelo, o worker Custom, abertura de Reparo e alfa zero sob os atalhos da mini ao alternar snes-us, ps2 e snes-us. Nenhum reparo ou macro pessoal executado. Provas em releasecheck.log, clipboard1 e native2. Mesmo launcher, 480 MiB RAM e 512 MiB em disco, um job e telemetria de 18 s.
4. Wheel idêntico ao instalado. Conferi o runtime e o sdist contra o commit de publicação. Gerei nova fonte completa para incluir a passagem, conferi 1108 arquivos e validei SHA256SUMS. Arquivos finais em dist, distintos da fonte anterior em packages. Rascunho b24 499401797 com quatro tamanhos e SHA-256 conferidos contra o GitHub.
5. Ensaio contínuo da b24 no pacote instalado, unidade transitória folego-qa-b24-endurance.service, início às 06h58, PID 1964408. Comando na raiz `bash .scratch/release-b24/wait.sh soak bash .scratch/release-b24/soak.sh endurance 7200 60`, política original em docs/reviews/2026-10-18/desktop-validation/soak-budget.json. Offscreen, estado privado e coletor sintético. No início, 5580 MiB disponíveis, 241946 MiB livres em disco, 64 °C, passivo a 100 °C. Aos 11,06 s já houve um atraso máximo de 602,2 ms para limite de 500 ms. Não somar execuções nem ocultar o pico. Resultado final abaixo.
6. Às 08h58, execução concluída em 7200,041 s. **Reprovada em um dos 27 critérios**, o máximo de 602,2 ms já observado nos primeiros 11 s. Um único atraso acima de 500 ms. Percentil 99 até 5 ms. CPU 2,31% de um núcleo, crescimento de pico de RSS 1,26 MiB, 120 trabalhos, 20 cancelamentos, 80 resultados para 80 intenções, 40 manifestos e 140 execuções privadas. Evidências em endurance/report.json e endurance/analysis.json. Próximo diagnóstico sugerido é separar o tempo de construção da janela, primeira pintura e primeiro pulso sem mudar o orçamento. A prévia não certifica estabilidade prolongada nem retomada após repouso.
7. Dez verificações do SHA passaram, CodeRabbit e Sourcery pulados. [CI do push](https://github.com/Misael-art/Folego/actions/runs/52090120683) e [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52090127599). O guard recusou usar a referência da branch de revisão como origem para outra branch. O envio normal com SHA explícito avançou codex/audit-profile por fast-forward desde 648cc2e. Registrei a autorização da tag no registro Projects e confirmei a tag anotada `4eb841b7e14f672efeedf1e8d6928e06040b0ba1` apontando para o SHA acima. Sem force ou merge.
8. [Prévia v0.2.0b24](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b24) publicada às 08h59 de Brasília, ID 499401797. Notas com a limitação do ensaio e os [passos de instalação](RELEASE-0.2.0b24.md). Quatro arquivos com tamanho e SHA-256 conferidos no rascunho e após a publicação. O commit documental posterior não altera a tag.

## Atalhos da bandeja — 27/12/2026

1. Pedido de seis atalhos. Menu nativo com Copiar, Colar, Teclado e Reparo na primeira seção. Prompts por categoria e Custom por tipo na segunda. Reparo abre Acessibilidade, sem aplicar efeitos. Teclas e teclado usam o controlador do widget. Personalizações usam a revisão salva e o ID, sem enviar o conteúdo do texto para o menu do Plasma. O editor atualiza a lista e há recarga explícita para alterações externas.
2. Preparação para QA. Sob .dev/test.lock, verifiquei dono, caminho, término e ausência dos PIDs dos três ensaios anteriores desta sessão. Mudei run-43zvhrqp, run-uoxap6b0 e run-uxs9gibe para .scratch/dev-tests-reviewed/20261227-b23 preservando os inodes 22496446, 23168167 e 23168988. Nenhum descarte. Mantidos os limites do wrapper.
3. Commit de produto `13c1606bfa6af2883323aebd3db3e5213e5733d8`. Launcher participante, um job, 480 MiB RAM e 512 MiB disco, telemetria a cada 18 s. Adiado por carga concorrente e paginação. Na execução local, `./dev test tests/test_ui_tray.py tests/test_ui_main_window_tabs.py tests/test_ui_custom_prompts.py tests/test_ui_desktop_shortcuts.py` passou 91 testes em 18,14 s (run-yhsczy1a).
4. Artefatos privados em .scratch/release-b24, build offline, verificação de 1108 arquivos da fonte e conteúdo do runtime com Git. SHA-256 do wheel `956572881aa034d121b2d2dcc75e126e0ab8ff49497808231f9df28dcb73683f`. Python 3.14.7 e Qt 6.12 gerenciado por .dev. Em sessão Plasma Wayland com saída ativa, inicialização em bandeja em HOME isolado, eventos do menu D-Bus do processo de teste, verificação da seleção de modelo e texto, entrada em Acessibilidade. Instrumentei o destino das teclas, teclado e área de transferência sem enviar a aplicações reais. Evidência em package.log e native1/tray-quick.png.
5. Ativa às 06h45 no PID 1947156, zero reinícios, PID do monitor de entrada e 41 identidades preservados. A mini estava ativa antes da atualização e continuou visível. Conferi as seis ações no menu exportado pelo PID instalado (sni.log) e as três entradas de inicialização. Recibo e backup sob ~/.local/share/folego/releases/0.2.0b24. Seguir a revalidação de reversão descrita abaixo.
6. O PR 17 passa a incluir os atalhos. Antes da atualização da branch, o SHA da b23 tinha três sucessos, sete jobs na fila e duas revisões puladas. O workflow cancela execuções substituídas. A b23 segue em rascunho, não confundir os checks dos dois SHAs nem publicar por conta do avanço da branch. Conferir os checks do incremento no PR antes de qualquer publicação.

## Mini e somente bandeja — 27/12/2026

1. O PR 17 em `fc69fe8` teve dez checks aprovados e dois pulados. A unidade b22 iniciou em 26/12 às 23h20 após liberação do launcher. Resultado em `.scratch/release-b22/endurance/analysis.json`. **Reprovado** em um critério. Em 7200,057 s, Qt offscreen, coletor sintético, 120 trabalhos e 20 cancelamentos concluídos, 80 resultados para 80 intenções, CPU 2,27% de um núcleo, crescimento de pico de RSS 1,17 MiB, p99 até 5 ms, um atraso de 596,1 ms para limite de 500 ms. Esse pico já aparecia na amostra de 10,49 s. O relógio inclui a criação da janela antes do primeiro pulso. Não há evidência suficiente para atribuir a causa a um componente. Não excluir inicialização nem ampliar o limite.
2. O usuário mostrou o fundo opaco sob a mini e pediu uso apenas pela bandeja. Na b23 a faixa de atalhos da mini preserva apenas os fundos dos controles. A escolha imediata está nos três menus. A preferência de abertura é opcional. A falta de bandeja ao selecionar preserva a Central. Versão anterior preservada e sem novas permissões de automação.
3. `fd8e1ca` enviado à branch de revisão. Em `run-uoxap6b0`, 157 testes passaram e um falhou pela lista antiga de opções. O log também mostrou callbacks de controladores já destruídos. O commit `921f9536bd9d3698dc5ec8adac986ce6763a1c04` ajustou a expectativa exata e vinculou os timers ao ciclo da Central. No launcher com 480 MiB de RAM e 512 MiB de disco, um job e telemetria a cada 18 s, `./dev test tests/test_ui_compact.py tests/test_ui_main_window_tabs.py tests/test_ui_tray.py tests/test_ui_console_themes.py` passou 158 em 78,88 s sem RuntimeError (`run-uxs9gibe`). Os 20 espaços de QA precisam de revisão antes de outra suíte. Não descartar históricos.
4. Artefatos locais em `.scratch/release-b23/packages`, build offline com uv gerenciado e Python 3.14.7. `package.log` e `package-proof.json` identificam a origem local (actions_run 0), SHA-256 do wheel `524aed1c7c6c77e0a8936b7f502eda452a57c2f85249effc2a0e4811398e935a`. Comparei 226 arquivos de runtime com o Git, o sdist e os 1108 arquivos da fonte completa. O pacote instalado usa Qt 6.12 do ambiente .dev, que deve ser preservado.
5. No Plasma Wayland com saída ativa, a janela privada do pacote instalado confirmou alfa zero no espaço sob a mini e retorno por StatusNotifierItem após uso exclusivo da bandeja desde mini, barra e Central. KWin sem janela nesses três casos. Encaixes, pausa e expiração conferidos. Capturas em `native1/` sob a pasta privada da b23. Dados sintéticos.
6. Ativação às 06h11. A GUI passou de 1313345 para 1902472, com as 40 identidades observadas preservadas, inclusive o monitor de entrada. Menu, desktop e autostart apontam para b23. Cópia anterior e receipt.json em `~/.local/share/folego/releases/0.2.0b23/`. Para reverter, seguir a revalidação da b22 descrita abaixo. Uma consulta GetProperty do menu expirou sem efeito. GetLayout confirmou o item Somente bandeja do PID instalado. Acionei esse item uma vez e confirmei ícone ativo, nenhuma janela e zero reinícios às 06h12. Preferência de abertura preservada.
7. [PR 17](https://github.com/Misael-art/Folego/pull/17) atualizado. Rascunho GitHub 499366710 para `v0.2.0b23`, target `921f9536bd9d3698dc5ec8adac986ce6763a1c04`, com quatro tamanhos e hashes conferidos. Às 06h18, dez jobs do GitHub ainda em fila e dois checks pulados. [CI do push](https://github.com/Misael-art/Folego/actions/runs/52085828318) e [CI do PR](https://github.com/Misael-art/Folego/actions/runs/52085830816). Não criar outro rascunho. Não mover a tag b22. A prova extra de abertura direta no compositor e alternância claro/escuro foi adiada duas vezes por concorrência e depois DP-1 entrou em repouso. Abertura na bandeja testada offscreen. Com saída ativa e capacidade, usar `bash .scratch/release-b23/wait.sh start3 ~/.local/share/folego/releases/0.2.0b23/venv/bin/python -I .scratch/release-b23/start.py light native`. Não despertar a sessão para QA.
8. Retomada da publicação após confirmar gates do SHA acima e os hashes no rascunho. Conferir referências e autorização no registro Projects, avançar a continuidade por fast-forward, criar tag anotada no SHA validado, conferir o destino remoto e publicar o rascunho como prévia. Comparar os hashes publicados com SHA256SUMS. Não usar o HEAD de documentação como alvo. Nenhum merge.

## Prévia Linux 0.2.0b22 — 26/12/2026

1. O usuário autorizou instalação, execução, validações, commit e release. Base instalada da GUI b21+entrada.e2a2e0c085. Preservar a unidade de entrada b21+historico.3ed27db00a e as opções do usuário. Não mesclar o PR.
2. Versão, lockfile, guia de instalação e notas em `6a2a507a0d66016e062a17633f28b3905e3f9bf1`. O hook recusou o nome abreviado HEAD. O push com as referências completas cadastradas foi aceito e conferido na branch do PR 17.
3. Pacote da execução [52040658087](https://github.com/Misael-art/Folego/actions/runs/52040658087), artefato 17947921951, ZIP conferido por SHA-256 `3f81f54cc71d2c7affe847dc9a5fdfe729c2a4d39e475c02786d2c39805229ad`. Recibos privados e scripts de preparação em .scratch/release-b22. A carga usa o launcher headless com o XDG de estado do host, um job, estimativa de 480 MiB de RAM e 512 MiB de disco. Primeira tentativa adiada pela suíte concorrente.
4. Rejeitei o pacote de 6a2a507 antes da instalação. Ambos os jobs gráficos do CI encontraram uma segunda consulta de geometria para leituras iguais. As duas tentativas seguintes do launcher aguardaram paginação e outra suíte. Ajustei a altura no evento de layout e separei o fim da animação da gaveta de uma troca de tela. Nenhuma asserção do teste original mudou. Correção `648cc2e`. Para reservar espaço no limite de QA, conferi os recibos de três execuções finalizadas e superadas do lote anterior e preservei as árvores completas sob trava, mesmo dispositivo e inodes, atualizando os caminhos no registro da interface.
5. A [execução corrigida](https://github.com/Misael-art/Folego/actions/runs/52041267128) passou pacote, CLI, suíte headless e Qt. O [PR 17](https://github.com/Misael-art/Folego/pull/17) exibiu dez sucessos e duas revisões puladas no SHA `648cc2e2f21cf2cb727e037172c0da5b6152811d`. Artefato 17947219791 conferido com SHA-256 `7dfb21f470395d306b79fe8fc2ce4e4e97eb301737342f6bcc09afa36eabf024`.
6. O launcher adiou o recorte local por paginação e concorrência. Quando autorizou a carga, comparei 226 arquivos de execução no wheel e as fontes do sdist com o commit, além dos 1107 arquivos da fonte completa. SHA-256 do wheel `5a23c60f46c1062a3d697e038bb061e66688fd091b443c738438ff3c8dea4d3d`. Instalação offline em `~/.local/share/folego/releases/0.2.0b22`, venv próprio com Python 3.14.7 e vínculos ao Qt 6.12.0 gerenciado em .dev. Manter esse ambiente. `./dev test tests/test_ui_compact.py tests/test_ui_main_window_tabs.py tests/test_ui_console_themes.py` passou 138 testes em 78,08 s (run-43zvhrqp).
7. Primeira ativação revertida por um auxiliar ainda em execução na checagem após dois segundos. Conferi a identidade da GUI restaurada e o hash da entrada anterior. Segunda ativação com espera limitada pelo término dos auxiliares e validação da mesma identidade. Ativa às 23h08 de 26/12, PID 1313345, zero reinícios, mini 625 × 46 observado no KWin. Atalhos de sessão, menu e desktop apontam para b22. Monitor de entrada mantido no PID 410082. Recibos receipt-attempt1.json, receipt.json e cópias autostart-before*.desktop na nova versão. Para reverter, validar a unit e os processos atuais, conferir se a entrada gerenciada não teve alterações e restaurar a entrada comprovada antes de recarregar somente a GUI.
8. Avancei codex/audit-profile de 062dfc5 até 648cc2e por fast-forward. Tag anotada `4cf04bdc279d4ef731f4eea8d114ccd23c4e192b` autorizada para esse SHA no registro de Projects. [Prévia v0.2.0b22](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b22) publicada às 23h09, ID 499082342. Os tamanhos e SHA-256 dos quatro arquivos conferem no rascunho e após a publicação. Nenhum merge.
9. O SHA de passagem `408e927` recebeu dez sucessos e dois checks pulados no PR 17. No pacote instalado, a janela isolada com dados sintéticos (Python 3.14.7, Qt 6.12, Wayland, DP-1 ativo em 2560×1080) passou por Central, compacto, mini, laterais, topo, pausa, retomada, expiração e restauração pela bandeja e pela barra. Evidência privada em `.scratch/release-b22/probe.log` e `native1/`.
10. Ensaio isolado de 25,046 s com três trabalhos concluídos. Antes de 120 s faltava a contagem inicial de widgets e o analisador falhou com KeyError. Corrigi a ferramenta para registrar crescimento desconhecido e reprovar a medição. Reanálise com a política original em `trial/analysis.json` recusada por duração, aquecimento, CPU, tendência de RAM, widgets, pico de atraso (636 ms) e escrita. Não somar à prova longa.
11. A pedido do usuário, movi a janela instalada pelo centro da alça com mouse temporário uinput. Primeiro movimento confirmado, mas a comparação textual de 624,9999999999998 com 625 interrompeu a prova. Repetição comparando pixels lógicos no KWin em `drag2.log` confirmou (1573,323) → (1476,383) → (1668,264), a um pixel por eixo da origem (1669,263). Mesma janela de 625×46 sem abrir outra janela do Fôlego. Mouse virtual removido. Não certifica hardware físico nem retomada com a tela desligada.
12. Às 23h16 enfileirei a unidade temporária `folego-qa-b22-endurance.service` atrás de outra suíte. Comando privado na raiz do projeto `bash .scratch/release-b22/wait.sh soak bash .scratch/release-b22/soak.sh endurance 7200 60`. Consultar a unidade com systemctl --user e conferir `soak-host.log`, `soak.log`, `endurance/report.json` e `endurance/analysis.json` sob `.scratch/release-b22/`. Não duplicar a carga. Aceite exige execução contínua completa e análise aprovada com `docs/reviews/2026-10-18/desktop-validation/soak-budget.json`.

## Interface validada localmente — 26/12/2026

Código `db74125` e `3ea2348`. O `./dev check` passou nos dois perfis e o KWin confirmou o fluxo com DP-1 ativo. A instalação e a publicação posteriores estão registradas acima. [Etapas, evidências e limites](INTERFACE-2026-12-26.md).

## Espera automática por concorrência — 26/12/2026

Código `7849e9f6e15992480a3b500378fe2b729a768a2c` no
[PR 17](https://github.com/Misael-art/Folego/pull/17). Nesse SHA, dez verificações passaram
e duas revisões foram puladas.

Substitui o padrão da seção anterior sobre admissão. Em 199 sessões
concluídas, 82 duraram mais de um minuto e o percentil 95 foi de 269 s.
Sem a opção `--rechecks`, a concorrência na primeira medição ativa até
15 pausas de 20 s fora da trava. Até três dessas pausas podem absorver
pressão transitória após a liberação. As opções explícitas continuam
válidas. Sem espera automática pela própria sessão, fontes incertas ou
limites de temporários que exijam revisão. A espera não cria fila durável
nem garante a ordem de início.

No Jupiter, KDE, Btrfs com 241 GiB livres e limite passivo de 100 °C,
usei a CLI editável `.dev/venv-headless/bin/folego` com o mesmo estado
da sessão do KDE, um job de cada vez. As duas compilações passaram por
`session capacity` e `session run` sem `--rechecks`, com a mesma estimativa
na consulta e no lançamento. Nenhum perfil foi reconfigurado.

- SteamZero, 512/160 MiB, 6042 MiB disponíveis, pico recente de 80 °C.
  Após nove pausas, `.venv/bin/python -m compileall -q -j 1 src/steamzero`
  produziu bytecode para os 368 módulos em cache privado, 11 MiB.
  Sem wheel, instalação ou publicação.
- RetroDevStudio, 1680/500 MiB, 6033 MiB disponíveis, pico recente de
  80 °C. Com o PATH do atalho, ambiente READY. A execução de
  `bash scripts/new-host.sh --run npm run build -- --outDir DESTINO`
  passou com o aviso de tamanho do Vite. Duas entradas HTML verificadas,
  3,4 MiB em área privada. Recibo na sessão
  `2026-12-27T01-18-05-574Z-1235441` do projeto. O build nativo de desenvolvimento
  (2800/6000 MiB) continuou aguardando. Após a suíte, a leitura encontrou
  6228 dos 6896 MiB necessários e uma página de swap lida. Próxima prova
  quando houver margem, pelo atalho de desenvolvimento do projeto.

Após 13 pausas automáticas, a execução com 450/80 MiB, Python 3.14.7,
6148 MiB disponíveis e pico recente de 81 °C passou 158 testes em 9,99 s
no `run-r9k2l8bu`. Comando `./dev test-headless tests/test_{workload_capacity,job_layout,runtime_protection,host_audit,cli_sessions,session_resilience,accessibility}.py`.
QA anterior superado `run-xjxeefun` preservado sob trava em
`.scratch/dev-tests-reviewed/20261226-admission`. A execução local de
`./dev check` da frente de interface, com mudanças locais fora do commit,
registrou 1742 aprovados e dois pulados no headless. No Qt, 2222 passaram,
dois foram pulados e três falharam em tema, histórico de /tmp e título da
janela. Preservar a edição de interface e seu acompanhamento separado.

## Início de tarefas no SteamZero e RetroDevStudio — 26/12/2026

Código `27c94f930931b5ae8a750027ff910d5366dcab04` confirmado em
[PR 17](https://github.com/Misael-art/Folego/pull/17), incluindo os seis
commits locais anteriores de temporários e verificação de referências.
Na conferência desse SHA, oito checks passaram, os dois de Qt offscreen
estavam em andamento e duas revisões foram puladas. A etapa privilegiada
do monitor continua pendente.

Nos registros de capacidade da sessão examinada do SteamZero, 21 esperas
somente por swap, 11 delas por uma ou duas páginas, além de recusas por
RAM e concorrência. Na amostra de 40 consultas do RetroDevStudio, sete
esperas só por paginação e 16 com sessão ocupada. A CLI agora confirma
uma leitura isolada de até 1 MiB com mais dois segundos sem paginação e
nova medição de todas as condições. Em `session capacity` e `session run`,
a opção `--rechecks 3` permite até três pausas de 20 s sem segurar a
trava, antes do primeiro efeito. Detalhes e limites no [README](../README.md).

Com 16/16 cadastros no KDE, um TMPDIR de sessão novo deixou de exigir
outro registro. A operação usou a raiz padrão privada já migrada e manteve
os 16 registros. O script do RetroDevStudio exige `grep -qx ready`, validado
com 1820/245 MiB. Três tarefas do próprio projeto terminaram com código
zero durante a verificação. A abertura com recompilação de 2800/6000 MiB
exige 6896 MiB disponíveis e continuou aguardando RAM. A consulta do SteamZero
com 1536/512 MiB passou com margem. Ambos também detectaram outro pytest.
O perfil XDG privado do SteamZero tem reserva separada e não vê a janela
térmica do KDE. Para exclusividade entre perfis, os participantes precisam
usar o mesmo estado do host. Nenhum perfil ou projeto externo alterado.

Jupiter, KDE, Python gerenciado 3.14.7, 6391 MiB disponíveis na admissão,
241 GiB livres em disco, trip passivo de 100 °C, pico recente de 79 °C,
sem paginação na medição final. Um job com TMPDIR privado em disco e
`.dev/venv-headless/bin/folego session capacity` seguido de `session run`,
ambos com `--rechecks 3 --ram-mib 450 --disk-mib 80 --destination "$PWD"`.
Após três pausas pela suíte concorrente, `./dev test-headless tests/test_{workload_capacity,job_layout,runtime_protection,host_audit,cli_sessions,session_resilience,accessibility}.py`
passou 149 testes em 9,11 s no `run-azbkrj1x`. Cinco resultados superados
preservados em `.scratch/dev-tests-reviewed/20261226-admission` sob trava,
mesmo dispositivo e inodes conferidos. Sem suíte integral, builds externos
ou reinício da interface e do monitor. A CLI editável já usa a correção.
Conferir CI e a admissão da recompilação quando houver margem.

## Monitor e prova de referências — 26/12/2026

`3ed27db00aae1f1041e6b28891fad7af7ff5875a` instalado offline no Deck
como `0.2.0b21+historico.3ed27db00a` para o monitor, 225 arquivos do
wheel conferidos, Python 3.14.7 e Qt 6.12.0. O instalador recusou o destino
XDG privado do Codex. O arquivo criado e não carregado ficou guardado com
o recibo. A unidade gerenciada da sessão KDE foi atualizada após conferir
o caminho efetivo, a versão anterior e a ausência de filhos. Monitor ativo
com PID 410082, perfil Steam, NRestarts 0. GUI anterior preservada, sem
reiniciar a sessão. A sincronização da GUI pode regravar a unidade, conferir
ExecStart no próximo login. Preimagem em `monitor-before.service` e operação
em `monitor-receipt.json` na pasta da nova versão em ~/.local/share/folego/releases.

Oito processos do UID recusaram a leitura. Na área encerrada, 718 dos
1.024 recibos passaram na triagem antes da prova de referências. A recusa
foi confirmada na versão instalada. Nenhuma exclusão comprovada no host.
A etapa privilegiada está **pendente**. O ambiente do agente tem
NoNewPrivs=1. Após revisão e aprovação administrativa no terminal KDE,
usar [o procedimento do verificador](../packaging/job-references/README.md)
com o build já verificado em `.scratch/references-build`. Nenhuma mudança
em Yama, nenhuma capacidade atribuída ao Python. Validar o socket e o
campo cleanup da raiz ~/.local/share/folego/job-tmp ao longo de pelo menos
uma volta da manutenção. São 16 raízes e duas áreas nessa raiz. Quando
iniciado pelo Codex, o diretório de estado XDG pode diferir do KDE.

Comandos em série pelo launcher gerenciado, estimativas 500/100 MiB e
750/120 MiB para o pacote. Build C com -Werror, teste sintético, verificação
das units de staging e `./dev test-headless tests/test_{job_layout,accessibility,cli_sessions,runtime_protection,workload_capacity,session_resilience}.py`
passaram, 120 testes em 8,98 s no run-j9y4ni81. Pacote a 58 °C com trip de
105 °C, 7,4 GiB disponíveis, 242 GiB livres e sem paginação na amostra.
Sem suíte integral ou prova privilegiada. QA superado run-ceavwsp7 preservado
em .scratch/dev-tests-reviewed/20261226-history. Push recusado sem credencial
HTTPS. Remoto ainda em 5536211, CI pendente. Bundle local em
`.scratch/references-20261226.bundle` depende de 5536211.

## Automanutenção do histórico — 26/12/2026

`8c2681e91edfa8213ed1bb79a3de21dde5e7a900` substitui o teto de histórico
da seção anterior de rotação. Quatro áreas continuam sendo o limite para
pendências simultâneas. Áreas encerradas saem da janela com um resumo das
identidades Btrfs. O launcher gerenciado e o código do monitor usam coleta
de até 16 recibos vazios por lote, com sete dias de retenção mínima,
duas consultas de consumidores, intenção e revalidação. Ver README.
No Deck a leitura de /proc é parcial, então nenhum dos 1.024 recibos
originais foi apagado. Hash agregado idêntico e capacidade final ready.
O monitor instalado continua na versão anterior. Atualizá-lo pelo fluxo
de instalação após os gates. Não reiniciamos a supervisão de entrada.

Python 3.14.7, Jupiter Btrfs, 7,4 GiB disponíveis, 242 GiB livres,
65 °C com trip de 105 °C, sem paginação na amostra após o build concorrente.
`.dev/venv-headless/bin/folego session run --ram-mib 400 --disk-mib 80 --destination "$PWD" -- ./dev test-headless tests/test_{job_layout,workload_capacity,runtime_protection,session_resilience,cli_sessions,accessibility}.py`
passou 114 testes em 8,32 s em `run-zxk5wiw1`. Efeitos de remoção somente
em árvores descartáveis. O teste de 12 ciclos usa capacidade reduzida.
Sem suíte integral. Após o limite de 20 áreas, três execuções próprias
superadas foram preservadas em `.scratch/dev-tests-reviewed/20261226-history`.
Diff e hook passaram. Push recusado por ausência de autenticação HTTPS.
Remoto ainda em 5536211 no PR 17, sem CI do novo código. Publicar e
conferir os checks após autenticação. Bundle local verificado em
`.scratch/history-20261226.bundle` a partir de 5536211.

## Rotação de temporários no Deck — 26/12/2026

Código em `41c4f58c5254306b2d976a035dc834222673ba0d`. A raiz padrão
Btrfs chegou a 1.024 recibos, 1.016 concluídos e oito de boots anteriores.
A leitura de consumidores em /proc foi recusada. Mantivemos a proteção
contra mover árvores sem prova e reutilizamos a migração com intenção,
trava e validação de identidade. Em raízes já migradas, a consulta é
somente leitura e o lançamento abre outra área ao lotar, até quatro áreas
de 1.024 por raiz. As vagas ativas ou incertas são contadas entre áreas.
O teto final exige revisão. Em caso de intenção interrompida, retomar com
`jobs migrate --root CAMINHO --confirmar`. Usar o launcher atualizado.

No Jupiter, Python 3.14.7, 7,4 GiB disponíveis, 242 GiB livres, 59 °C
com trip de 105 °C, sem paginação na amostra. Um job via
`.dev/venv-headless/bin/folego session run --ram-mib 400 --disk-mib 80 --destination "$PWD" -- ./dev test-headless tests/test_{job_layout,workload_capacity,runtime_protection,session_resilience,cli_sessions}.py`
passou 61 testes. A consulta de capacidade passou de wait para ready.
Após o lançamento, duas áreas, um recibo novo e zero ativos. SHA-256
agregado dos caminhos e hashes dos 1.024 recibos anteriores idêntico.
Sem suíte integral ou atualização do pacote gráfico.

PR 17 aberto em 5536211, dez checks passaram e dois foram pulados.
Push bloqueado por falta de autenticação HTTPS/gh nesta sessão.
Próximo passo é publicar os commits e conferir CI após autenticação.

## Interface atualizada no Deck — 16/12/2026

- Ativada a versão local `0.2.0b21+entrada.e2a2e0c085` do commit
  `e2a2e0c085ecef3dd1518f6b8cc7d891734c4136` no [PR 17](https://github.com/Misael-art/Folego/pull/17).
  Nesse SHA passaram pacote, núcleo, CLI, Qt e Windows nos dois fluxos.
  O teste e a prova Wayland de saúde do host agora consultam a seção visível
  de Disco. O teste anterior ainda usava o atributo removido. Passaram 19
  testes em `./dev test tests/test_ui_host_guard.py tests/test_ui_layout.py`
  no `run-pw2nv3c4`. Python 3.14.7 e Qt 6.12.0. Build offline, um job,
  launcher com 750 MiB de RAM e 120 MiB de disco, 223 arquivos conferidos.
- Só a interface foi reiniciada. As 58 identidades acompanhadas na troca
  foram preservadas. Monitor ativo sem reinício, mesmo PID, início e hash de
  unit. A sincronização da GUI pode regravar a unit gerenciada. O procedimento
  confere a identidade e repõe a definição anterior se for a gerada pelo
  pacote novo. Menu, área de trabalho e autostart verificados. Para reversão,
  conferir `receipt.json` e os três `*-before.desktop` na pasta da versão em
  `~/.local/share/folego/releases/`. Preservar a versão anterior b21+agentes
  e a unit do monitor. Evidência local em `.scratch/input-e2a2e0c085/`.
- Em Wayland, o teclado instalado enviou a sequência esperada de três letras
  ao campo descartável, com posição e foco confirmados e a regra existente.
  O KWin informou modo automático, ativo e invisível. A prova de abertura
  nativa foi adiada para preservar o cliente ativo. Falta toque físico.
- A captura Pulse pediu a fonte física e foi roteada para mic-biglinux.
  Em blocos de 8 s houve silêncio digital após o segundo bloco. Em duas
  repetições de 5 s houve sinal até o final. No PipeWire direto, cinco blocos
  de 48 mil amostras por canal em cada fonte. Dois canais físicos e Echo com
  sinal contínuo. Saída BigLinux perto de −100 dBFS no ensaio direto.
  Sem gravações salvas nem fala controlada. Ganhos preservados em 85%, 88% e
  100%. Próximo teste com fala contínua no aplicativo deve comparar a rota
  efetiva com a solicitada. Não atribuir o corte ao ganho sem essa evidência.

## Entrada e microfone no Jupiter — 16/12/2026

Código `6e76299c82d1d1f4418f79a40b02db59ba67899a` confirmado no
[PR 17](https://github.com/Misael-art/Folego/pull/17), incluindo a correção
de Opções em `71cd96e` e os três commits locais de interface anteriores.
Na consulta desse SHA, Windows, Qt e CLI estavam em andamento, havia jobs
em fila e o Sourcery foi pulado. Sem merge ou publicação de versão.

- KWin 6.8.2 em Wayland, modo 1, provedor disponível e tela de toque
  enumerada. A janela do widget chegou a deter o foco. O teste de abertura
  reproduziu erro de inventário em desktop-placement antes do posicionamento.
  O script privado agora dura só durante a operação. A lista Order do KWin
  é preservada. Sem ydotool e ydotoold neste host, a entrada privada usa
  uinput com confirmação do KWin. Nenhum dispositivo físico capturado.
- Na sessão real, o campo Qt descartável manteve o foco e recebeu a tecla A
  minúscula pelo botão do teclado do Fôlego a 135%. A prova final leu a regra
  existente, vetou gravações e simulou apenas a recarga da configuração.
  Um ensaio intermediário bloqueou o próprio D-Bus no adaptador de teste.
  Evidência local em `.scratch/qa-keyboard.py`. Faltam toque físico, painel
  nativo, Codex e barra do navegador. Ver [Acessibilidade](ACESSIBILIDADE.md).
- A fonte física padrão estava em 85%, Echo em 88% e mic-biglinux em 100%.
  O filtro de voz estava configurado e o histórico mostrava ciclos do AEC.
  Sem gravação ou prova causal do corte. O cartão Microfone pode oferecer
  ajuste manual do Echo para 85% com confirmação, diário e releitura. Ganhos
  atuais preservados. Testar frase longa pela entrada do aplicativo. Não se
  ampliaram os efeitos do monitor automático.
- Python 3.14.7, Qt offscreen, launcher participante com um job, até 750 MiB
  de RAM e 120 MiB de disco estimados, reserva de 4 GiB e 10 GiB. Temperatura
  observada até 79 °C, limite preventivo 90 °C. Houve paginação e adiamentos.
  Cinco execuções aprovadas e superadas foram preservadas no mesmo volume
  em `.scratch/dev-tests-reviewed/20261216-input`.
- `./dev test` em acessibilidade, áudio, perfis, mapa, teclado, atalhos,
  regras do KWin, janela, opções, layout, auditoria, Central e compacto.
  A primeira falha em Opções após 264 aprovações revelou a importação ausente
  de QLayout. No lote ampliado `run-wweovdhb`, 404 aprovações e uma falha
  por chamada de método inexistente no teste. Corrigida a chamada para
  `jump_to`, sem retirar as verificações. `./dev test tests/test_ui_layout.py`
  passou os 10 testes no `run-399ychfx`. `git diff --check` passou.
- Ativação posterior autorizada e registrada acima.

## Navegação, Opções, Auditoria e Disco — 15/12/2026

- A barra lateral destaca a aba ativa e mantém a explicação de itens
  bloqueados pelo Modo Auditor. O aviso abre Opções diretamente em Diagnóstico.
- Opções reúne as preferências em Aparência, Sessão, Agentes, Energia e
  Diagnóstico. Cada seção tem sua própria rolagem.
- Auditoria oferece espaço ajustável entre a linha do tempo e os detalhes do
  registro. Disco organiza saúde do host, análise e quarentena em seções
  próprias. Os atalhos da Central abrem a seção correspondente.
- A sintaxe Python e `git diff --check` passaram no Deck. O launcher adiou o
  lote de interface e o lote de dois testes focados por falta de reserva de RAM
  após o pico estimado e paginação ativa. Ficam pendentes os testes de
  geometria, navegação, Modo Auditor e Disco, seguidos de inspeção em
  KDE/Wayland. A validação anterior da Central consta abaixo.
- O remoto do PR #17 segue em `5a20c4919f2ca4d7e031c6f4fafb295dbda56798`.
  A publicação depende de uma sessão GitHub com acesso de escrita. Consumo por
  agente segue como próximo assunto após a verificação deste lote.

## Refinamento visual da Central — 15/12/2026

Código `4667c51ad43580e059ce9f502b21457871bb343c` na branch
`codex/thermal-relief-20261126` do [PR 17](https://github.com/Misael-art/Folego/pull/17).

- A Central mostra sensor, leitura e limite térmico junto à ação **Ver processos
  ativos**. A recomendação usa o mesmo texto do relatório de saúde. A ação
  navega para Desempenho. A barra de cada cartão acompanha a gravidade, e o
  medidor de folga usa a cor de destaque do tema.
- O mini e o compacto compartilham o aviso térmico ou de bateria. Pausa, erro
  de coleta e amostra antiga têm estados próprios. A Central retira as
  sugestões quando a amostra perde a validade.
- O lote de `./dev test` cobriu Central, janela principal, layout, mini,
  compacto e temas em Qt offscreen. Resultado de 173 testes aprovados e
  dois fora do filtro, em 99,31 s, no Python 3.14.7. Log em
  `.scratch/dev-tests-reviewed/20261215-central.xuiaV5Qz/run-06tds1mb/pytest.log`.
  A suíte integral do projeto
  ficou pendente. O launcher sinalizou paginação ativa durante a admissão.
- Em KDE/Wayland no Jupiter, Qt 6.12.0 e escala de 135%, o KWin ajustou a
  janela pedida de 800 × 600 para 800 × 553. Com amostras simuladas, o botão
  ficou visível, abriu Desempenho com clique simulado e foi desabilitado na
  leitura antiga. A captura da barra confirmou normal, atenção, crítico e
  retorno a normal. Capturas em `.scratch/central-visual.6towhYBU/`.
  Os testes offscreen também cobriram a geometria solicitada de 800 × 600.
- A próxima etapa do refinamento visual abrange navegação, Opções, Auditoria
  e Disco. Consumo por agente fica para o lote seguinte.

## Consumo por agente no Fôlego — 14/12/2026

Código `f995178699bb6db45a04c21204b77306e0c78173` confirmado no
[PR 17](https://github.com/Misael-art/Folego/pull/17). Na consulta do SHA de código, dois checks passaram,
dois estavam em execução, seis na fila e dois opcionais foram pulados.
Sem merge ou nova release. Checkout Folego sem escopo próprio do ai-memory.
Continuidade neste arquivo. RTK ausente no PATH.

- No mini, **Codex** ou **Web** → **Consumo por agente**. O menu **Contas e
  cotas de IA** também abre a comparação. Cada tabela respeita a conta
  selecionada no inventário existente. A leitura local em segundo plano usa
  índice SQLite e eventos `token_count`. Não reler históricos inteiros ou
  usar o título bruto da primeira mensagem. Ver limites e tarifas no README.
- `cached_input_tokens` já integra a entrada. A saída já inclui raciocínio.
  O túnel 6.2.2 pode emitir estimativas sem cache discriminado, que aparecem
  com zero no registro. Nesse caso, usar faixa com a entrada inteira em cache
  ou toda nova. Excluir da soma as rotas divergentes do perfil.
  A parcela compara apenas linhas precificadas sem faixas da mesma tabela.
  O saldo do plano não informa o débito exato de cada conversa.
- Jupiter, Linux, Python 3.14.7, Qt 6.12.0. Execuções sequenciais com o
  launcher participante do Fôlego, reserva de 460 MiB de RAM e 180 MiB de disco
  para cada operação. Adiados os lotes durante paginação e cargas concorrentes.
  Registro de raízes cheio, reutilizada a raiz do projeto em
  `.dev/runtime/general/folego-jobs`. Três execuções antigas aprovadas e
  superadas, sem consumidores ou locks ativos, preservadas por movimentação
  para `.scratch/dev-tests-reviewed/20261214-agents`.
- `./dev test-headless tests/test_agent_usage.py tests/test_ai_accounts.py tests/test_ai_sessions.py`
  com 77 aprovados em 0,67 s (`run-fpuigy0o`).
  `./dev test tests/test_ui_agent_usage.py tests/test_ui_ai_account_panel.py tests/test_ui_mini_ai_strip.py tests/test_ui_compact.py tests/test_ui_ai_quota_rings.py tests/test_agent_usage.py`
  com 89 aprovados em 28,45 s (`run-fvrh83kx`). Suíte completa local não repetida.
- Qt offscreen em 762 × 560. Na primeira simulação Wayland o menu fechou
  antes do segundo clique. Repetição com os componentes no mesmo pai,
  como no compacto, e eventos Qt no botão do mini e no botão de consumo.
  Janela exposta em KDE Wayland a 1180 × 740 com pacote instalado, controles
  de conta alimentados pelo inventário local e disponibilidade do mini simulada.
  Leitura real dos dois perfis, três períodos, reinício e reabertura pelo Web.
  Amostra de 30 s com quatro conversas nativas ativas e nenhuma variação Web
  observada. Sem envio de mensagem. Não mede cobrança, autenticação ou tráfego
  do túnel. Capturas e dados de uso permanecem fora do Git.
- Pacote local `0.2.0b21+agentes.f995178699`, criado offline a partir do
  commit acima, 223 arquivos de execução conferidos. A primeira ativação
  reverteu para b21 por processos auxiliares no instante da inspeção de 2 s.
  Recibo da tentativa preservado. Na repetição, a ativação aguardou os auxiliares
  terminarem antes de aplicar a mesma verificação de identidade e cgroup.
  Interface ativa com recibo confirmado, atalhos da área de trabalho, menu
  e autostart apontando para o pacote. Monitor de entrada com mesmo PID e
  instante de início, 33 de 33 processos acompanhados preservados na troca.
  Para reversão, verificar o recibo e os três arquivos `*-before.desktop` na
  pasta da versão em `~/.local/share/folego/releases/`. Restaurar somente as
  entradas gerenciadas correspondentes à versão ativa, recarregar as units
  do usuário e reiniciar apenas `app-folego@autostart.service`. Manter o
  ambiente anterior da b21. Rever os checks do PR antes de qualquer marco de
  distribuição e revalidar as tarifas se houver mudança.

## Prévia 0.2.0b21 ativa no Jupiter — 13/12/2026

O [PR 17](https://github.com/Misael-art/Folego/pull/17) reúne seis incrementos
separados. A candidata publicada para revisão é
`062dfc57f7a94ecd83652a6953cd960c3fb844a3`. Os [checks Linux e de
empacotamento](https://github.com/Misael-art/Folego/actions/runs/49179773088)
e o [check Windows](https://github.com/Misael-art/Folego/actions/runs/49179772965)
passaram. As revisões opcionais foram puladas.

- `./dev check` com Python 3.14.7, um núcleo, cota de 80%, teto de
  2.048 MiB e estimativa de disco de 512 MiB. Núcleo com 1.674 aprovados
  em 78,93 s (`run-h6ymqdup`) e Qt com 2.126 aprovados em 320,51 s
  (`run-kbygiw4k`), dois pulados em cada perfil. Atividade de swap zerada
  nas amostras desta validação. Uma execução anterior falhou por
  respostas ausentes no journal simulado. Outra foi interrompida antes
  de preservar os deltas entre inventários adaptativos. Ambas mantidas
  como evidência, sem entrar no aceite. Cinco execuções aprovadas e
  superadas foram realocadas no mesmo volume.
- O wheel do CI teve 221 arquivos de execução comparados ao Git.
  SHA-256 `1948a91d20db1f6a355ea5e82e9f406b66f513ada8afbc3d16241addbce4f1ee`.
  A fonte completa teve 1.091 arquivos comparados ao mesmo commit.
  Artefatos, hashes e verificações em `.scratch/release-b21/`.
- A GUI instalada iniciou no KDE com `NRestarts=0`. O monitor de entrada
  conservou a instância anterior. O ambiente b20 e a cópia do autostart
  estão preservados para reversão. O recibo está em
  `~/.local/share/folego/releases/0.2.0b21/receipt.json`.
  Uma janela própria em Wayland verificou os dois perfis de rede com
  configuração descartável e alternou restrição, exceção e restrição.
  A auditoria ativa confirmou leituras das oito CPUs lógicas e do KWin.
  A linha do tempo saturada já recuperou a última amostra pela janela
  de contingência, com qualidade parcial. Sem ensaio de corte ou de longa
  duração após a instalação.
- [Prévia v0.2.0b21 publicada](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b21)
  às 20h55 de 13/12, com wheel, sdist, fonte e `SHA256SUMS` conferidos
  no GitHub. A branch de continuidade `codex/audit-profile` avançou por
  fast-forward de `dd343ea` até o SHA testado `062dfc5`. A tag anotada
  `6a7ad67eec3065420ab23e732d44bbeeb8480420` aponta para esse mesmo commit.
  O PR 17 segue aberto.

## Reinício, agentes e downloads por rede — 13/12/2026

O [diagnóstico e as prioridades](ROADMAP-RESILIENCIA-HOST.md) cobrem 23.431
amostras e 37 boots. A degradação ficou evidente entre 19h15 e 19h16.
O corte antes do boot das 19h25 permanece sem causa comprovada. A janela
privada de contingência preserva os pontos mais recentes quando a linha
do tempo satura. Conferir após atualização e próximo boot natural a qualidade,
as lacunas e a frequência por CPU. Comparar o custo do próprio monitor com
a mediana de leitura dos processos antes de automatizar qualquer alívio.

O código reconhece mais agentes e grupos simultâneos, corrige a proteção de
descendentes e detecta a emulação Java do SMSForge na admissão. O incremento
`bb6ae39` usa o histórico de perfis do NetworkManager e grava somente UUIDs
de exceções. A regra encontrada exige download manual acima de 70 MB.
O efeito depende de agente participante e projeto que aceite a exceção.
Não foi identificado limitador de velocidade no Fôlego. Para tratar MB/s,
identificar primeiro o aplicativo que impõe a taxa. Sem instalação, alteração
dos outros projetos, liberação de rede pessoal ou reinício da sessão.

No Jupiter com Python 3.14.7 gerenciado, usei `folego session capacity` e
`folego session run`, um núcleo, cota de CPU de 80% e temporários em disco.
As suítes completas tiveram 2.048 MiB para memória e reserva de 512 MiB de
disco. O acompanhamento registrou mais de 8 GiB disponíveis, sem troca
contínua e temperatura abaixo do ponto preventivo de 90 °C.

- `./dev test` focado em rede, diretrizes, histórico, agentes, admissão,
  opções, desempenho e auditoria passou 125 testes em 13,22 s no
  `run-2st6llmf` após corrigir o PID de uma fixture.
- `./dev test-headless` passou 1.668 com dois pulados em 77,38 s no
  `run-gdfacrpt`. Depois refinei o orçamento de leitura da janela e o
  tratamento de preferências grandes. A suíte completa `./dev test` com Qt
  offscreen passou 2.120 com dois pulados em 311,33 s no `run-zrvwdp9j`.
  `git diff --check` passou.
- No KDE/Wayland real, com HOME e XDG descartáveis, a aba Opções listou
  dois perfis reais. Marcar e desmarcar a rede atual alterou a consulta
  da CLI de restrita para liberada e de volta a restrita. Não houve
  transferência real, troca física de rede nem ensaio de corte.
- QA voltou a 20 espaços. Quatro execuções encerradas, aprovadas e
  superadas permanecem em `.scratch/dev-tests-reviewed/20261213-resilience`
  no mesmo volume. Conferir `./dev qa-status` antes do próximo lote.

SHA de código `66cd4571c83f03941659e911f38986e10544fe9b` confirmado no
[PR 17](https://github.com/Misael-art/Folego/pull/17). Na consulta após o
envio, os checks de Windows e núcleo estavam em execução, havia trabalhos
na fila e a revisão opcional Sourcery foi pulada. Conferir o SHA final do
PR antes de empacotar. Sem merge ou publicação de prévia nesta etapa.

## Harmonização do pacote e do checkout — 12/12/2026

O wheel 0.2.0b19 instalado no Deck veio do SHA `a496ba2e26bc`. Ele mantém a
migração Btrfs, o monitor térmico, os segmentos de auditoria, a recuperação
SQLite do Codex e os perfis de controle. A opção de evidência de cortes e
o rascunho de revisão de QA estavam somente no checkout de desenvolvimento.

A prévia 0.2.0b20 reúne o monitor de evidência de cortes com o pacote anterior.
A leitura do estado pode conciliar recibos pendentes sem gravar no disco. O
pedido manual usa trava compartilhada entre CLI e GUI e impede substituir uma
intenção sem resultado conhecido. O status do Deck confirmou os dois drop-ins
existentes, o recibo de aplicação e a linha de boot sem as quatro flags.

O wrapper informa `./dev qa-status` ao alcançar o limite de retenção. O novo
comando de leitura preserva os espaços e indica evidências para revisão.
No Deck, havia 20 espaços (273 MiB), com 18 resultados superados. A
compilação do RetroDev Studio e o emulador mantêm seu código nos respectivos
projetos. O launcher KDE do RetroDev Studio aponta para o checkout que contém
a correção anterior de fallback e a correção posterior do cache do Cargo.

## Continuidade da auditoria e proteção térmica — 09/12/2026

O incremento da prévia 0.2.0b19 mantém até oito segmentos privados de
64 MiB, abre um sucessor ao chegar a 90% e preserva IDs, fontes e paginação
entre os arquivos. Os segmentos antigos permanecem no local. O relatório
mostra a última amostra e o total de segmentos. O teto exige planejamento
de exportação antes de esgotar toda a série.

A janela térmica possui orçamento próprio de 32 pontos. Cada amostra usa o
mesmo boot e sensor, e a admissão informa o estado da cobertura. Os testes
simulam o esgotamento da linha do tempo detalhada e a abertura de segmento
SQLite. A CLI também registra a decisão de admissão, as páginas de swap
observadas e o custo da medição quando o histórico está habilitado.

A medição de processos e tmpfs agora tem tempos próprios. A janela oculta
ou minimizada evita reconstruir as tabelas de processos. Os guardas de
efeitos continuam conferindo a evidência no momento da solicitação. O
roadmap especifica a comparação em uso real para avaliar o ganho.

O commit `a496ba2e26bc8f9964327b2a4836c5c19283146e` foi confirmado no remoto.
No PR #17, passaram 1.649 testes headless e 2.099 com Qt, com dois pulados
em cada suíte, os contratos isolados, o empacotamento e o Windows. Os 215
arquivos de runtime do wheel conferem com o mesmo SHA. No Deck, quatro
regressões focadas passaram. O arquivamento revisado de um boot antigo
restabeleceu a linha do tempo detalhada do boot corrente. O segundo
segmento no host já registrou decisões reais de admissão pelo checkout.
A prévia foi instalada offline no armazenamento privado do usuário com
o wheel do CI e SHA-256 conferido. O KDE/Wayland carregou a GUI pelo novo
ambiente, com Qt 6.12.0. Às 22h21 o segmento SQLite recebeu nova amostra
da GUI e a janela térmica registrou o sensor ACPI no boot atual. Mantiveram
os mesmos PIDs o Codex, o Claude e o supervisor de entrada. O supervisor
já aponta para a nova versão na próxima partida natural. O recibo da
instalação guarda a identidade do pacote e a preimagem do autostart.
A tag pública exige a confirmação do avanço da branch de continuidade.

## Migração dos temporários saturados no Btrfs — 09/12/2026

`jobs migrate --root CAMINHO --confirmar` habilita a área de execução
separada em uma raiz Btrfs já registrada. A operação salva a intenção sob a
trava da raiz, cria o destino privado e publica o recibo depois de verificar a
identidade do filesystem, do subvolume e dos diretórios. Repetir a operação
confirma a área existente ou retoma uma intenção interrompida. Os caminhos
e recibos legados permanecem em uso ou disponíveis onde estavam.

Foram migradas as quatro raízes saturadas do Fôlego, do ambiente de
desenvolvimento, do RetroDevStudio e do MT5X. Os 1.024 nomes, identidades
locais e hashes de recibos legados foram iguais antes e depois da migração
e dos quatro lançamentos descartáveis. Cada lançamento concluiu e deixou a
vaga ativa disponível. A verificação com RAM e disco estimados também
executou com sucesso pelo `./dev run session run`. Leituras anteriores
confirmaram os guardas de paginação e concorrência.

O wrapper encontrou 20 workspaces de QA retidos. O lote focado usou o
Python 3.14.7 gerenciado, o ambiente privado do wrapper e sua trava de
exclusão, com um workspace descartável em disco. **71 testes passaram**.
Os testes de migração usaram o próprio Btrfs do Jupiter. O limite global de
raízes cadastradas continua em 16. O histórico de recibos legados protegidos
continua consultável. Movê-los exige uma revisão própria.

## Capacidade de temporários e admissão de cargas — 09/12/2026

No Jupiter, quatro raízes registradas tinham 256 entradas e o cadastro já
continha 16 raízes. Na raiz de `./dev`, 37 recibos apontavam para filhos
com encerramento comprovado e 219 tinham divergência no número de dispositivo.
Esses 219 pares de inodes coincidiam. A coincidência isolada não certifica
identidade. A retenção dos 37 também foi bloqueada por falta de acesso ao
inventário de consumidores. O disco tinha ~292 GiB livres, a reserva anterior
estava liberada e `session capacity` chegou a indicar `ready`.

Agora a consulta retorna a raiz efetiva em `temporary_root` e verifica teto da
raiz e disponibilidade no cadastro. Um limite conhecido pede revisão em vez
de indicar nova tentativa em 20 segundos. A alocação confirma o limite sob
trava antes de criar o job. Validado no Jupiter, no Python 3.14.7 gerenciado,
com 45 testes focados e consulta real das duas raízes cheias e de um caminho
novo com o cadastro cheio. A consulta real foi somente leitura.

Para restaurar capacidade de forma durável, separar posições ativas de
histórico preservado e planejar a migração dos recibos usando identidade
persistente do filesystem, do subvolume e do objeto. Medir retenção e retomada
em uma árvore descartável antes de migrar qualquer raiz real. Os limites
atuais continuam operantes até essa migração.

## Lentidão antes do desligamento solicitado no Plasma — 27/11/2026

O Plasma pediu o desligamento às 22:24:22 no boot `a2ef03a1`. O novo boot
`ae5126b5` começou às 22:25. A investigação no Jupiter (checkout
`8ae6b1c9ff42`) cruzou as amostras por minuto de `host-audit.sqlite3`, as
sessões registradas pelo Fôlego e o journal. A linha do tempo detalhada atingiu
o limite por boot às 18:25. O SQLite continuou registrando até 22:23:32.

- Entre 20:15 e 20:34, 18 amostras tiveram mediana de 2% de CPU ocupada e
  PSI de CPU de 0% na média de 60 s. A primeira subida apareceu entre 20:33:22
  e 20:34:27. De 20:34 até a primeira compilação, ChatGPT liderou o uso de CPU
  em 16 de 17 amostras, e a ocupação mediana do host subiu para 21%.
- O SMSForge iniciou quatro compilações de `master_of_fighters` às 20:51:27,
  21:05:08, 21:15:29 e 21:27:21. A última terminou às 21:36:33. Durante as
  quatro, `sdcc` liderou 32 de 34 amostras e o PSI de CPU mediano foi 7,1%,
  com máximo de 10,8%. Nos intervalos entre as compilações, a mediana foi 3,1%.
- No trecho das 21:25–21:27, o Docker concluiu downloads de imagens do QA do
  CopilotoApp. Em seguida o SMSForge iniciou um teste de emulação. Às 21:26:47,
  Java liderava e o host registrou 47,8% de CPU e 77 °C. O PSI de memória na
  média de 60 s era 0,71%.
- De 21:40 ao fim da coleta, as 42 amostras tiveram PSI de CPU mediano de 0,3%,
  PSI de memória mediano de 0%, cerca de 2,6 GiB de swap ocupada e ao menos
  5,1 GiB de RAM disponível (arredondados). De 22:30 a 23:00, já no novo boot,
  29 amostras tiveram mediana de 11,2 GiB disponíveis e swap zerada. A carga
  de aplicações era diferente. A compilação explica a espera por CPU enquanto
  rodava. Faltam tempos de resposta da aplicação em primeiro plano e do
  compositor para atribuir eventual lentidão que persistiu até o desligamento.

## Opção reversível de evidência de cortes — 26/11/2026

- Pedido do usuário: aplicar a recomendação (journal maior e com sync curto;
  kernel sem `nomce nowatchdog nosoftlockup tsc=nowatchdog`) como opção
  reversível do Fôlego. `core/crash_evidence.py` define os textos e um único
  `pkexec`. `actions/crash_evidence.py` registra a intenção em
  `crash-evidence.json`, lê o recibo root
  (`…/60-folego-crash-evidence.conf.result-<id>`, só o último é mantido) e
  confirma os arquivos. Também há a CLI `disk crash-evidence` e o grupo em Opções.
- Aplicado no host às 23:15 (op `bfa779fc…`, recibo código 0, estágio 3).
  No boot seguinte (`a2ef03a1`), `/proc/cmdline` veio sem as quatro opções,
  o kernel habilitou o NMI watchdog, expôs `machinecheck0` a `machinecheck7`
  e o journal persistente confirmou o limite de 500 MiB. Para reverter, desligar
  a opção ou usar `disk crash-evidence disable --confirmar`.

## Travamento das 23h40 de 26/11/2026

- O usuário observou o travamento e o reinício espontâneo do Jupiter, sem
  acionar o botão de energia. O último registro do boot `6f0175a3` é das
  23:40:10. O journal
  e o wtmp não registraram desligamento ordenado. O boot seguinte começou às
  23:49:59 no journal e o Btrfs registrou replay do log. O intervalo entre os
  registros não determina quanto tempo o host ficou travado.
- O histórico SQLite do Fôlego mediu 90 °C no sensor ACPI às 23:39:58.
  A última amostra da linha do tempo, às 23:40:08, mediu 85 °C, 8,12 GiB de
  RAM disponível, 19,7 MiB de swap e PSI de memória de 0% em 10 s. Nas duas
  leituras o carregador estava conectado e a bateria estava em 8,418 V.
  O sensor anuncia limite passivo de 100 °C e crítico de 105 °C.
- Investigação por leitura do journal, wtmp, sysfs e dos dois históricos do
  Fôlego, com checkout em `8ae6b1c9ff42`. O boot interrompido ainda usava
  `nomce` e `nowatchdog`. Faltou um registro terminal de OOM, pânico, reset
  da GPU ou proteção térmica. O `bootstatus` dos dois watchdogs de hardware
  retornou zero após o reinício. A causa permanece indeterminada. Em eventual
  recorrência, cruzar o horário observado com o journal do boot que já tem
  os novos detectores ativos.

## Cortes abruptos de 26/11 e alívio térmico antecipado — 26/11/2026

- Evidência: os boots `d643c531` (19:46), `af3e5b11` (21:30) e `7a5c768c`
  (22:34) terminaram sem desligamento no journal e sem mensagem de kernel. As
  últimas amostras do histórico do Fôlego tinham 98, 97 e 95 °C (ACPI `acpitz`,
  passivo 100, crítico 105). Isso ocorreu no máximo 17 s antes do fim. Em
  ~11.800 amostras, só 16 chegaram a ≥95 °C (0,14%). RAM, swap e PSI estavam
  normais, e o AC estava presente.
- O mesmo sensor varia de 59 para 95 °C entre amostras de 15 s. Picos de 85–92 °C
  apareceram de 2 a 36 min antes de cada corte. Inferência: o trip crítico (ou o
  desligamento térmico do firmware) é atingido entre amostras. Isso não foi
  comprovado. O kernel 6.18 do Manjaro não tem o driver da plataforma Steam Deck
  (`VLV0100` sem `steamdeck`/`steamdeck_hwmon`); a ventoinha fica no controle
  padrão do EC e sem tacômetro.
- Lacuna corrigida: o pedido cooperativo aos agentes só saía com a leitura em
  ≥100 °C, que nunca ocorreu antes de um corte, e era limpo pela próxima leitura
  fria. Agora `ThermalTracker` expõe `relief`, calculado pelo pico dos últimos
  180 s: `danger` a ≥ passivo−10 e `critical` a ≥ passivo−5. A GUI publica esse
  nível no canal cooperativo existente. O despertar da tela continua ligado ao
  estado instantâneo.
- `session capacity/run` também aguarda quando o histórico do boot registra pico
  ≥ limite térmico nos últimos 240 s. Histórico ilegível vira `unknown`;
  ausente não adiciona evidência. `sdcc` entrou na lista de cargas pesadas.
- Sem efeito novo: o canal continua consultivo, não altera ventoinha, perfil
  ou processos. A troca automática de perfil por calor exigiria autorização
  própria (a proteção de perfil só cobre queda de tensão). A eficácia contra
  os cortes só se comprova com novas noites de uso. Não houve teste de
  aquecimento.
- Validação: `folego session run ... -- ./dev check` (admissão `ready`):
  headless **1.644 passed**, GUI **2.094 passed**, 2 pulados em cada. Durante a
  suíte, o ACPI marcou até 90 °C. Às 22:57, já sem a suíte, houve um pico de
  95 °C com o ChatGPT no topo da CPU, sem corte. A GUI residente só usa o código
  novo depois de reaberta, e o alívio no host real ainda não foi observado.
- Outros erros vistos no KSystemLog/journal:
  - A linha de boot do BigLinux traz `nomce`, `nowatchdog`, `nosoftlockup`,
    `tsc=nowatchdog`, `intremap=off`, `split_lock_detect=off` e
    `clearcpuid=514` (UMIP; o kernel fica marcado como "TESTING ONLY"). Com
    `nomce`, aparece `mce: Unable to init MCE device (rc: -5)` e erros de máquina
    não são registrados. Sem watchdog/softlockup, um travamento também não deixa
    rastro. Isso limita o diagnóstico dos cortes e não foi alterado: mudar o boot
    exige ação do owner.
  - FAT `BIGLIVE` (`mmcblk0p4`, cartão SD) ficou sujo após o corte e pede `fsck`
    com o volume desmontado.
  - Ruído sem relação com os cortes: `kscreen-doctor` aborta 5× por boot sob o
    usuário `sddm` (949). Isso vem de `plasma-big-apply-icc.service`
    (`biglinux-session-and-themes`), que roda na tela de login sem display. O
    `xdg-desktop-portal-gtk` falha por `cannot open display` antes do ambiente
    Wayland e sobe depois. Também aparecem regras udev de `trezord`/`valve-gdu`/
    `kyber`, `opt3001` sem resposta e `i2c_designware ... lost arbitration`.
- O texto binário colado do KSystemLog tem padrão de bytes de imagem (pixels
  BGRA repetidos); é inferência, não mensagens de erro legíveis. Os journals dos três boots não têm mensagens binárias além
  de escapes ANSI curtos do `ai-memory`.

## Reparo automático do estado SQLite do Codex — 26/11/2026

- Incidente: depois de reboots não limpos às 21:27, 21:30 e 22:03, o Codex
  Desktop (`chatgpt-bin` 26.1120.41243) parou no bootstrap com `ERR_SQLITE_ERROR
  attempt to write a readonly database`. `~/.codex/.codex-global-state.sqlite`
  tinha um *hot journal*, e o app abre esse banco com `readOnly`. Uma abertura
  com escrita deixou o SQLite reverter a transação (`integrity_check` ok), e o
  par original foi preservado em `~/.codex/recovery/global-state-hot-journal-20261126/`.
- Pedido do usuário: autofix no Fôlego. `adapters/codex_state.py` detecta,
  copia, revalida e deixa o SQLite reverter. `actions/codex_state_recovery.py`
  coordena com diário, Auditor e disjuntor (3 reparos/h). `AIMonitor` verifica a
  cada 30 s e avisa na bandeja só quando há efeito. A CLI tem `ai state-status`
  e `ai state-recover --confirmar`.
- Processos do mesmo usuário com descritores ilegíveis, como o `systemd --user`,
  usam `/proc/locks` como prova de uso.
- `./dev check`: headless **1.642 passed**, GUI **2.091 passed**, 2 pulados em
  cada. Seis testes novos com *hot journal* real, criado por um escritor que
  morre no meio da transação. `ai state-status --json` no host: `clean`. Não
  houve reaceite ponta a ponta com um novo corte: a GUI do Fôlego em execução
  continua com o código anterior até ser reaberta.

## Master System fora do dock e retorno do mapeador — 26/11/2026

O EmuAtlas reconheceu em P1 o controle interno do Deck. A tradução do evdev
descartava os eixos analógicos dos gatilhos, deixando a proteção de soltura
sempre acionada. A correção do roteador está no
[PR #3 do EmuAtlas](https://github.com/Misael-art/EmuAtlas/pull/3).
Na jornada com Genesis Plus GX, o direcional e o botão chegaram ao controle
físico e à porta virtual P1. O usuário confirmou jogo, saída e uso do trackpad,
clique e Steam + X no KDE. A sessão das 10h00 registrou saída por P1 e
descarregamento normal do core após 1 min 28 s.

Na partida posterior do mapeador do desktop, um nó event do kernel desapareceu
durante a enumeração. O Fôlego agora descarta essa leitura parcial e refaz o
inventário até duas vezes em caso de ENOENT. A validação das três interfaces,
o limite de partidas e o disjuntor permanecem ativos. O lote focado
`./dev test-headless tests/test_deck_mapping.py` passou em 47 casos.

## Retorno do RetroArch ao desktop portátil — 26/11/2026

Na sessão de Master System das 06h56, o EmuAtlas registrou o Deck em P1,
oito portas virtuais e a captura temporária do teclado e do mouse do firmware.
A sessão encerrou às 07h44. O manifesto registrou a associação, mas não
comprovou entrega de botões ao RetroArch. No desktop, os canais internos estavam
habilitados, o Wine não mantinha a interface de jogo aberta e a instalação do
Steam continha apenas o inicializador. O Fôlego bloqueava o mapa alternativo
porque a leitura do ambiente de um processo `gsettings` zumbi era recusada.

A guarda confere PID, estado e número de threads antes de descartar um possível
responsável já encerrado. O usuário escolheu PhaseZero e confirmou cursor e
clique. O KWin confirmou o teclado visível após a abertura pelo painel e o
retorno ao modo automático 1. Steam + X agora usa a mesma operação do painel
de acessibilidade, com verificação de visibilidade e restauração do modo do KWin.
O teste de movimento da CLI e do painel identifica a saída do mapeador por
operação e revalida a rota após a amostra. A partida de RetroArch com entrega
física de botões continua exigindo uma jornada própria do EmuAtlas.

O lote focado através de `./dev test-headless` passou em 16 casos de regressão,
com 60 desmarcados, 160 MiB de limite e 30% de um núcleo. As suítes completas
do [PR #15](https://github.com/Misael-art/Folego/pull/15) rodam no GitHub
enquanto o MT5X ocupa a vez de carga local.

## Controle compartilhado com PhaseZero e EmuAtlas — 25/11/2026

O Fôlego incorpora o mapa alternativo e usa o teclado virtual do KWin. A opção
Steam Input continua padrão. O EmuAtlas em `~/emulation` inicia sessões nativas
por `steam-input.py session-run` e marca os descendentes roteados com
`EMULATION_ROUTED_CONTROLS=1`. O supervisor de desktop do PhaseZero também pode
reservar o Deck antes de iniciar o sc-controller. O seletor e as rotinas de
entrada respeitam esses responsáveis e a restauração pendente do RetroFE.
A presença de um dos projetos em disco permite continuar no desktop.

O teste de leitura neste Jupiter encontrou KDE portátil, ponteiro nativo,
teclado virtual disponível em modo automático e preferência Steam em repouso.
O teste físico do mapa alternativo segue adiado por escolha do usuário.
Lançadores integrados podem usar o protocolo de reserva para aguardar a liberação
antes de iniciar o jogo. Lançamentos diretos dependem da detecção pelo monitor.
[Operação do seletor e protocolo](ACESSIBILIDADE.md#escolher-os-atalhos-do-controle).

O gate local `./dev check` passou em 1.610 casos headless e 2.060 com Qt,
com duas omissões em cada ambiente. Após ampliar a cobertura das ações diretas
de recuperação, os 33 casos de `tests/test_deck_mapping.py` passaram em 0,59 s.
Os testes usaram HOME/XDG privados, um núcleo e reserva de 4 GiB para o host.
O [PR #15](https://github.com/Misael-art/Folego/pull/15) reúne as verificações
do commit publicado.

## Seletor de controle no KDE — 25/11/2026

A janela principal, o widget, a minibarra e as três barras de borda usam o mesmo
seletor. Steam Input é o padrão. A preferência PhaseZero é persistente e cede o
Deck aos jogos e mapeadores. O catálogo inclui os dez emuladores Flatpak
encontrados neste host, front-ends, AppImages da coleção e registro de futuros
executáveis. O protocolo de lease aguarda a liberação antes do exec.
[Escolha, cobertura e retorno](ACESSIBILIDADE.md#escolher-os-atalhos-do-controle).

O pacote sc-controller desta distribuição usa libusb e pede reset no fechamento.
O leitor do Fôlego usa os relatórios do hid-steam e o mapa conferido da instalação
do PhaseZero. As duas saídas uinput descartáveis foram reconhecidas pelo KWin
e removidas na prova sem emissão de teclas. Na tela real de 948 × 593 pontos,
as seis apresentações abriram a prévia e mantiveram as opções ao lado da
rolagem. O teste no portátil confirmou cursor e clique do firmware no incremento
`6ebca65`. A validação física de combinações e a medição de FPS exigem uma
jornada com o perfil e um jogo representativo.

O código do seletor chegou ao [PR #15](https://github.com/Misael-art/Folego/pull/15)
em `d5d043372dd0af1355bd702cdfac5f2823ee3f75`. O gate local `./dev check`
usou Python 3.14.7, um núcleo, limite de 1.800 MiB e ambientes privados.
Headless teve 1.595 aprovações e duas omissões. Qt teve 2.044 aprovações e
duas omissões. No GitHub, as fontes do runner aumentaram a largura inicial da
minibarra em até oito pontos. O ajuste de espaçamento preservou os alvos e a
largura-base de 384 pontos. Os seis casos de regressão passaram no Deck.

Na sessão de trabalho, os mesmos processos do Codex, Claude Desktop e MT5X
continuaram ativos. Em 15 amostras de um minuto antes e 15 depois de recarregar
o Fôlego, Codex e Claude estavam presentes em todas. O atraso mediano do timer
da GUI foi de 0,0 a 0,3 ms e o máximo de 0,8 a 1,4 ms. As cargas concorrentes
variaram. Esses números descrevem a interface do Fôlego; redução de lentidão dos
agentes e efeito sobre FPS seguem sem comprovação. O usuário escolheu manter
Steam Input e adiar o teste físico de PhaseZero.

## Retorno ao desktop após sair do dock — 25/11/2026

O host registrou a desconexão USB às 05h18. O monitor externo saiu e o KWin
manteve os canais internos de teclado e ponteiro habilitados. O serviço Wine
anterior ainda detinha a interface do gamepad, apesar das opções salvas para
sua próxima abertura. Após reaplicação manual autorizada no dispositivo
virtual, a reenumeração retornou erro de pipe fechado. A associação original
foi relida, o WineBus foi encontrado parado e iniciado isoladamente. O serviço
voltou ao estado ativo com código zero, liberou a interface e o kernel registrou
novamente o gamepad. O usuário confirmou cursor e clique no portátil, com a
sessão e os processos do aplicativo e da ponte ainda ativos.

O monitor existente passou a acompanhar a topologia e a identidade das duas
entradas internas. O [guia de acessibilidade](ACESSIBILIDADE.md#do-dock-ao-modo-portátil)
descreve o controle por jogo e o [mapa visual](assets/controles-desktop-deck.svg)
compara os atalhos opcionais. A reenumeração manual do Wine fica fora da
automação. A confirmação física cobre cursor e clique. O retorno após jogo e
o comportamento de cada combinação de botões precisam de validação no perfil escolhido.

Na base `8d8de34`, os oito checks do PR #15 estavam aprovados. No incremento,
12 casos focados cobriram dock, mudança de foco/sessão, proteção de frontend,
emuladores e identidade da interface. Uma janela própria no KDE/Wayland mostrou
o modo portátil e o estado dos canais nativos com observações do host. A suíte
completa usa o launcher participante quando houver margem.

## Trackpad do Deck com cliente HID do Wine — 24/11/2026

No Jupiter, a desconexão lógica do controle ocorreu no mesmo segundo em que
iniciou o serviço Wine que mantinha aberta a interface de gamepad. O mouse
emulado continuava habilitado no KWin. Os dois recibos individuais anteriores
confirmavam habilitação do trackpad com base apenas nesse estado. O monitor de
entrada, o compositor e os serviços de áudio estavam ativos. O usuário confirmou que o cursor ficou parado ao deslizar o dedo.
A recuperação física após liberação do dispositivo ainda precisa de confirmação.

A guarda do perfil e a recuperação manual agora verificam o cliente Wine da
interface de gamepad do Deck. A operação conjunta mostra o resultado de cada
capacidade e protege o controle quando o responsável está ativo. O teste sob
demanda usa a saída relativa identificada. O procedimento está em
[Diagnóstico do trackpad](ACESSIBILIDADE.md#o-trackpad-do-deck-aparece-mas-o-cursor-não-se-move).
A janela residente e o monitor carregam a revisão na próxima abertura normal de
cada processo. A CLI do checkout já executa a revisão.

No PR #15, os oito checks da base `a1bedf5` estavam aprovados. O gate local
`./dev check` usou o launcher participante, um núcleo e 2 GiB de limite.
Headless com 1.569 aprovados, dois pulados (71,58 s) e Qt offscreen com 2.016
aprovados, dois pulados (298,50 s), em Python 3.14.7. A suíte Qt incluiu o
filtro final da interface USB. A janela própria em KDE/Wayland exibiu o motivo
nos três cartões e completou o teste pelo botão. Com observações reais, diário
privado e efeitos interceptados, a recuperação de trackpad e ponteiro retornou
parcial antes de qualquer tentativa de escrita.

## Retomada Wayland no BigLinux — 24/11/2026

O [procedimento do bloqueador](BASE-DO-HOST.md#bloqueador-wayland-e-tela-de-login-no-plasma-682) usa uma ferramenta manual de administração e o binário original do pacote 6.8.2-1 conferido pelo SHA-256 do manifesto. Sobre o SHA anterior `323187c`, os oito checks do PR #15 estavam aprovados. A verificação local desta mudança incluiu sintaxe Bash, diff, preflight real e aplicação, repetição, reversão e liberação do hook em filesystem descartável com paclock. A prova recusou lock concorrente, máscara alheia e original divergente.

O teste isolado do SDDM confirmou o fallback do tema instalado. Os 23 arquivos da revisão oficial para Plasma 6.8 foram conferidos pelos identificadores dos blobs. O greeter carregou essa revisão no mesmo modo offscreen, com avisos de layout. O teste usou socket e barramentos desconectados do login. A causa da ativação de PowerOff, autenticação e retomada física continuam sem aceite. Aplicação no host exige um terminal administrativo e conferência pelo modo de consulta.

## Diagnóstico de desligamento na tela de login — 24/11/2026

O incremento `3cae41977d84a97ed3d09c66122cbba49d39b221` segue no [PR #15](https://github.com/Misael-art/Folego/pull/15). O SHA anterior `50c3d73` tinha os oito checks aprovados.

- A consulta de boots em `disk health` e em **Saúde do host → Reinícios registrados** reconhece o pedido de desligamento da tela de login do SDDM. Requer três mensagens correlacionadas pelo boot, serviços, PID de origem, relógio monotônico e ordem. O observador usa seu orçamento existente e o cache por boot. A origem da interação física continua desconhecida.
- O histórico compara as duas últimas tensões em descarga quando ambas têm fonte íntegra e intervalo curto, com concordância entre os relógios. As amostras novas também preservam os limites térmicos disponíveis do sensor identificado. O diagnóstico usa a cadência de gravação existente.
- O primeiro gate pelo launcher expôs herança da raiz de temporários de trabalho pelo ambiente de QA. O wrapper agora exclui a raiz e o manifesto externos ao criar o ambiente privado. Gate final pelo mesmo launcher, com um núcleo, CPUQuota de 80%, memória limitada a 2 GiB e reserva de 4 GiB. Python 3.14.7, 1.563 aprovados e dois pulados no headless (50,22 s), 2.009 aprovados e dois pulados em Qt offscreen (201,65 s). Diff verificado.
- A CLI leu o diário e a telemetria já existentes. Uma janela própria no KDE/Wayland exibiu a origem do desligamento e a variação de tensão de outro boot ao abrir a orientação. Uma amostra do sensor real foi escrita e relida em histórico privado de teste. A GUI residente carrega o código novo na próxima abertura normal.
- A falha do bloqueador Wayland após a retomada merece investigação pelo responsável pelo componente. O incidente não demonstrou necessidade de reparo de filesystem, intervenção no login ou novo executor de energia. O aceite de desempenho conjunto do Codex e Claude continua pendente de uma jornada comparável.

## Coordenação de cargas do Codex e do Claude Code no Desktop — 24/11/2026

- Código do incremento confirmado no GitHub em `78563d744e9d264e3d93bb0e9d2070759c9a1b1b`,
  no [PR #15](https://github.com/Misael-art/Folego/pull/15). Os oito checks de push/PR estavam
  em execução na consulta após o envio. O gate local e a prova física estão registrados abaixo.
- A aba Auditoria e a CLI compartilham os marcadores de lentidão, a janela de cinco minutos
  antes/depois no mesmo boot e as medições por agente. O histórico por minuto também inclui
  custo do Fôlego, último atraso observado do timer Qt, contadores dos cgroups observados e
  previsão local de espaço do arquivo detalhado. Os resumos horários usam as amostras existentes
  e conservam a contagem por medida. Fontes ausentes ou legadas mantêm valores desconhecidos.
- `session capacity` e `session run --ram-mib ... --disk-mib ...` integram estimativas de
  primeiro plano ao registro protegido de sessões. Concorrência entre participantes é por
  estado do usuário. Antes do exec, o launcher grava UUID, boot, namespace, líder e starttime,
  sob trava. EOF na preparação impede o comando. Membros observados na mesma sessão após a
  saída do líder retêm a reserva. Cargas externas e processos que se desassociam precisam de
  observação própria. Nenhuma ação de fechamento foi acrescentada.
- A orientação opcional para Codex e Claude Code pode atualizar o bloco original comprovado no
  recibo, conservar edições externas ao bloco e restaurar o estado anterior. O launcher e a unit
  de entrada deste host usam o checkout; a GUI residente carrega a nova versão na abertura normal.
- QA no KDE/Wayland físico com HOME e XDG privados: janela mapeada, clique em **Ficou lento
  agora**, marcador via worker e leitura de uma amostra do Codex no episódio. Dois comandos de
  teste próprios verificaram admissão, recusa concorrente e liberação após saída. O teste não
  usou processos de trabalho como alvos. O primeiro gate intermediário passou no headless e
  encontrou um teste Qt que ainda referenciava um módulo substituído durante o gate. Recibos,
  logs e payloads dessas duas execuções preservados integralmente na retenção revisada local.
- Gate final `./dev check` em escopo de usuário, um núcleo, CPUQuota=80%, MemoryMax=2G,
  Python 3.14.7 e perfis privados. Headless: **1.560 aprovados, 2 pulados em 49,71 s**
  (`run-ewm2lfzg`). Qt offscreen: **2.006 aprovados, 2 pulados em 200,03 s** (`run-u7ngnyi9`).
  Diff verificado. Preflight com ~9,7 GiB disponíveis, 681 GiB no Btrfs, sem swap-in/out,
  sensor ACPI com trip passivo de 100 °C. A observação durante o gate preservou a reserva.
- Amostra real de 304 processos, inventário íntegro, 11 comparações sobre o mesmo snapshot:
  medianas de 0,884 ms na contagem da revisão anterior e 0,958 ms na atual; 0,836 ms para
  a consulta de cgroups que a auditoria executa por minuto. Uma coleta do host levou 69,41 ms.
  São medições curtas. A CLI consultou 434 amostras legadas sem inventar cobertura de I/O.
  Sincronização real pelo owner confirmou dois perfis aplicados, Codex e Claude, sem conflitos.
- Falta medir uma jornada prolongada com as duas aplicações, uso repetido das reservas por
  clientes reais e ganho na duração de trabalhos comparáveis. A verificação nativa desta
  integração cobre Linux/KDE no Jupiter. A latência de resposta do provedor permanece sem atribuição.

## Histórico contínuo, instâncias por agente e abas bloqueadas explicadas — 23/11/2026

- **Histórico contínuo** (`audit history-enable|history-disable|history-status`, caixa em
  Opções → Modo Auditor): `HostAuditRecorder`, a janela e `audit watch` gravam quando
  `audit_profile.records()` (Auditor **ou** histórico contínuo). Desligado por padrão, mantendo
  a regra antiga; efeitos continuam governados só por `normal()`/`normal_effects()`.
- **Instâncias por agente**: `core/agents.footprint()` entra em `_sample()` (linha do tempo de
  15 s e métricas por minuto) como `agents.{codex,claude,automation}` com `procs`, `main`,
  `top`, `app_server`, `exec_server`, `exec`, `mcp`, `rss_kb` e `cpu_pct`. O Electron junta o
  argv numa só string (`argv()` separa); `comm` corta em 15 bytes (`browser_crashpa`); MCP é
  detectado só pelo nome do programa/pacote. Medido no host com o app ChatGPT e o Claude
  Desktop abertos: Codex `top=1, main=2 (app-server + exec-server), procs=21, ~3,1 GiB`;
  Claude `top=1, main=1, procs=20, ~2,6 GiB`.
- **Abas bloqueadas no Auditor** deixam de falhar em silêncio: dica na aba, aviso no cabeçalho
  ao tocar/clicar ou ao usar "Ir para", e o aviso abre Opções (`SidebarTabBar.disabled_tab_clicked`).
- Host: histórico contínuo ligado e Modo Auditor desligado a pedido do usuário; primeira amostra
  com `agents` às 21:26:27. `./dev test-headless` **1.551 passed**, `./dev test` **1.996 passed**
  (2 pulados cada). Pendentes: I/O por árvore, orçamento com alerta, sobras após o fim da sessão,
  e o toque físico nas abas bloqueadas.

## Codex Desktop oficial (ChatGPT `chatgpt-bin`) no BigLinux restaurado — 23/11/2026

- O app oficial da OpenAI que hospeda o Codex Desktop foi instalado pelo
  restaurador EmuAtlas (pacote `chatgpt-bin` 26.1117.41037, repositório
  assinado `openai-chatgpt`). Ele roda em `/usr/lib/chatgpt/ChatGPT` (Electron,
  scope `app-org.chromium.Chromium-*`, janela de classe `Chatgpt`, atalho
  `chatgpt.desktop`) e inicia o `codex app-server` embutido em
  `/usr/lib/chatgpt/resources/codex` com a `~/.codex` padrão.
- `core/agents.py` passa a tratar `/lib/chatgpt/` como raiz de agente;
  `core/perf_model.py` mostra o grupo como "ChatGPT (Codex Desktop)" só
  quando esses processos têm a maior parte da RSS do grupo (um `crashpad`
  solto dentro do scope do Claude Desktop não o renomeia; caso visto no host);
  `adapters/agent_apps.py` encontra a janela `Chatgpt` e usa `chatgpt.desktop`
  quando não há `codex-desktop.desktop`. Unidades, regras e proteção não mudam.
- `./dev test-headless`: **1.547 passed, 2 skipped** em 38,49 s (três testes
  novos; os dois primeiros falham sem a correção). Conferido no host com o app
  aberto: `performance status --json` lista o scope do ChatGPT como `agent`,
  e `kdotool search --class` encontra a janela pelo padrão novo. Qt/GUI não
  foi reaberto nesta passagem; login no app e aviso de agente na janela do
  Fôlego seguem sem aceite.
- `ai render-*` continua valendo só para o launcher comunitário
  (`~/.config/codex-desktop/electron-flags.conf`); o app oficial tem a ação
  "Software Render" do próprio atalho.

## Prévia 0.2.0b18 e resgate pré-formatação — 22/11/2026

- [Prévia pública v0.2.0b18](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b18),
  release `454389222`. Fonte `955adc8ff388d352d7e9c200aacd4647bcf82ee6`
  e tag anotada `2de76b83080827bf1cb3e1eba36bdd325288f0eb` conferidas no
  GitHub. A continuidade usa `codex/audit-profile` e o
  [PR #15](https://github.com/Misael-art/Folego/pull/15).
- A última mudança local, a preferência reversível de renderização do
  Codex Desktop, entrou na prévia junto do Modo Auditor e do tempo de boot.
  O teste de permissões agora parte de um modo explícito e simula uma
  mudança real. O perfil Auditor também bloqueia esse efeito pela CLI.
  KDE/Wayland confirmou aplicação e restauração em um arquivo descartável.
  A abertura do Codex com essa preferência no perfil real continua pendente.
- `./dev check` na candidata passou com **1.544 testes headless** em 54,43 s
  (`run-ppkpb173`) e **1.987 testes Qt** em 190,49 s (`run-l4weaccf`), com
  dois testes pulados por perfil. Escopo de um núcleo, 2 GiB e Python 3.14.7.
  Os checks do [PR](https://github.com/Misael-art/Folego/actions/runs/45015330074),
  da [tag Linux/CLI](https://github.com/Misael-art/Folego/actions/runs/45015855618)
  e da [tag Windows](https://github.com/Misael-art/Folego/actions/runs/45015855609)
  passaram no SHA da release.
- A fonte completa contém **1.054 arquivos** comparados com o Git. Os
  **199 arquivos de runtime** do wheel e sdist correspondem aos blobs do
  mesmo commit. O wheel foi instalado em venv isolado, validou Auditoria
  e a configuração reversível sem Qt e preservou o bloqueio do Modo Auditor.
  Os quatro anexos públicos foram baixados sem autenticação e conferidos
  por tamanho e SHA-256.
- O resgate autenticado no GitHub foi verificado após a publicação. O bundle
  tem histórico completo e reproduz as **16 branches públicas**, incluindo
  as cinco linhas Windows. O ZIP privado guarda **127 arquivos** de estado,
  histórico, recibos, referências do host e evidências de QA selecionadas.
  Os sete anexos privados foram baixados, conferidos por SHA-256 e o ZIP
  foi validado arquivo por arquivo. As contas devem ser reconectadas pelo
  fluxo oficial no novo OS.
- [Guia para retomar no novo sistema](NOVO-HOST.md). A comprovação local
  está em `.scratch/release-v0.2.0b18-preformat/receipt/`. As execuções
  anteriores `run-xqvr2shw` e `run-72ctk54q` foram mantidas na retenção
  revisada após conferir encerramento, inode e recibo. A instalação ativa
  permanece na versão anterior e os aceites físicos prolongados seguem em aberto.

## Tempo de boot na Auditoria — 22/11/2026

- **Auditoria → Tempo de boot** e `audit history --source boot` mostram uma
  medição por boot observado. O histórico guarda os marcos do systemd,
  incluindo o intervalo comparável do kernel até o fim da inicialização e o
  intervalo completo quando o firmware fornece o início. O alvo gráfico é
  registrado quando seu marco pertence à inicialização. A ausência de um
  marco fica explícita. O coletor tenta novamente se o systemd ainda iniciar.
- No boot atual do Jupiter, o coletor registrou **683,974992 s** desde o
  firmware, **123,051041 s** a partir do kernel e **119,806029 s** até o alvo
  gráfico. O firmware respondeu por **471,600661 s**. Os valores conferem com
  `systemd-analyze time`. O alvo gráfico é um marco do systemd e a
  disponibilidade prática do Plasma depende da sessão. Nenhum reboot foi
  necessário para a leitura.
- A GUI real em KDE/Wayland e a CLI leram o mesmo registro a partir de
  estado isolado, em `.scratch/audit-boot-wayland-DBOrB3ID/`. O lote
  Qt com regressões aprovou **25 testes** em 2,35 s (`run-xqvr2shw`), e
  o headless aprovou **9 testes** em 0,72 s (`run-72ctk54q`). Python
  3.14.7 e HOME/XDG privados. A retenção revisada recebeu `run-sgpz4o13`
  e `run-xaw9huz6` após conferência dos recibos, inodes e ausência de uso.
- Código `65c9e7befa0d20d8b6e51ec549bb739f578b36a6` confirmado no
  [PR #15](https://github.com/Misael-art/Folego/pull/15). Gates completos
  de [Linux e CLI](https://github.com/Misael-art/Folego/actions/runs/45014797894)
  e de [Windows](https://github.com/Misael-art/Folego/actions/runs/45014797886)
  aprovados nesse SHA. O incremento está na fonte de desenvolvimento.
  A instalação ativa segue com o binário anterior.

## Modo Auditor — 22/11/2026

- **Opções → Modo Auditor** e `audit enable|disable|status` compartilham a
  preferência persistida, desligada por padrão. A aba **Auditoria** lê o
  histórico mesmo com a coleta desativada. `audit watch` usa o mesmo coletor
  com a interface fechada e tem trava de instância.
- As amostras existentes continuam disponíveis. O banco de auditoria reúne
  métricas por minuto, alterações de serviços e discos, estado do kernel e do
  sistema, pacotes a cada cinco minutos, erros do journal e registros de
  coredump. Fontes incompletas preservam a última referência válida. O banco é
  privado, limitado a 64 MiB e mantém os registros quando chega ao limite.
  Inventário marca janela de observação. Journal mantém horário e boot da fonte.
- Automações de desempenho, energia, áudio, recuperação Web, Sessão básica,
  orientação de agentes e retenção do monitor residente ficam suspensas no
  perfil Auditor. A política vigente de KWin e do perfil de trackpad da Steam
  continua aplicável. Atalhos, teclado virtual e controles de entrada mantêm
  seus caminhos existentes.
- O foco headless passou com **52 testes** em 5,45 s
  (`run-znezn39y`). O lote Qt e regressões relacionadas passou com **209
  testes** em 32,07 s (`run-qr8ih01l`). Ambos usaram Python 3.14.7,
  HOME/XDG e temporários privados e execução sequencial. Os artefatos estão
  em `.scratch/dev-tests/` ou na retenção revisada do projeto.
- A GUI de desenvolvimento abriu pelo ponto de entrada real em KDE/Wayland
  e exibiu **14 registros** na linha do tempo a partir de um estado isolado.
  A primeira leitura confirmou as 12 fontes de inventário e journal.
  Evidência local privada em `.scratch/audit-wayland-3KUNKYjw/`.
  A prova verificou disponibilidade dos controles na interface. A abertura
  física do teclado, os botões do Deck e um ciclo longo de coleta continuam
  sem medição deste incremento.
- O modo de primeiro plano registrou **uma amostra e 12 fontes** com a janela
  fechada e encerrou após `audit disable`. Evidência privada em
  `.scratch/audit-headless-ou5tykzw/`. A retomada das automações após desativar
  passou com **59 testes focados** em 13,86 s (`run-sgpz4o13`).
- Código da revisão confirmada em
  `9668805e4444ee1ff23f2e4c11fb32d48fe1e31d`, no
  [PR #15](https://github.com/Misael-art/Folego/pull/15), com base na
  continuidade da b17. No [CI da revisão](https://github.com/Misael-art/Folego/actions/runs/45013634730),
  headless **1.517 aprovados, 2 pulados** e Qt **1.958 aprovados, 2 pulados**.
  Os contratos de CLI em HOME descartável e a prévia nativa Windows também passaram.
- As suítes locais completas rodaram em sequência depois da carga de outro
  projeto, em escopos de um núcleo e 2 GiB com 13 GiB livres no Btrfs. O sensor
  ACPI variou de 55 a 71 °C com limite passivo de 100 °C. `./dev check`
  terminou na etapa headless com **1.539 aprovados, 2 pulados e 1 falha**
  (`run-xaw9huz6`). `./dev test` terminou com **1.981 aprovados, 2 pulados
  e 1 falha** (`run-3hqhjw9p`). Ambos encontraram a mesma falha de permissões
  em `tests/test_codex_rendering.py`, pré-existente no checkout e fora do PR.
  Sob umask `077`, a fixture já nasce com modo `0600` e o teste aplica o
  mesmo modo antes de esperar um conflito.
- Quatro execuções encerradas foram movidas integralmente para
  `.scratch/dev-tests-reviewed/` para respeitar o limite de QA. Foram
  conferidos a ausência de uso observada, o filesystem, o inode e o hash
  de cada recibo: `run-poop9bs8`, `run-cx2h17p9`, `run-z1mja7qi` e
  `run-ixlh8o8t`. Os três primeiros lotes desta tarefa
  (`run-c54frnxy`, `run-mvk6g9ff` e `run-znezn39y`) foram preservados no
  mesmo destino com as mesmas verificações. A instalação local b17 permanece
  com seu binário anterior.

## Widgets opcionais na Sessão básica e custo do monitor de entrada — 16/11/2026

- **Opções → Sessão básica do Plasma** e `startup basic-sync --confirmar`
  programam um drop-in de usuário para `plasma-plasmashell.service`.
  O preparo ocorre no próximo início do Plasma, com verificação de cgroup,
  ausência de outro Plasma do usuário, limites, intenção durável e leitura
  após a escrita. A unit segue iniciando se o preparo for recusado.
  Desligar a Sessão básica agenda a restauração. O drop-in de preparo
  permanece para conseguir restaurar mesmo sem a interface do Fôlego aberta.
  [API e formato do desktop](https://develop.kde.org/docs/plasma/scripting/) ·
  [Unit systemd](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html).
- Catálogo restrito a `org.phasezero.deckpanel`, `org.codex.quotapanel` e
  aos dois IDs do widget Filtrar ruídos do BigLinux. O filtro de áudio
  continua com o responsável atual. Controles do painel e widgets sem
  classificação são preservados. O arquivo fica intacto enquanto Plasma
  está rodando. A restauração conserva configuração e posição dos widgets,
  mescla mudanças alheias de ordem e recusa IDs reutilizados ou layout
  desconhecido.
- Na b16 instalada, seis inspeções de entrada no Wayland a intervalos de 10 s,
  sem executar reparos. Mediana por ciclo: **2,34 s** de relógio e **1,79 s**
  de CPU local somando Python e filhos. KWin: **16 chamadas, 1,19 s de relógio
  e 0,98 s de CPU** nos clientes. Áudio: **8 chamadas e 0,22 s de CPU**.
  Consultas agrupadas a systemd/containers: **3 chamadas e 0,32 s de CPU**.
  O cgroup do monitor residente usou **20,03% de um núcleo** em 52 s.
- Uma segunda janela de quatro inspeções incluiu a Steam: **0,18 s** de CPU
  por sondagem Steam e **0,35 s** nos outros responsáveis. KWin variou de
  **0,87 a 0,98 s** entre as duas medianas. CPU mede clientes locais, sem
  atribuir ao monitor o consumo interno de KWin, PipeWire ou Docker.
  Prioridade de otimização: reutilizar transporte D-Bus nas consultas ao
  KWin, mantendo a revalidação de identidade e origem no ato de reparar.
- Testes focados: **67 aprovados** em 15,09 s (`run-msdq44w9`, Python 3.14.7,
  Qt offscreen, HOME/XDG privados, cgroup de 1 núcleo e 2 GiB). O KConfig
  nativo interpretou corretamente uma cópia privada do layout real
  reduzido e a restauração sem edições devolveu os bytes exatos. Uma
  janela própria KDE/Wayland exibiu o agendamento no painel Opções.
  `systemd-analyze --user verify` aceitou o drop-in junto da unit do
  Plasma instalada. O comando de preparo fora da unit foi recusado.
  Amostras privadas e verificações em `.scratch/plasma-basic-widgets-20261116/`.
- **0.2.0b17 instalada no Jupiter** a partir de
  `5bcaf31950443bedf9a4e02c7ef7fe1e8a253399`, confirmado no
  [PR #9](https://github.com/Misael-art/Folego/pull/9) com os gates de núcleo/CLI,
  Qt offscreen e Windows aprovados. Wheel offline de 615.984 bytes, SHA-256
  `321a6c35883ed4f0c575545d530ee95343b69587d6a0a62b32666d23db88e784`.
  Os 195 arquivos de runtime conferem entre fonte congelada, wheel e
  ambiente instalado. Build e instalação de dependências usaram o cache
  do projeto, um worker, até meio núcleo e 1 GiB por escopo. Havia cerca
  de 7 GiB de RAM disponível, 81 GiB livres, 57–58 °C no sensor com trip
  passivo de 100 °C, sem paginação ativa nem pressão de memória ou I/O.
- GUI, Entrada e Desempenho ativos na b17, sem reinício inesperado e com a
  política de entrada preservada. O recibo privado
  `~/.local/state/folego/install-receipts/0.2.0b17.json` guarda originais,
  hashes e identidades. O ambiente anterior permanece disponível.
  `startup basic-status --json` confirmou a opção ligada, sem conflitos,
  com o preparo programado. O Plasma manteve o PID 3486 e o novo `ExecStartPre`
  ainda não executou. Os widgets seguem presentes na sessão em curso.
  Em 27 s já na b17, a linha de base foi **19,39% de um núcleo** para o
  monitor de entrada, **8,73%** para Desempenho, **32,81%** para a GUI e
  **40,30%** para o Plasma. A observação recente do monitor estava em
  `waiting`. Os números por cgroup incluem os descendentes e refletem a
  sessão com os widgets ainda ativos.
  No próximo início normal do Plasma, conferir no status o efeito e repetir
  a medição de CPU do Plasma e do monitor sob condições comparáveis.

## Fôlego 0.2.0b16 instalado e varredura de recursos — 16/11/2026

- Instalação local autorizada no Jupiter. Fonte
  `2358b691129144b19a210fb25a46e5c12647530b`, confirmada no
  [PR #9](https://github.com/Misael-art/Folego/pull/9), com gates Linux
  headless, CLI, Qt offscreen e Windows aprovados. Suíte local focada:
  **98 aprovados** em 21,09 s, `run-v3ksu3gm`, Python 3.14.7 e Qt 6.12,
  um núcleo, 2 GiB e HOME/XDG privados. A evidência própria de QA
  `run-jd6479yn` foi movida integralmente para
  `.scratch/dev-tests-reviewed/` após verificar encerramento, mesmo
  filesystem, inode e ausência de uso observado. Nada foi descartado.
- Wheel offline de 610.290 bytes, SHA-256
  `804647ae7bcd6aee6ba7b8dd0d28b8e5ddbfb492e2b886bb78001e9a0d46ff3f`.
  Os 194 arquivos de runtime conferiram entre fonte congelada, wheel
  e ambiente `.dev/venv-host-b16`. Dependências GUI vieram do cache
  com hashes do lockfile. Comparação de cinco hashes dos pontos de
  entrada confirmada antes da troca. Instalação preservou política de
  entrada, autostart, atalhos e ambiente anterior para retorno.
  Originais, intenção/ID e hashes no recibo privado
  `~/.local/state/folego/install-receipts/0.2.0b16.json`.
- Interface **753706**, entrada **753591** e Desempenho **753607**,
  ativos na b16 e sem reinício inesperado. O KDE/Wayland confirmou a
  janela da GUI nova. O monitor residente emitiu amostra válida e o
  opt-in de reenumeração de áudio continua ligado. A operação antiga
  `58176bdf86c94e759e43f661630c5ce8` ainda precisa de comprovação em
  Entrada. A instalação preservou esse bloqueio.
- Dois boots antigos foram arquivados pelo fluxo coordenado. Ambos
  consultáveis e com SHA-256 confirmado, 273.657 e 256 bytes. A
  gravação neste boot voltou e entregou 11 amostras na verificação.
  Há 64 arquivos ativos, contando o boot atual. Antes de um boot
  novo, arquivar mais um registro histórico para abrir a próxima vaga.
- Medidas de 36,59 s antes e 36,50 s depois, sem carga artificial.
  CPU total **66,03% → 51,63%**, PSI de CPU **8,48% → 4,42%**.
  Em percentual de um núcleo: central **45,95% → 30,95%**,
  conjunto Fôlego **71,54% → 60,49%**, Codex Desktop
  **320,94% → 228,46%**, Plasma e KWin **63,73% → 61,86%**.
  A variação do Codex e a troca do launcher da GUI impedem atribuir
  toda a diferença ao Fôlego. Sem quota de CPU observada nos cgroups
  verificados, sem troca ativa, cerca de 7,2 GiB livres de RAM,
  ACPI a 60–61 °C e NVMe ativo em menos de 1% das janelas. Perfil
  de economia segue selecionado.
- A maior oportunidade continua sendo medir o Codex Desktop com
  renderização acelerada em abertura isolada, preservando a opção
  SwiftShader de retorno e considerando o histórico de falha de
  abertura. O BigLinux instalado ainda tem o ciclo de 100 ms do applet
  Filtrar ruídos. A distribuição oferece **26.10.14-0055**, com a
  correção já verificada no pacote oficial. Próximo ganho no Fôlego:
  medir e reduzir o custo das consultas KWin e aos responsáveis no
  monitor residente, com prova nova no momento dos reparos.
- Disco Btrfs compartilhado em atenção, **91,4% e 80,2 GiB
  disponíveis**. Espera por I/O abaixo de 0,5%, sem delta nos erros
  Btrfs. A medição limitada de cache e projetos foi parcial.
  Desempenho não encontrou alvo elegível a fechar. Sem alteração
  em Codex, Plasma, perfil de energia ou pacotes do sistema.
  Amostras e verificação do wheel em
  `.scratch/performance-b16-20261116/`. Sem release pública.

## CPU alta em segundo plano — 16/11/2026

- Na janela de 30,34 s às 04:51 -03, a ocupação do host foi **82,4%**,
  PSI de CPU **21,87%**, I/O wait 0,15%, sem troca de páginas. Medição
  com a sessão Codex do diagnóstico aberta. Em equivalentes de uma CPU
  lógica, a árvore do Codex Desktop ocupou 3,26; Plasma mais KWin,
  1,56; os três cgroups do Fôlego b15, 0,81. O renderizador do Codex
  marcou 85,4% de um núcleo, o processo com SwiftShader 42,2% e o
  app-server 28,4%, fora os filhos. Nenhum build foi observado.
- O Plasma carregava o applet `org.biglinux.micnoise` do pacote
  `biglinux-noise-reduction-pipewire` **26.04.28-1709**. O arquivo
  `~/.config/biglinux-microphone/settings.json` não existia e a espera
  por ele retornou erro em 19,4 ms. O QML instalado agenda nova
  tentativa em 100 ms mesmo nesse caso, com lançamentos repetidos
  de shell/inotify observados no cgroup. Os filhos colhidos pelo
  Plasma ocuparam cerca de 0,29 núcleo no intervalo, de forma agregada.
  O pacote **26.10.14-0055** do repositório oficial BigLinux Stable foi
  consultado sem instalação. O arquivo de 2 MB conferiu com o SHA-256
  do catálogo local. Seu applet trata diretório ausente e aumenta o
  intervalo entre falhas até 60 s. Ainda falta comparar CPU após
  desativar o applet antigo ou atualizar pelo fluxo da distribuição.
  [Código do BigLinux](https://github.com/biglinux/biglinux-noise-reduction-pipewire/blob/main/usr/share/plasma/plasmoids/br.com.biglinux.micnoise/contents/ui/main.qml).
- A central do Fôlego e o serviço de entrada faziam a mesma inspeção
  nativa a cada 10 s, inclusive com a aba Entrada oculta. O serviço
  passa a publicar no estado privado uma visão de exibição limitada,
  sem planos. A aba oculta reutiliza essa amostra quando o boot,
  o PID/starttime e a idade são válidos. Aba visível, verificação
  manual ou falta de amostra confiável continuam usando inspeção
  direta. Cadência, política e checagens antes de reparo do serviço
  permanecem em vigor. Presença do Codex Web mantém halo estático,
  e entregas confirmadas continuam pulsando.
- QA em janela própria KDE/Wayland com HOME/XDG privados e coletor
  descartável. Um ciclo residente, zero inspeções duplicadas com a
  aba oculta, nova inspeção ao abrir, halo estático com Web residente
  e pulso ao receber entrega passaram. A suíte focada pelo `./dev test`
  foi recusada pelo limite de 20 sessões retidas. Sem benchmark A/B
  do custo total e sem alterações em áudio, Plasma, Codex ou na
  instância b15 em execução.

## Gestão de disco e custo da observação — 15/11/2026

- **Disco → Saúde do host → Espaço em disco** e `./dev run disk health --json`
  mostram a capacidade disponível informada pelo kernel para o sistema e a
  pasta pessoal, com NVMe identificado por sysfs. O Btrfs compartilhado
  aparece como uma unidade. Atenção a partir de 90% de uso ou abaixo de
  20 GiB livres, crítico a partir de 95% ou abaixo de 10 GiB. A GUI guarda
  uma amostra de espaço por hora no estado privado, com janela de até 24 h.
  A CLI consulta essa tendência sem gravar. Um volume ilegível fica explicitamente
  desconhecido. Capacidade e contadores de integridade Btrfs são distintos.
- **Disco → Medir pasta…** e `./dev run disk usage [pasta] --json` agrupam
  blocos ocupados pelos itens da pasta escolhida na HOME. O limite é de
  12.000 entradas, 2 s cooperativos e 20 itens exibidos. A GUI usa filho
  com prazo. A leitura não abre conteúdo, atravessa links ou cruza montagens.
  Arquivos esparsos são medidos pelos blocos e hardlinks contam uma vez na
  leitura; clones e snapshots Btrfs podem compartilhar blocos. Uma amostra
  parcial não estima quanto seria liberado. A quarentena no mesmo volume
  conserva os blocos até a purga manual.
- O gravador da linha do tempo bloqueia o 65º arquivo antes da criação.
  A leitura valida e mostra o excesso legado de um arquivo como parcial.
  Para abrir espaço para novos boots preservando registros, liste
  `./dev run disk timeline-archive`, escolha um boot anterior e revise
  com `./dev run disk timeline-archive <boot-id> --json`. Execute o JSON
  revisado com `./dev run disk timeline-archive --plan '<JSON>' --confirmar`.
  O arquivamento usa o diário, revalida boot, montagem, identidade e hash
  e confirma os bytes após o rename atômico. Consulte o recibo pelo ID e
  o conteúdo com `./dev run disk timeline --boot-id <boot-id>`. O arquivo
  irmão `host-timeline-archive` tem orçamento de 256 arquivos e 128 MiB,
  sem purga automática. Para o excesso de 65 arquivos com um boot novo,
  são necessários dois arquivamentos revisados para voltar a 63 e abrir
  a vaga de gravação. Boot ativo ou registro ilegível é preservado.
- O timer que entrega coletas Qt só fica ligado enquanto existe uma coleta
  em voo. As cadências dos coletores e da proteção de entrada foram
  preservadas. Desempenho mostra PSI de CPU e os grupos de maior custo.
  CPU alta na árvore protegida deixou de disparar fechamento automático.
  Memória baixa ou PSI de memória ainda exigem as regras e revalidações
  existentes antes de um fechamento.
- Validação local: `./dev test` focado em espaço, histórico, saúde do host,
  CLI/aba Disco, workers e Desempenho, **121 aprovados** em 69,16 s
  (`run-jd6479yn`, Python 3.14.7, Qt offscreen, HOME/XDG privados,
  1 núcleo e 2 GiB). Janela própria no KDE/Wayland abriu a aba Disco,
  acionou Medir pasta e confirmou o resultado do filho CLI com uma
  seleção descartável injetada. A CLI direta confirmou o NVMe Btrfs
  compartilhado a 91,4%, com 80,2 GiB disponíveis. Sem benchmark A/B de
  CPU. Suítes completas locais não repetidas com pressão de CPU e o
  orçamento de 20 runs retidos atingido. A instância instalada b15 segue
  ativa; nenhum histórico da sessão física foi movido.
- Código `4d332fb0ed961a6551b51b7d897ab8fc0e35d552` confirmado no
  [PR #9](https://github.com/Misael-art/Folego/pull/9). CI Linux e Windows
  em andamento na primeira consulta. A CLI nova leu 80 amostras apesar
  dos 65 arquivos ativos e validou dois planos de arquivamento em
  somente leitura. A ativação nesta sessão e os dois arquivamentos
  confirmados permanecem pendentes.

## Lentidão no Jupiter com o desktop em uso — 15/11/2026

- Às 22:17 -03, carga de 1 min de 11,55 para 8 CPUs lógicas, PSI de CPU
  `some avg10=29,93%` e `avg60=23,64%`. A RAM disponível era 6,3 GiB,
  sem troca ativa em cinco leituras de `vmstat`. PSI de memória 0% e
  PSI de I/O `some avg10=0,37%`. A energia externa estava conectada e
  o perfil de energia já estava em economia.
- Entre 22:21:23 e 22:22:08 -03, quatro leituras de contadores em
  `/proc` e cgroups, espaçadas por 15 s, sem outras consultas emitidas pelo
  observador nesse intervalo. CPU total ocupada em média 54,7%, espera por
  disco 0,38%, PSI de CPU `some` 6,16% no intervalo, 6,90–6,91 GiB
  disponíveis, zero páginas entrando ou saindo da swap e ACPI a 61 °C
  (passivo 100 °C, crítico 105 °C). A janela ainda inclui a sessão do
  diagnóstico e não certifica repouso. Nenhum build foi observado nas amostras.
- Na mesma janela, com 100% equivalendo a uma CPU lógica: os dois cgroups
  da **mesma árvore** do Codex Desktop somaram 170,2%. O processo Electron
  com ANGLE/SwiftShader usou 80,3%, o renderizador principal 63,2% e o
  app-server 4,6%. O Plasma usou 47,7% por cgroup e o KWin 41,8%.
  O Fôlego b15 somou 94,6% pelos três cgroups (central 62,1%, entrada
  21,8%, Desempenho 10,7%, incluindo subprocessos). O processo gráfico
  do Fôlego, isolado, estava em 36,2%. A configuração do Desktop mantém
  SwiftShader, uma mitigação prévia de falha de abertura que renderiza
  em CPU. A coleta não comparou renderização acelerada e software.
  [Documentação do Chromium](https://chromium.googlesource.com/chromium/src/+/main/docs/gpu/swiftshader.md).
- Uma amostragem adicional de cgroups durante 12 s observou consultas
  repetidas a `qdbus6`, `kdotool` e `pactl` na central e a `qdbus6`
  no serviço de entrada. O Plasma criou filhos de shell e de monitoramento.
  Essas observações orientam a medição por coletor, sem atribuir todo o
  custo de cada grupo a um único helper. Começar pela thread gráfica e
  pelas consultas repetidas da central, com QA de custo em sessão própria.
  Reduzir repinturas e inventários de apresentação sob pressão, preservando
  a cadência e a revalidação da proteção de entrada.
- `performance plan` no ambiente gráfico retornou nenhuma sugestão.
  O executor opcional estava ativo, disjuntor fechado e último ciclo
  consultado sem gatilho. Codex, Plasma e Fôlego são protegidos. O código
  atual deriva `busy` da CPU da árvore protegida e chama isso de
  «agentes em build/teste». Renderização basta para elevar a carga da
  árvore. Próximo incremento: manter a proteção ampla, mostrar consumo
  residente separado de trabalho confirmado e condicionar o gatilho a
  evidência do trabalho ou da pressão do recurso. Reusar os grupos de
  Desempenho e o PSI já coletado para atribuir pressão de CPU por janela.
- A CLI `disk timeline` retornou inventário inválido. O diretório privado
  tinha 65 arquivos regulares de boots, 12,57 MiB no total e nenhum
  arquivo deste boot. O gravador permite a criação do 65º arquivo quando
  há exatamente 64; a partir daí, leitura e gravação recusam o inventário.
  Corrigir o limite antes da criação e recuperar o histórico por retenção
  verificada de boots anteriores, com consulta e restauração. Nenhum
  histórico foi movido ou descartado nesta investigação.
- Btrfs do HOME a 97%, com cerca de 35 GiB livres, ante 118 GiB em 11/11
  e 63 GiB à noite daquele dia. A baixa espera por I/O nesta janela mantém
  a ocupação como risco de capacidade independente. `disk health` mostrou
  os 6.741 erros de corrupção históricos estáveis. Mostrar espaço e
  tendência do disco persistente na área de saúde, com inventário sob
  demanda e revisão dos candidatos pelo responsável.
- Diagnóstico observacional no host KDE/Wayland, com CLI instalada b15,
  `vmstat`, `top`, `sensors`, `df`, `btrfs filesystem usage` e
  deltas dos contadores do kernel. Sem build, benchmark artificial,
  mudança de flags, encerramento de aplicativos ou limpeza do host.

## Recuperação automática das rotas de áudio após dispositivo ocupado — 0.2.0b15

- Pedido posterior ao reparo manual de 13/11 autoriza colocar essa recuperação
  no automático neste host. O novo diagnóstico `audio-nodes-missing-after-busy`
  integra `DeckProfiles` ao monitor, CLI e cartão existentes pela mesma opção
  de reenumeração, já habilitada aqui.
- Exige perfil ativo e persistido `HiFi (Mic, Speaker)`, captura ALSA, fontes
  virtuais identificadas, PCMs internos livres e ausência de outra rota física.
  Prova os dois erros de abertura acp5x no journal do boot e PID/UID/unit do
  PipeWire atual, após o início dos responsáveis atuais. Consulta limitada a
  64 registros, 64 KiB e dois segundos. Erro, histórico antigo, outro owner,
  dispositivo ocupado ou rota externa deixam o estado para revisão.
- O fluxo compartilha opt-in, referência saudável, duas amostras frescas,
  intenção/ID, coordenador, revalidação no ato, orçamento de três por hora,
  intervalo de 120 s e disjuntor. Confirma a cadeia física → echo-cancel →
  mic-biglinux após o efeito. O caso com perfil ativo reconsulta também a falha
  e o uso dos PCMs imediatamente antes do restart.
- Fonte congelada para o pacote em `.scratch/microphone-auto-b15/source`.
  Foco inicial **56 passed** em 10,79 s, `run-hebwgenr`. Gates finais com o
  caso de timeout incluído, `./dev test-headless <fonte>/tests -o pythonpath=<fonte>/src`
  e `./dev test` com os mesmos alvos absolutos, **1502 passed, 2 skipped** em
  49,69 s (`run-dc_bkqkw`) e **1940 passed, 2 skipped** em 167,65 s
  (`run-0wo0ba0c`). Python 3.14.7, HOME/XDG privados, um núcleo e 2 GiB por
  scope, execução sequencial. Permanecem 19 slots de QA, com evidências retidas.
- Wheel **599107 bytes**, SHA-256
  `a79ac99a690b58532aa5928ff4de36b2999ca7ed6df1013af546b4006b5f20f6`,
  com 191 arquivos de runtime iguais à fonte testada. Build offline, backend
  fixado e dependências Qt 6.12.0 reutilizadas do cache com hashes do lockfile.
  Ambiente instalado preparado em `.dev/venv-host-b15`.
- Fluxo real KDE/Wayland com esse wheel em janela própria **800×565**, efeito
  descartável e diálogo nativo. A confirmação apresenta o caso de dispositivo
  ocupado e habilita a opção pelo mesmo encaminhamento. Sem rolagem horizontal.
  O harness inicial clicou no centro sem área de clique e depois encerrou o
  diálogo sem escolher o botão. A prova final clicou no indicador e em Yes.
  As três tentativas anteriores ficam como falhas preservadas. Recibo/capturas
  em `.scratch/microphone-auto-b15/wayland-confirmed/`.
- **Instalado e ativo neste host**, com política e referência saudável
  preservadas. Monitor passou de 4067 para **238080** e GUI de 4048 para
  **238092**, ambos em `.dev/venv-host-b15`, ativos e `NRestarts=0`. Recarga
  por SIGTERM acompanhado após boot/PID/starttime/executável/cgroup com um
  principal. Menu, Desktop, autostart e units futuras apontam ao wheel.
  Desempenho **4069** e WirePlumber **170788** mantiveram seus PIDs. O comando
  instalado, fora do checkout, confirmou microfone saudável, guarda ativa,
  opt-in de reenumeração ligado e disjuntor vazio após a recarga.
- Originais dos cinco entrypoints, intenção/ID, hashes antes/depois e readback
  em `~/.local/state/folego/install-receipts/0.2.0b15.json`. Evidência sanitizada
  em [audio-busy-b15.json](handoff/validation/audio-busy-b15.json). A próxima
  falha natural continua sendo o aceite físico da nova condição. As alterações
  preexistentes de renderização Codex permanecem preservadas no working tree.
- Fonte **77a0c0d878169ee25d1ce43cb738deff5276af62**, SHA remoto conferido,
  com [CI](https://github.com/Misael-art/Folego/actions/runs/43475137274) e
  [Windows](https://github.com/Misael-art/Folego/actions/runs/43475137451)
  aprovados. O [PR #9](https://github.com/Misael-art/Folego/pull/9) foi atualizado
  pela CLI autenticada após o conector retornar HTTP 403 na edição. Coletor
  temporário de recursos encerrado após a instalação.

## Microfone sem fonte física após dispositivo ocupado no login — 13/11/2026

- Investigação solicitada pelo usuário. No boot `70f177c8`, às 13:07:02 -03,
  PipeWire registrou falha ao abrir captura acp5x/0 e reprodução acp5x/1 por
  dispositivo ocupado. WirePlumber abortou a criação dos dois endpoints HiFi
  e o AEC passou a informar ausência da fonte física.
- ALSA reconhece a captura e os alto-falantes. Perfil ativo e persistido
  `HiFi (Mic, Speaker)`, controles `Int Mic`/`DMIC Enable` ligados e entrada
  padrão `mic-biglinux`, sem mute e a 94%. O grafo contém apenas as fontes
  virtuais e a saída falsa. Às 13:22–13:25, os três PCMs internos estavam
  `closed`. O responsável pela ocupação inicial permanece indeterminado.
  O journal registra gerenciadores dos UIDs 1000 e 949 durante o login.
- Diagnóstico do Fôlego instalado b14 mantém microfone em `unknown`, com
  perfil interno ativo e captura física ausente. A reenumeração automática
  está habilitada, mas o detector autorizado cobre perfil ausente e placa
  desligada. O caso observado exige revisão manual específica.
- Plano privado `513d8c0f-b1cb-4631-85f8-587b344f1a37` preparado com o adaptador
  instalado `WirePlumberRecovery.probe`. Conferiu preferência salva, captura
  ALSA, outras rotas, unit de sistema sem drop-ins, executável root-owned e
  cgroup com um processo. Identidade histórica WirePlumber PID 2144,
  starttime 1586. Qualquer efeito exige nova revalidação no ato.
- O usuário autorizou o reparo manual. Às **14:16:44 -03**, o adaptador
  instalado reiniciou `wireplumber.service` após revalidar a identidade,
  preferência salva, PCMs livres, ausência de outras rotas/leases/pendências
  de áudio, orçamento e responsável externo. O coordenador e diário existentes
  registraram intenção antes do efeito e resultado **sucesso** no mesmo ID.
  Houve uma tentativa manual, contabilizada no orçamento do microfone.
- WirePlumber passou de PID 2144 para **170788**, starttime 419929. A fonte
  física HiFi e os alto-falantes reapareceram. Cadeia física → echo-cancel →
  mic-biglinux confirmada saudável em amostras estáveis, padrão mic-biglinux,
  sem mute e a 94%. PipeWire **2142**, Pulse **3854** e monitor Fôlego **4067**
  mantiveram seus PIDs. A saída física reapareceu com mute/volume zero salvos.
  A validação de voz pelo usuário permanece pendente.
- Recibos anterior/posterior, perfis salvos, grafo e resultado em
  `.scratch/microphone-20261113/`, privado. Alteração versionada deste lote
  exclusivamente documental, com revisão de diff e referências. As mudanças
  locais anteriores de renderização Codex seguem fora do commit.
- Reparo documentado em **1c41e91fe33d08dae68b949b412efaeaf78489c5**,
  SHA remoto confirmado no PR #9. `git diff --check` passou e o comando
  instalado confirmou microfone saudável, guarda ativa e disjuntor vazio
  às 14:17:41 -03. A consulta inicial de CI desse SHA retornou zero execuções.
  CI e Windows da base `5fcdd95` estavam aprovados.
- Diagnóstico preservado em **6598d0092a2537da0730f8d5d724813143a289f4**,
  SHA remoto conferido no PR #9. A consulta inicial do novo SHA retornou zero
  execuções de CI. CI e Windows da base `f5ea713` estavam aprovados.

## Codex Desktop e Web juntos — observação de 12/11/2026

- Pedido: abrir Desktop, observar recursos e depois abrir o Web em conjunto.
  Launchers instalados, KDE/Wayland real, sem stress artificial, builds,
  instalações ou prompts submetidos pelo observador. O backend Web já estava
  residente/oculto desde o boot; a primeira etapa não foi Desktop isolado.
- Etapa conjunta válida: **11:12:39–11:23:11 UTC**, **43 amostras** a cada
  15 s, **631,56 s** entre a primeira e a última; maior intervalo 15,05 s.
  Temperatura **48–65 °C**, mínimo **6,332 GiB disponíveis**, CPU do host
  média **23,25%**, máximo **36,85%**. Zero escrita de swap; houve leituras
  pontuais de até 1421,27 KiB/s. PSI some/avg60 máximo: memória **0,18%**,
  I/O **0,23%**. Trip passivo/crítico do sensor: 100/105 °C.
- Desktop normal, janela do perfil Web e backend preservaram PID/starttime;
  mesmo boot e ambas as janelas presentes ao concluir. Capturas privadas
  confirmaram conteúdo do Desktop, campo de mensagem e modelo Web renderizados.
  Sem OOM, reset/fault de GPU ou coredump Codex nos journals consultados até
  11:23:14 UTC. Isso cobre abertura/uso normal por minutos, não tarefas longas,
  recuperação do provedor ou causa resolvida dos cortes anteriores.
- Limitações preservadas: o coletor inicial não reconhecia argv[0] agregado
  do Electron; identidade foi corrigida pelo executável, com uma lacuna
  registrada na primeira etapa. O primeiro lançamento Web em unit transiente
  `Type=exec` perdeu o filho quando o wrapper terminou; só após confirmar sua
  ausência, repetiu-se com `ExitType=cgroup`. Não foi crash atribuído ao app.
- Um helper de diagnóstico leu indevidamente um log preexistente de **1,126 GB**
  inteiro e adicionou pressão transitória de RAM/swap; terminou normalmente.
  A folga se recuperou sem sinalizar apps. Esse intervalo inicial inteiro foi
  excluído da etapa conjunta válida, mas suas métricas estão no recibo.
  Leituras posteriores limitaram bytes por seek/tail. Não repetir leitura
  integral/splitlines de logs sem conferir tamanho e orçamento de memória.
- A captura Computer Use falhou no KDE; Spectacle instalado capturou a janela
  ativa. O primeiro frame Desktop tinha conversa em branco e o tail histórico
  continha avisos ResizeObserver; captura posterior mostrou conteúdo e os
  trechos novos acompanhados não repetiram o aviso. Sem alterar flags ou usar
  sessões/conversas como fixtures de envio.
- Coletor temporário encerrado; os dois aplicativos permanecem abertos por
  pedido do usuário, sem habilitar autostart novo. Evidência sanitizada em
  [codex-desktop-web-observation-2026-11-12.json](handoff/validation/codex-desktop-web-observation-2026-11-12.json).
  Capturas, amostras detalhadas e logs privados em
  `.scratch/codex-stability-20261112/`; nenhum conteúdo de conta/conversa foi
  publicado. Alterações preexistentes de renderização Codex continuam fora
  deste lote documental. Próximo passo: observar uso prolongado normal,
  preservando margem e reavaliando os recursos antes de qualquer build.
- Registro **ad951f590702065abb37d2314d87c567f26f16b2**, SHA remoto
  confirmado no [PR #9](https://github.com/Misael-art/Folego/pull/9).
  JSON, contagens, identidades, unidades, janelas temporais, referências,
  exclusão de conteúdo privado e `git diff --check` conferidos; sem suíte
  local por ser documentação. [CI deste SHA](https://github.com/Misael-art/Folego/actions/runs/43209197113)
  estava **queued** na consulta de publicação. Na base `4e75a21`, CI e
  Windows estavam concluídos com sucesso. Aprendizados salvos e relidos na
  memória em `gotchas/codex-observation-bounded-logs-and-launch-lifetime-20261112.md`.

## Orientação opcional e automática dos agentes — 0.2.0b14

- Pedido de 12/11: integrar a orientação de uso cuidadoso ao produto, habilitar
  neste host e publicar/instalar a versão atual. GUI em Opções, CLI `ai care-*`
  e uma preferência independente. Catálogo limitado aos homes conhecidos e
  perfis nativos/Web existentes; nenhum projeto ou agente é executado.
- Com a opção habilitada, descoberta ao abrir e a cada três minutos por worker
  sem fila acumulada. A varredura periódica reutiliza `Poller`, sem criar um
  diretório temporário de subprocesso a cada ciclo. Só acrescenta um bloco
  `FOLEGO HOST CARE v1`; desligar retira a inserção e preserva texto/permissões
  pessoais, inclusive edições posteriores. Novas instalações começam desligadas;
  este host recebe enable explícito na instalação. Não amplia grants ou impõe
  limites de recursos pelo kernel. [Contrato e recuperação](BASE-DO-HOST.md#recurso-opcional-no-fôlego-020b14).
- Recibo privado com originais, intenção/ID antes do efeito, coordenador,
  revalidação e readback. Resultado incerto bloqueia replay; reconciliação só
  consulta o mesmo ID. Migração dos blocos manuais exige manifesto e hashes,
  incluindo prova de que nada fora da inserção foi substituído. Opt-out fica
  salvo mesmo se um arquivo alterado impedir a restauração.
- Gates finais da fonte congelada: **1475 passed, 2 skipped** headless,
  47,04 s, `run-q7hfwx_l`; **1913 passed, 2 skipped** Qt, 161,29 s,
  `run-hk28rikm`. Comandos `./dev test-headless <fonte>/tests -o
  pythonpath=<fonte>/src` e `./dev test` com os mesmos alvos absolutos.
  Fonte em `.scratch/agent-care-b14/source`, árvore
  `05bc107f0c45d45ca3773381d1e42025b9f83777`; os 191 arquivos do runtime foram
  conferidos contra essa árvore. Código anterior de renderização Codex fica
  preservado e fora da fonte da release; não foi incluída a sua falha preexistente.
- Fluxo real KDE/Wayland em janela própria, **800×387**, sem rolagem horizontal:
  checkbox/worker aplicam, novo cliente é descoberto, texto acrescentado depois
  e modo 0640 permanecem ao desligar, arquivos criados são restaurados e timer
  para. Somente HOME/XDG descartáveis. A primeira tentativa do harness falhou
  por geometria de scroll ainda não estabilizada; a prova final aguarda essa
  geometria. Recibo/captura em `.scratch/agent-care-b14/wayland-release/`.
- QA sequencial, CPU limitada a um núcleo e memória a 2 GiB. Na janela de
  cinco amostras a cada 20 s, máximo 60 °C, mínimo 7,51 GiB disponíveis e
  máximo 206 MiB de memória/cache no scope. Sem teste de carga física ou aceite
  de estabilidade prolongada. Adoção somente leitura comprovou 15 arquivos
  globais e nenhuma preferência/recibo anterior deste recurso no host.
- O wrapper recusou 20 slots de QA. Seis runs concluídos, com runner ausente
  e consulta privilegiada `lsof +D` sem referências, foram preservados em
  `.scratch/dev-tests-reviewed/20261112-agent-care/`. Os avisos lsof referiam-se
  a mounts externos `/run/user/{doc,gvfs}`, sem mounts sob os alvos. Manifesto
  conserva origens, logs e hashes integrais. Arquivos esparsos têm tamanho
  lógico de GiB: a conferência foi concluída em blocos de 1 MiB, CPU 50% e
  memória 256 MiB, sem apagar payloads ou ampliar o teto. O primeiro verificador
  de leitura integral foi interrompido somente no processo próprio.
- Quatro focos próprios encerrados também foram preservados no subdiretório
  `focused`, com manifests, hashes, identidade/inodes e consulta lsof do UID
  sem referências. Avisos sobre mounts Docker externos ficaram no recibo
  privado; nenhum processo de Docker ou de outra tarefa foi interrompido.
- **Publicada e instalada**: [v0.2.0b14](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b14),
  ID `442756974`, em **2026-11-12T10:00:07Z**. Fonte imutável
  **859c7cce155235de02a58d25e70cedfebf370229**, tag anotada
  `fd028429ab0441da9fb792eff37d7cbed3622523`; SHA remoto conferido.
  Oito jobs do código e quatro da tag passaram, incluindo Windows:
  [CI da tag](https://github.com/Misael-art/Folego/actions/runs/43195773544) e
  [Windows](https://github.com/Misael-art/Folego/actions/runs/43195773632).
  CodeRabbit/Sourcery ficaram skipped. [PR #9](https://github.com/Misael-art/Folego/pull/9)
  permanece aberto, sem merge.
- Fonte completa com **1039 arquivos** conferidos contra o commit e **191
  arquivos de runtime** iguais no wheel/sdist. Build offline, backend fixado e
  um job. Quatro assets: fonte completa 22.331.254 bytes, wheel 597.751 bytes,
  sdist 822.331 bytes e SHA256SUMS 284 bytes. Metadados/digests do servidor e
  downloads públicos **sem autenticação** coincidiram com todos os tamanhos
  e hashes locais. Valores completos em
  [agent-care-b14.json](handoff/validation/agent-care-b14.json).
- Wheel testado fora do checkout em `.dev/venv-release-b14`, sem Qt: CLI
  aplica/sincroniza/restaura arquivos descartáveis com edição posterior e modo
  preservados. GUI do mesmo wheel validada no Wayland em ambiente próprio
  `.dev/venv-host-b14`, com Qt 6.12.0 do cache e hashes do lockfile; nenhum
  download de dependência ou instalação global.
- Neste host: **15 arquivos globais migrados**, habilitado/configurado,
  operação `a11499be-0be7-4cef-a073-dc0d4e26673e`, sem conflitos. A projeção
  de desabilitar confere exatamente com os 15 originais/ausências anteriores;
  não se desligou a orientação real como QA. Sync sem mudança manteve o mesmo
  ID e os mtimes, em 0,0862 s. As instruções do Codex apareceram no contexto
  ativo com o marcador novo; isso não certifica obediência de todos os modelos.
- Menu, Desktop e autostart apontam ao entrypoint do wheel, independente do
  working tree. Somente a GUI própria foi recarregada, após identidade de
  boot/PID/starttime/executável e cgroup com um principal: SIGTERM acompanhado,
  sem SIGKILL. GUI histórica **1690432**, ativa, `NRestarts=0`. Monitores de
  entrada **4382** e desempenho **4383** permaneceram ativos, sem restart ou
  alteração de habilitação; as units futuras apontam ao ambiente do wheel.
  Originais da instalação e recibo privado em
  `~/.local/state/folego/install-receipts/0.2.0b14.json`. PIDs são históricos e
  exigem nova identidade antes de qualquer ação.
- Acionamento periódico **natural** também comprovado com o wheel instalado,
  sem reduzir o intervalo nem chamar sync manual: o novo cliente apareceu
  após **179,98 s**, com timer de 180.000 ms, no Wayland. A edição pessoal/modo
  foi preservada ao desligar e os arquivos criados foram restaurados. Janela
  própria 800×565, zero arquivos reais de agentes usados como fixture.
  Recibo em `.scratch/agent-care-b14/wheel-natural-timer/receipt.json`.
  Uma ocorrência real não equivale a um soak de horas.
- Ao fechar, quatro suítes próprias preliminares encerradas foram preservadas
  em `preliminary-full`, com runner ausente, lsof/environ do UID sem referências
  e os mesmos inodes/metadados antes/depois do rename no Btrfs. Não se releu
  payload esparso nem se apagou conteúdo. Restaram **16 slots ativos** no
  wrapper, com os dois gates finais preservados em seus caminhos originais.

## Cuidados de recursos nos IDEs e CLIs — 12/11/2026

- Pedido: percorrer os agentes instalados e incorporar cuidados preventivos
  para não pressionar o host. Aplicados 17 arquivos: coleção/projeto, quatro
  homes Codex e regras globais de Claude, OpenCode, Antigravity, Hermes,
  Cursor, Continue, Prime Agent, ZCode, Qoder e Copilot/Local do VS Code.
  Caminhos, loaders, fontes oficiais e recuperação em
  [BASE-DO-HOST.md](BASE-DO-HOST.md#diretrizes-globais-dos-agentes--12112026).
- Mesmo bloco gerenciado, com medição prévia, concorrentes por RSS/comando
  completo, uma carga pesada por host, um job inicial, reserva de RAM/disco,
  margem térmica e reavaliação em execução. Sem encerrar trabalho alheio,
  limpar caches compartilhados ou ampliar permissões. 90 °C é prevenção
  conservadora neste host, não conclusão sobre a causa dos resets.
- Validação documental/configuração: 17 readbacks com hashes/modos e conteúdo
  anterior preservados; transformação idempotente; YAML e ativação dos três
  formatos de regra conferidos; descoberta nativa do Prime Agent sem inferência.
  Sem código do produto, GUI/launcher alterado, instalação,
  build ou suíte pesada. As alterações preexistentes de renderização Codex
  continuam fora do lote. Recibo sanitizado em
  [agent-host-care-2026-11-12.json](handoff/validation/agent-host-care-2026-11-12.json).
- Backup privado em `~/.local/state/host-agent-guidelines/20261112T081950Z/`.
  Receita no bloco `HOST RESOURCE CHECK` do `AGENTS.md`; nenhum config privado
  de conta foi publicado. Próximo passo: em uma nova sessão de cada cliente,
  conferir a descoberta e a medição na tarefa real, sem lançar várias cargas
  para QA. A sessão atual e os trabalhos residentes foram preservados.
- Publicação documental: **319d17910fcac689cd4cb3c57fbd05fea6cf7823**,
  remoto confirmado no [PR #9](https://github.com/Misael-art/Folego/pull/9).
  Na consulta após publicar, núcleo/CLI/Windows da primeira rodada passaram;
  [Qt offscreen](https://github.com/Misael-art/Folego/actions/runs/43182938947)
  seguia em execução e a atualização do PR iniciou outra rodada. CodeRabbit
  e Sourcery ficaram skipped. Gates locais documentais passaram; sem release
  de produto por manutenção destas diretrizes. Preferência também registrada
  e relida na memória entre projetos em
  `profile/habits/poupar-host-em-todos-ides-e-clis.md`.

## Port nativo Windows e preparação do cartão — 12/11/2026

- Pedido: portar o Fôlego ao contexto Windows do microSD e preparar seu início.
  Implementação em `src/folego/windows`, pacote em `Program Files\Folego` no
  cartão; [guia Windows](WINDOWS.md). Sem Python/Qt/WSL no runtime Windows.
- RAM/CPU/commit/bateria/espaço por Win32, sensores e saúde por consulta Windows;
  uma coleta em worker, alertas limitados, estado pequeno e manual por padrão.
  Regras compartilhadas extraídas para `core/policy.py`, com reexports Linux
  preservados e `policy.json` gerado. Não copia estado/grants/owners Linux.
- Primeiro início preparado no dispatcher existente do cartão; depois uma
  entrada própria HKCU Run, bandeja e atraso de 30 s. Desativável nas Opções.
  Energia manual com intenção/readback/recibo e restauração por host/boot;
  guarda automático por carga é opt-in, distinto do guarda Linux por tensão.
- Local: 40 contratos PowerShell/C# simulados; 62 testes focados de pacote,
  implantação e regras existentes passaram; integração do cartão: 64 checks.
  Suites do working tree: 1462 headless e 1900 Qt passaram, 2 skips em cada;
  ambas tiveram a mesma falha preexistente em
  `test_codex_rendering.py::test_external_changes_preserve_contents_and_permissions[permissions]`,
  código/teste que já estavam untracked antes deste lote e permanecem fora dele.
  Logs: `.scratch/dev-tests/run-1lbcymtv`, `run-luq1b7mv`, foco `run-0pqcwich`.
- Testes serializados, 50–100% de um núcleo e 768 MiB–2 GiB. Nenhuma VM,
  benchmark, mudança de energia Linux ou interrupção de processos de trabalho.
  Backups da integração: `SteamDeck\recovery\folego-startup-original` no cartão;
  inventário canônico em `SteamDeck\preparacao.json`.
- Código **fc1725d89bea1cfe3ceaed8a90e0a5f5c27ef12e**, remoto conferido,
  no [PR #9](https://github.com/Misael-art/Folego/pull/9). A
  [CI Windows](https://github.com/Misael-art/Folego/actions/runs/43145864298)
  passou em Windows-2025: 40 contratos no PowerShell 5.1, probe Win32 real
  somente leitura (incluindo planos) e Forms por 25 s com pelo menos uma
  coleta entregue/renderizada, estado descartável e sem registrar autostart.
  Efeitos de energia e registro permanecem simulados nos contratos.
- [CI Linux da fonte commitada](https://github.com/Misael-art/Folego/actions/runs/43145864356):
  **1444 passed, 2 skipped** headless; **1881 passed, 2 skipped** Qt offscreen;
  CLI isolada aprovada. Os testes/código Codex Rendering locais preexistentes
  não entram nesse SHA, explicando a diferença da suite no working tree.
  Os módulos do pacote no cartão foram conferidos contra esse commit, com BOM
  UTF-8 gerado para PowerShell 5.1; manifesto e backup íntegros.
- Aceite físico de login, APU, toque, sensores, execução prolongada e mudança
  real de energia no Steam Deck permanece pendente. Sem merge ou nova release.

## Prévia 0.2.0b13 publicada e sessão básica aplicada — 11/11/2026

- [Prévia pública v0.2.0b13](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b13),
  publicada em **11/11 às 23:34:48 -03**, ID `442426196`. Fonte imutável
  `b1a44b299e6f375b70283063eb3716de7d566da3`; tag anotada
  `8abdeaf8c882a0dd60f426257dceb1b7e3a6e7da`. Branch e tag conferidas no remoto.
  Os seis jobs do código passaram; os três da tag passaram no run
  [43142068880](https://github.com/Misael-art/Folego/actions/runs/43142068880).
  [PR #9](https://github.com/Misael-art/Folego/pull/9) atualizado e aberto, sem merge.
- Fonte completa com **1021 arquivos** conferidos contra o Git; os **171 módulos**
  do wheel e do sdist também correspondem ao commit. Build offline pelo uv
  gerenciado, com backend fixado e um job, a partir do artefato desse commit.
  Wheel instalado em `.dev/venv-release-b13`, sem dependências/Qt e fora do
  checkout, confirmou versão, CLI real, aplicação/restauração em HOME privado
  e bytes originais exatos. Metadados/hash do servidor e quatro downloads
  públicos sem autenticação coincidiram, inclusive `SHA256SUMS`.

  | Asset | Bytes | SHA-256 |
  | --- | ---: | --- |
  | `Folego-0.2.0b13-source.tar.gz` | 22281153 | `8ef715f48198f8cd9342086d89f440b0000ef9b4746e78613a30968c5c5b1cb8` |
  | `folego-0.2.0b13-py3-none-any.whl` | 567697 | `ce88135678a0403a8bfd9bb31ab04ae25d78d85b01fad1071514291c38e43f5d` |
  | `folego-0.2.0b13.tar.gz` | 790694 | `19a3b5fa67837249cafa7cfe207848937469b86f166b46520cf481de11adb23c` |

- Às **23:32:59**, depois dos gates, foi recarregada somente a GUI existente
  do Fôlego, após comprovar executável, boot, PID/starttime e cgroup com apenas
  seu principal. PID posterior **222229**, ativa, `NRestarts=0`. O monitor de
  entrada manteve PID **4382** e os mesmos estados. Consulta posterior da
  sessão básica confirmou o mesmo ID, ligada/configurada e sem conflito.
  O perfil segue em economia; última consulta térmica em 50 °C.
- A primeira tentativa de publicar a tag foi recusada pelo guard porque
  faltava a autorização por SHA no registro central. O pedido explícito de
  release foi registrado como **somente** `v0.2.0b13 → b1a44b2…`; a segunda
  tentativa passou pelo mesmo guard. Não houve mudança do mecanismo de proteção.
  Notas, recibos, logs, fonte de QA, pacotes e downloads verificados permanecem
  limitados a `.scratch/release-b13-20261111/`. Alterações locais de renderização
  e o trabalho Windows encontrado ao final não foram incluídos nem descartados.
  Os aceites físicos de login/boot e redução de carga abaixo continuam pendentes.

## Sessão básica do Plasma e validação da b13 — 11/11/2026

- Pedido posterior do operador: reduzir a pressão do login, criar a opção
  persistente ligada por padrão, aplicar, fazer commit/PR e publicar prévia.
  **Opções → Sessão básica do Plasma** e a CLI `startup basic-status`,
  `basic-enable --confirmar`, `basic-disable --confirmar` e `basic-reconcile`
  usam a mesma implementação. O início normal da GUI sincroniza a preferência
  no KDE; a preferência de iniciar o próprio Fôlego continua independente.
- A configuração usa `Hidden=true` pelo mecanismo XDG, máscaras de units
  opcionais somente do usuário e `General/loginMode=emptySession` no Plasma.
  Não altera serviços de sistema. O catálogo explícito preserva Plasma,
  autenticação, portais, entrada nativa, PipeWire/WirePlumber, rede, energia,
  Fôlego e seu monitor. Launchers, atualizadores, indexação e monitores auxiliares
  reconhecidos ficam para abertura manual. Serviços mascarados exigem desligar
  a opção antes de uma ativação por unit. Itens sem classificação são preservados.
  Mecanismos oficiais: [XDG Autostart](https://specifications.freedesktop.org/autostart/latest/)
  e [systemctl](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html).
- Recibo privado limitado a 64 KiB, até 64 efeitos, originais com SHA-256,
  modos e links; intenção durável antes do primeiro efeito e revalidação em
  cada escrita. Arquivos alterados externamente bloqueiam restauração.
  Interrupção não permite replay; a consulta confirma o mesmo ID quando todos
  os efeitos são comprovados. Restauração explícita permite recuperar um lote
  parcial conhecido, sem iniciar aplicativos. Preferência em `startup.json`,
  recibo em `state/basic-session.json`; a CLI não revela os originais.
- Aplicado no host: **34 itens**, ID `1ad4de70-c461-46b0-9418-8511914637aa`,
  habilitado/configurado, sem conflito e sem item desconhecido no plano.
  `ksmserverrc` já tinha sessão vazia. Oito units observadas mantiveram os mesmos
  PIDs, estados e contagens de reinício antes/depois, incluindo GUI, entrada,
  agentes e áudio. A saída de áudio física era a padrão, sem depender do sink
  JamesDSP. Não se fechou Steam, agente ou sessão para testar a opção.
  O usuário tem `Linger=yes`: processos já residentes podem atravessar logout;
  configurar o próximo início não encerra esse trabalho. O próximo login/boot
  físico e a redução efetiva de carga conservam aceite próprio pendente.
- Fonte congelada para QA por `git write-tree`/`git archive`, como artefato de
  preparação da release, sem outro checkout, Git ou ambiente instalado nela.
  Os cinco módulos de produção conferem byte a byte com o índice revisado.
  O ajuste de renderização do Codex que já estava local permaneceu fora deste
  incremento e dos pacotes. Os dois perfis oficiais foram executados
  sequencialmente sobre `source/tests`, com `-o pythonpath=` absoluto apontando
  para `source/src`, usando `./dev test-headless` e `./dev test`:
  **1437 passed, 2 skipped** em 47,33 s (`run-3hzli4ve`) e
  **1874 passed, 2 skipped** em 177,66 s (`run-ot6_c_83`). Diff check passou.
  Uma passagem headless anterior passou, mas seu caminho de importação relativo
  não provava isolamento da fonte; o gate acima a substitui, sem somar execuções.
- Foco inicial: 39 testes headless, 53 Qt e, após as regressões adicionais,
  18 casos da nova opção/GUI. Testam originais exatos, links, configurações
  imutáveis, preferência desconhecida, conflito, interrupção, ausência de replay,
  reconciliação, corrupção do backup e extensão do catálogo aplicado.
  QA KDE/Wayland em janela própria de 800 × 565 confirmou checkbox, workers
  reais, persistência, restauração exata e ausência de rolagem horizontal,
  usando somente configurações descartáveis. A primeira tentativa não acertou
  a área clicável do checkbox; o harness passou a clicar no indicador visível.
  A captura final usa a pintura de superfície do produto. Essas provas não são
  login físico nem medição de carga após boot.
- O preflight recusou o limite de 20 workspaces. Seis execuções concluídas
  foram revistas por manifesto, PID ausente e `lsof +D` privilegiado sem
  referências; conteúdos integrais e hashes foram movidos no mesmo Btrfs para
  `.scratch/dev-tests-reviewed/20261111-basic-session/`. Legados e JSONs
  ilegíveis foram preservados. Nenhum limite foi ampliado ou payload apagado.
  QA e preparação em `.scratch/release-b13-20261111/`, janela final em
  `.scratch/basic-session-wayland-20261111-final/`. Antes dos gates havia cerca
  de 8 GiB disponíveis, 63 GiB em disco, PSI baixo e ACPI 49–50 °C; a leitura
  após Qt foi 65 °C. Execução sequencial, sem instalação global ou carga artificial.

## Novos cortes à noite: calor, falha anterior de kernel e mitigação — 11/11/2026

- Pedido do operador: investigar, registrar e atuar após vários reinícios.
  **Causa raiz ainda indeterminada.** A evidência sanitizada está em
  [reset-2026-11-11-noite.json](handoff/validation/reset-2026-11-11-noite.json),
  com sete boots, últimas amostras, extremos da janela recente, SMART e recibo.
  Os horários abaixo são registros retidos, não instantes físicos dos cortes.

  | Boot | Último journal | Última amostra | Observado na amostra |
  | --- | --- | --- | --- |
  | `12743ce8` | 21:20:27 -03 | 21:21:10 -03 | ACPI 97 °C, RAM disponível 7.762.816 KiB, 95%, descarga a 7,652 V, AC ausente |
  | `9360859f` | 21:57:11 -03 | 21:57:19 -03 | ACPI 99 °C, RAM disponível 7.910.272 KiB, 79%, carregando a 8,369 V, AC presente |
  | `17bda0bb` | 21:59:30 -03 | 21:59:46 -03 | ACPI 84 °C, RAM disponível 9.646.288 KiB, 81%, carregando a 8,463 V, AC presente |
  | `dd3dc45b` | 22:05:25 -03 | 22:05:30 -03 | ACPI 87 °C, RAM disponível 9.669.224 KiB, 85%, carregando a 8,482 V, AC presente |

- Esses quatro boots usaram `6.18.49-1-MANJARO` e não preservaram encerramento
  do logind. O boot `12743ce8` teve cerca de 4 h 32 min até a última amostra.
  A janela final de `17bda0bb` chegou a **101 °C às 21:59:30**; os limites
  atuais do sensor são passivo 100 °C e crítico 105 °C. Steam atualizava nos
  três boots curtos e apareceu como maior CPU nas amostras finais. Calor e
  carga são riscos observados; não comprovam desligamento térmico nem culpa
  do aplicativo. PSI de memória em 60 s nas últimas amostras era 0–0,03%.
  Não apareceu panic, OOM ou falha conclusiva de GPU na consulta filtrada
  desses boots. Os cortes com AC presente impedem explicar todos por descarga.
- Há um incidente diferente à tarde: `bda19752`, com kernel
  **`6.1.182-1-rt67-MANJARO`**, registrou `BUG: Bad page cache` e `Bad page state`
  no contexto de `kwin_wayland`, com `still mapped when deleted`, caminho shmem
  e 13.088 mensagens suprimidas no aviso final. Isso é evidência de falha no
  kernel/gerenciamento de páginas; não identifica o responsável nem prova RAM
  defeituosa. O taint `B` admite problema de hardware ou bug do kernel, segundo
  a [documentação oficial](https://docs.kernel.org/admin-guide/tainted-kernels.html).
  Não transportar essa atribuição para os boots posteriores em outro kernel.
  Já `deb94112` registrou desligamento solicitado por `plasma-shutdown`
  às **16:41:01**, separado da sequência sem encerramento preservado.
- Mitigação manual aplicada pelo owner instalado: `powerprofilesctl set power-saver`
  às **22:41:22–23 -03**, de `balanced` para `power-saver`, sem holds presentes.
  Intenção e resultado sincronizados antes/depois, ID
  `4bfcf74a1236494f8de28be096564bb2`, boot `f8a649f9`.
  Leitura posterior confirmou economia; o guarda permanece habilitado, sem
  bloqueio e sem recibo automático aplicado. Reversão manual: `powerprofilesctl
  set balanced`, somente se o perfil ainda for economia e não houver escolha
  posterior do operador. A temperatura já estava perto de 50 °C antes da troca;
  não atribuir a ela uma melhora térmica nem certificar estabilidade prolongada.
- Consulta SMART autenticada: aprovado, alerta crítico 0, erros de mídia 0,
  temperatura 43 °C, `unsafe_shutdowns=2819` e oito entradas acumuladas no log
  de erros. Btrfs continua com corrupção acumulada 6741 e delta observado zero.
  Esses números não certificam integridade completa. `/sys/fs/pstore` e o
  diretório `/var/lib/systemd/pstore` estavam sem entradas;
  não há crash recuperável nesta consulta.
  A primeira consulta SMART expirou em 25 s; a posterior terminou com código 0.
- O SD voltou a estar montado em `/mnt/WindowsSD`, `/dev/mmcblk0p3`, `fuseblk`.
  Saúde do host contou 80 avisos NTFS na janela de dez minutos, com atribuição
  parcial ao único candidato. Não se reparou nem desmontou volume em uso;
  os erros não demonstram a causa dos reinícios. NVMe com 63 GiB livres (94%
  ocupado), RAM disponível cerca de 8,4 GiB, sem troca ativa de swap na janela
  medida, ACPI 49–50 °C e PSI baixo permitiram somente consultas e documentação.
- Verificação no host: CLI oficial `disk health`/`disk timeline`, journal,
  leituras de energia/temperatura, SMART e units. A consulta inicial sem
  barramento foi marcada desconhecida; com runtime/barramento oficiais,
  GUI PID 4312 e entrada PID 4382 estavam ativas, sem reinícios por falha.
  Não houve mudança de código deste lote, teste de estresse, reboot, reparo de
  filesystem ou encerramento de aplicações. Revisar JSON, referências e diff
  é o gate deste incremento documental; não revalidar a implementação anterior
  de renderização por inferência. Seus sete arquivos locais foram preservados.
- Logs brutos privados e manifestos em `.scratch/host-incident-20261111-2236/`
  (cerca de 1 MiB). O JSON versionado preserva a evidência sanitizada fora deste
  disco; os brutos locais não são um backup independente. Próximo passo:
  observar uso natural em economia, obter o relato de apagamento espontâneo
  versus desligamento forçado após travamento e revisar refrigeração/energia e
  captura de crash com os responsáveis pelo hardware/boot. Flags de watchdog/MCE
  e firmware foram preservadas. Este lote não certifica eliminação do defeito.
- Registro `bf47024b4e4ac8a90401eba9b3cc3efadbf7931e` enviado e confirmado
  por `git ls-remote` na branch `codex/web-mcp-session-alert-20261108`;
  [PR #9](https://github.com/Misael-art/Folego/pull/9) reutilizado e aberto.
  Na consulta desse SHA, os dois jobs de contratos CLI passaram e os quatro
  de núcleo/Qt estavam em execução. Revisão de JSON/fontes, referências,
  segredos/tamanho e `git diff --check` passaram localmente. A última consulta
  do host confirmou economia e ACPI 49 °C no mesmo boot. Sem merge ou release.

## Abertura monitorada do Codex Desktop ficou sem janela — 11/11/2026

- Pedido do operador: abrir o Codex Desktop e monitorar. O lançamento normal
  foi solicitado por `gtk-launch codex-desktop` às 09:34, com o arquivo pessoal
  ainda contendo `--disable-gpu`. O launcher confirmou `gpu_enabled=0`, e o
  processo principal 300538 recebeu `--disable-gpu`, `--disable-features=Vulkan`
  e a opção preexistente de composição desativada.
- O aplicativo permaneceu sem janela nas consultas KWin. O log registrou
  `GPU access not allowed` durante consulta de informações da GPU, com rejeição
  de Promise sem tratamento. Essa abertura não certifica a mitigação anterior
  como solução; a causa dos cortes históricos continua indeterminada.
- Coleta própria de **600,47 s**, de 09:34:34 a 09:44:34 -03, com 293 amostras
  duráveis. Boot permaneceu `fbbf00a5-8987-48b6-8845-71e36b560575`, ACPI 53–93 °C,
  RAM disponível mínima 8.058.400 KiB e média do principal em cerca de 97,33%
  de um núcleo. Nenhum evento filtrado foi capturado pelo leitor de kernel.
  A coleta começou antes de lançar o app; não é aceite de uso normal com janela.
  O observador finito terminou e encerrou apenas seu próprio leitor de journal.
- Às 09:40, foi solicitado SIGTERM somente ao principal recém-iniciado, após
  revalidar boot, executável `/opt/codex-desktop/electron`, PID/starttime 482017,
  filhos diretos Electron e obter pidfd. A saída não foi confirmada após 10 s.
  Nenhum SIGKILL foi executado. Foi solicitada confirmação manual específica
  para esse processo, conforme AGENTS.md, e a repetição da abertura está pendente.
  O cgroup é compartilhado com a sessão de terminal; **não parar essa scope**.
  Toda ação futura exige nova revalidação, inclusive se o operador autorizar.
- Consulta GLX separada e somente por filho próprio confirmou Mesa llvmpipe
  26.2.2, `Accelerated: no`, usando `LIBGL_ALWAYS_SOFTWARE=true`,
  `GALLIUM_DRIVER=llvmpipe` e `LP_NUM_THREADS=2`. Isso prepara outra abertura
  pelo launcher, sem editar arquivos da distribuição ou enfraquecer WebGL.
  O teste inicial de GLX faltou Xauthority; a consulta corrigida reutilizou o
  ambiente oficial da sessão, sem copiar credenciais. A nova abertura ainda não
  foi executada; não somar sua duração eventual à tentativa sem janela.
- Evidência privada em `.scratch/codex-desktop-monitor-20261111-0933/`:
  manifestos, métricas, resumo, trecho do log, flags e recibo de SIGTERM.
  Somente documentação foi alterada; diff e coerência revisados. A captura
  pelo backend Computer Use falhou neste KDE; a ausência de janela foi conferida
  diretamente pela listagem KWin, sem alegar imagem do compositor.

## Prévia 0.2.0b12 publicada — 11/11/2026

- [Release pública v0.2.0b12](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b12),
  publicada às **09:19:30 -03**, ID `441651225`, como prévia. Pedido do operador
  atendido sem merge do PR #9. Fonte imutável
  `0c46524d78157744ad71bd45212a5bcccb5d3cc2`; tag anotada
  `ddd25c81cfe0135f05fd8a16e8091cb1f4d8f9f9`. Tag e commit foram conferidos no
  remoto; o registro central vincula exclusivamente esta tag a este commit.
- Os seis jobs de produto do commit passaram. Os três jobs da tag passaram no
  run `43018853891`. A candidata local também passou em `./dev check`, com
  **1421 passed, 2 skipped** headless e **1856 passed, 2 skipped** Qt, conforme
  os recibos abaixo. A evidência Wayland pertence ao incremento anterior, cujo
  código de interface corresponde aos módulos empacotados.
- Pacotes construídos com uv gerenciado, cache local, backend fixado e Python
  3.14.7, por `uv build --offline --python .dev/venv-headless/bin/python` com
  saída no staging da release. Fonte completa por `git archive` do commit
  acima, com wrapper e lockfile. A verificação comparou os **1016 arquivos
  rastreados** da fonte completa e os **170 módulos** de wheel/sdist aos blobs
  do Git; inventários extras ficaram limitados aos metadados esperados.
- O wheel foi instalado sem dependências em `.dev/venv-release-b12`, com HOME/XDG
  e temporários privados, sem Qt e sem importar o checkout. Confirmou versão,
  classificação de reboot, fsync de cada amostra e orientação CLI sem efeito.
  Ambientes editáveis GUI/headless também informam `0.2.0b12`. A GUI residente
  segue ativa no PID 173119 e o monitor no PID 4150, ambos com `NRestarts=0`;
  este lote de release não reiniciou esses processos.
- Os quatro assets foram conferidos no rascunho por metadados e, após publicar,
  baixados pelos links públicos sem autenticação. Tamanhos e SHA-256 coincidem:

  | Asset | Bytes | SHA-256 |
  | --- | ---: | --- |
  | `Folego-0.2.0b12-source.tar.gz` | 22255579 | `2171fccb81050c68e24676791bab9b5c9062a2c70853a89d310bad011b0844ea` |
  | `folego-0.2.0b12-py3-none-any.whl` | 560334 | `c981deb9388bae465db3a20f7fe1735684ea9a5d5479776fc384cf62296c8a00` |
  | `folego-0.2.0b12.tar.gz` | 785053 | `18e90deb6a5414dfff21fe2f3e42ab508d0c8d0e7d749e9dc0c5fa6c5bd1801f` |
  | `SHA256SUMS` | 284 | `b878a5d2b98152e6dce31fc920f46036d2c31fd33b0f18359ec3c6670c1c278b` |

- Notas, verificadores, metadados, logs de QA referenciados e cópias públicas
  conferidas em `.scratch/release-b12-20261111/`. A consulta REST por tag enquanto
  a release ainda era rascunho retornou 404; foi preservada e a leitura autenticada
  pela lista de releases confirmou o rascunho. Publicação e downloads passaram.
- A entrega melhora durabilidade e diagnóstico; a causa dos cortes, estabilidade
  prolongada e aceites físicos após nova falha natural permanecem abertos.

## Candidata da prévia 0.2.0b12 — 11/11/2026

- Pedido explícito do operador: fazer release do incremento de histórico e
  diagnóstico. Mantida a série de prévias; sem merge do PR #9. A versão em
  `pyproject.toml` e `uv.lock` passou para `0.2.0b12`, e o README aponta para a
  nova tag. Nenhuma dependência ou contrato de automação foi ampliado.
- A base `6565cbf247f90519b646c734ab5c13c5903e0578` tinha os seis jobs de produto
  aprovados no GitHub antes da preparação. O código inclui fsync em cada amostra,
  reconhecimento dos pedidos do logind e tratamento conservador de journal
  desconhecido. A causa dos cortes permanece sem confirmação.
- A nova execução local da candidata usa Python 3.14.7 e os perfis separados do
  wrapper. Para respeitar o limite de QA, duas execuções próprias concluídas,
  `run-j0esypl3` e `run-refa6np2`, foram preservadas integralmente com manifestos,
  PIDs ausentes e hashes em `.scratch/dev-tests-reviewed/20261111-release-b12/`.
  A evidência Wayland do incremento está em `.scratch/reboot-diagnosis-20261111/`.
- Artefatos, notas e verificadores específicos desta entrega ficam em
  `.scratch/release-b12-20261111/`. A publicação exige fonte completa, wheel,
  sdist, `SHA256SUMS`, correspondência com o commit, smoke isolado e gates do SHA.
- `./dev check` da candidata passou sequencialmente: **1421 passed, 2 skipped**
  headless em `run-3fdlgnd6` (53,09 s), **1856 passed, 2 skipped** Qt em
  `run-ygqbc67g` (189,88 s), Python 3.14.7, HOME/XDG/TMPDIR privados e diff check
  aprovado. Nenhum limite foi ampliado e nenhuma instalação privilegiada foi feita.

## Diagnóstico distingue pedido de reinício e encerramento desconhecido — 11/11/2026

- Continuidade do pedido de melhoria após os cortes. A sincronização de cada
  amostra já estava aplicada no incremento anterior. Foi reproduzida uma falha
  distinta no dossiê: o filtro reconhecia apenas `System is powering down.`,
  deixando `System is rebooting.` inconclusivo. Além disso, todas as consultas
  com erro ainda podiam produzir o texto “desligamento registrado”.
- A mesma consulta limitada por boot agora reconhece os pedidos de desligamento,
  reinício, parada, kexec e reinício do espaço de usuário do logind. O JSON mantém
  `end=shutdown_recorded` e acrescenta `end_kind` e `end_source`. CLI e GUI usam
  a mesma tradução e sempre ressalvam “conclusão não comprovada”. A mensagem
  inteira precisa corresponder; frase contida em outra saída vira desconhecida.
  Sem registro consultável, o resumo mantém causa desconhecida. Os limites de
  quatro boots, uma entrada por consulta e orçamento global de 8 s permanecem.
- Oito verificações falharam contra a base em `run-j0esypl3`; os 28 casos focados
  de observador, CLI e interface passaram em `run-refa6np2`. As duas execuções
  encerradas próprias `run-vdj8cy7z` e `run-c50q5tqk` foram preservadas integralmente,
  com manifestos/PIDs ausentes e hashes, em
  `.scratch/dev-tests-reviewed/20261111-reboot-diagnosis/`. Nenhum limite ampliado
  ou conteúdo de fixture adotado como dado do produto.
- O ensaio próprio KDE/Wayland consultou somente o journal real dos boots
  históricos `f226e77c` e `c43ce589` e reconheceu o reboot das 05:41 como `reboot`.
  Janela Qt própria de 800 × 650, painel desabilitado para interação, confirmou
  mensagem completa e rolagem horizontal zerada. Captura de cliente, recibo e
  roteiro em `.scratch/reboot-diagnosis-20261111/`. Isso valida apresentação e
  leitura histórica; não certifica compositor, estabilidade prolongada ou fim
  físico daquele boot. Nenhuma ação de reinício ou recuperação foi executada.
- A CLI oficial `./dev run disk health --json` consultou o boot atual em 1107 ms
  e preservou os três cortes recentes como inconclusivos, com causa desconhecida.
  O relatório privado está no mesmo destino. A causa dos resets e o aceite da
  mitigação gráfica aplicada anteriormente continuam pendentes de uso natural.
- `./dev check` passou sequencialmente com Python 3.14.7 e HOME/XDG/TMPDIR
  privados: headless **1421 passed, 2 skipped** em `run-8p8sn7jj` (43,92 s)
  e Qt **1856 passed, 2 skipped** em `run-1h961wbi` (190,06 s). Diff check verde.
  Na revisão final, somente o rótulo textual de halt passou de “parada” para
  “encerramento”, conferido no formatador headless para manter a concordância.
- `./dev setup` confirmou o ambiente oficial após os gates. A unit GUI foi
  revalidada no boot atual, com apenas o PID principal 113008 no cgroup, e
  recarregada. Novo PID 173119, estado ativo e `NRestarts=0`. O monitor de entrada
  segue independente; nenhuma sessão do desktop foi reiniciada. A base remota
  anterior `6b050e3` foi conferida antes da publicação deste incremento.
- Código `4cb6cac80688d1765c717b78be5855a5ae11ca02` enviado e confirmado no
  remoto da continuidade do [PR #9](https://github.com/Misael-art/Folego/pull/9).
  Na primeira consulta desse SHA, um job CLI estava aprovado e cinco jobs ainda
  em execução; gates locais aprovados conforme acima. A amostra de 09:01:35
  confirmou fontes válidas e ACPI 49 °C após carregar a melhoria.

## Cortes após abertura do Codex e durabilidade do histórico — 11/11/2026

- Pedido atual: investigar e resolver os novos reinícios. Os boots abaixo
  terminaram sem solicitação logind nem encerramento organizado preservados.
  Os horários são os últimos registros disponíveis, não o instante físico do corte.

  | Boot | Último journal | Última amostra Fôlego | Estado observado na amostra |
  | --- | --- | --- | --- |
  | `c43ce589` | 07:52:26 -03 | 07:52:20 -03 | 62 °C, RAM disponível 7.394.656 KiB, swap usada 202.732 KiB, 53%, carregando a 8,124 V, AC presente |
  | `12ba3f73` | 08:03:42 -03 | 08:02:58 -03 | 50 °C, RAM disponível 9.941.828 KiB, sem swap usada, 62%, carregando a 8,273 V, AC presente |
  | `fbb3ad10` | 08:11:53 -03 | 08:11:17 -03 | 48 °C, RAM disponível 9.975.588 KiB, sem swap usada, 63%, descarregando a 7,633 V, AC ausente |

- PSI de memória/I/O em 10 s estava zerado nas três últimas amostras, com
  fontes válidas. Os dois boots curtos registraram abertura do Codex Desktop
  às 08:03:17 e 08:11:49. Essa associação temporal orienta a investigação,
  mas não comprova defeito gráfico. Sem panic, OOM ou thermal trip preservados
  na janela final consultada; transientes entre leituras continuam desconhecidos.
  Os cortes com AC e em descarga impedem atribuir todos à bateria pelo percentual.
- Consulta privilegiada somente de saúde: NVMe SMART aprovado, alerta 0,
  erros de mídia 0, unsafe shutdowns acumulados 2796, temperatura 46 °C.
  Btrfs segue em corrupção acumulada 6741, com escrita/leitura/flush/geração
  zerados e sem delta observado. Pstore vazio, sem registro de crash recuperável.
  Isso não certifica integridade integral nem exclui falha transitória de energia.
- O launcher comunitário `/opt/codex-desktop/start.sh` lê a configuração oficial
  desse pacote em `~/.config/codex-desktop/electron-flags.conf`. Foi acrescentado
  somente `--disable-gpu`, com cópia prévia privada. O comando do launcher
  `--diagnose-scaling` confirmou GPU e Vulkan desativados para a próxima abertura.
  Não foi reaberto o app para provocar outro corte; o aceite de uso permanece
  pendente. Reversão: remover a linha ativa `--disable-gpu` desse arquivo.
- Lacuna reproduzida no Fôlego: em baixa pressão, fsync ocorria somente a cada
  quatro gravações normais. Uma amostra podia ser exibida como gravada sem
  sincronização por aproximadamente um minuto. Agora cada gravação solicita
  fsync antes do sucesso; falha dessa barreira chega à qualidade da fonte na
  CLI/GUI. Cadência, limites e tratamento imediato de eventos foram preservados.
  A mudança reduz perda de evidência; não é reparo comprovado da causa dos cortes
  e não certifica o comportamento físico do armazenamento durante falta de energia.
- Os dois testes novos falharam contra a implementação anterior em
  `run-vdj8cy7z`; com a correção, os 12 testes focados passaram em `run-c50q5tqk`.
  `./dev check` passou sequencialmente com Python 3.14.7 e HOME/XDG/TMPDIR
  privados: headless **1414 passed, 2 skipped** em `run-tn1ezrd1` (58,07 s)
  e Qt **1848 passed, 2 skipped** em `run-24cyenvw` (151,29 s). Diff check verde.
  O preflight inicial foi recusado por 20 diretórios QA. Seis execuções antigas
  concluídas foram revisadas por manifesto, PID ausente e `lsof +D` privilegiado
  sem referências nos destinos Btrfs. Avisos lsof eram de FUSE alheio a essas
  árvores. Conteúdo integral e hashes dos recibos foram preservados em
  `.scratch/dev-tests-reviewed/20261111-reset-durability/`; nenhum payload removido.
- Após os gates, `./dev setup` confirmou o ambiente editable oficial. A GUI
  `app-folego@autostart.service` foi revalidada no boot e com cgroup contendo
  somente seu principal PID 4073, e recarregada para usar o novo gravador.
  PID posterior 113008, unit ativa e `NRestarts=0`; amostras de 08:44:40 e
  08:44:55 têm fontes válidas, leitura de 120/117 ms e temperatura de 52/51 °C.
  O monitor de entrada não foi reiniciado. Isso comprova coleta viva; não prova
  durabilidade numa falha física nem estabilidade por horas.
- O fetch encontrou uma referência interna de captura Codex vazia, com mtime
  de 09/11: `refs/codex/turn-diffs/captures/1794243476193/18227c2d-7ec3-4d08-b16e-7ef00cb8217d/base`.
  Não havia SHA ou reflog recuperável nessa referência. O arquivo vazio foi
  preservado no destino privado de evidências e retirado do namespace de refs,
  sem alterar branches, objetos ou checkout. `git fsck --full --no-reflogs
  --no-dangling` passou após a correção. Sua data não permite atribuí-la aos
  cortes desta manhã. Os recibos antes/depois foram preservados.
- Incidente causado pelo agente durante esta investigação: às 08:26:55, a
  leitura indevida de `amdgpu_gpu_recover` acionou um reset da GPU. O kernel
  registrou recuperação bem-sucedida e o host manteve o boot `fbbf00a5`.
  Esse evento foi comunicado ao usuário e está excluído da atribuição dos
  cortes anteriores. Não se certificou a preservação de trabalhos em GPU.
  Debugfs possui arquivos com efeitos ao ler, conforme a
  [documentação do kernel](https://docs.kernel.org/gpu/amdgpu/debugfs.html#amdgpu-gpu-recover).
- Evidências privadas, logs limitados, amostras dos três boots e cópia da
  configuração anterior: `.scratch/host-incident-20261111-0812/`. Acompanhamento:
  uso natural com a mitigação gráfica, esclarecer se houve reset espontâneo ou
  desligamento manual após travamento e correlacionar próximo evento com energia,
  GPU/kernel. Revisão de firmware/boot e manutenção física exigem diagnóstico
  próprio; não se provocou reboot, descarga, carga térmica ou enchimento de disco.
- Incremento `188bae0e114fd66b3ef9d7b6e9c9e1bda5b131e4` enviado para
  `codex/web-mcp-session-alert-20261108` e confirmado por `git ls-remote`.
  [PR #9](https://github.com/Misael-art/Folego/pull/9) reutilizado. Na primeira
  consulta desse SHA, os seis jobs de CI estavam em fila/em execução; nenhum
  resultado pendente foi promovido a aprovado. Os gates locais acima passaram.
  A última amostra conferida às 08:46:20 tem fontes válidas, ACPI 49 °C e RAM
  disponível 8.833.060 KiB, no mesmo boot. A causa final e o aceite da mitigação
  continuam abertos, sem afirmar eliminação do defeito físico.

## Memória compartilhada do host e base funcional — 11/11/2026

- A pedido do operador, os aprendizados de comportamento, resets, energia,
  microfone, concorrência de cargas, serviços e recuperação foram consolidados
  em duas páginas no AI Memory compartilhado `default/_global`.
  `procedures/host-jupiter-base-minima-e-diagnostico.md` fica fixada e reúne
  a base funcional por capacidade. `gotchas/host-jupiter-incidentes-e-recuperacoes.md`
  reúne cronologia, evidências, correções, SHAs e limites. Leitura integral
  posterior confirmou persistência. Uma busca no escopo PhaseZero encontrou
  ambas pelo contexto compartilhado.
- O guia versionado registra hardware/armazenamento, núcleo e sessão, energia,
  rede, áudio físico e filtros, acessibilidade, portais e serviços sob demanda.
  O inventário foi conferido com units reais do sistema e usuário, dependências
  do target, políticas, diagnóstico de microfone e documentação primária.
  [BASE-DO-HOST.md](BASE-DO-HOST.md).
- A omissão da dependência de energia no target Vibe Code é comprovada e possui
  vínculo corretivo instalado no host. O gerador PhaseZero `linux/boot/vibe-code.sh`
  ainda precisa incorporar essa dependência para novas instalações. A causa
  exata da enumeração incompleta e a atribuição dos cortes físicos continuam
  abertas. Um próximo boot natural no Vibe Code mantém seu aceite próprio.
- Este incremento é documental. A revisão conferiu referências e coerência,
  com `git diff --check`, além de leitura e busca das páginas persistidas.

## Revisão da autorrecuperação e instalação da prévia 0.2.0b11 — 11/11/2026

- A varredura percorreu diagnóstico, diário, escopo de efeitos, políticas,
  monitor, GUI/CLI, perfis de desktop e energia. A matriz de lacunas e correções
  está em [ROADMAP-RESILIENCIA-HOST.md](ROADMAP-RESILIENCIA-HOST.md).
  A enumeração incompleta do microfone recebe diagnóstico próprio e recuperação
  WirePlumber pelo coordenador, com revalidação e preferência comprovada.
  A automação exige referência saudável e opt-in separado. As configurações
  migradas começam com esse novo opt-in desligado.
- Pendências protegem os recursos efetivamente envolvidos. Delegação de entrada
  cobre as entradas do protocolo. Troca de perfil de microfone e reenumeração
  cobrem captura e saída de áudio. Escopo legado incompleto protege todas as
  capacidades. O ID antigo `58176bdf86c94e759e43f661630c5ce8` segue incerto e
  protege entrada. O diagnóstico pós-instalação confirmou áudio/microfone fora
  desse escopo e disponíveis para recuperação independente.
- Fonte virtual isolada perde a possibilidade de certificar sucesso. O resultado
  verifica perfil, fonte física e ligações AEC/BigLinux. Duas amostras distintas
  e recentes são exigidas para automação. Boot, domínio do relógio e lacunas
  reiniciam a confirmação. Orçamento futuro é preservado. A GUI permite escolher
  cada operação pendente, consultar recuperação de perfil e rearmar sua guarda
  após estado saudável. Atualizar configuração preserva o ID do reparo anterior.
- Energia grava orçamento horário e intenção própria da devolução do perfil,
  com ID vinculado ao recibo anterior e trava entre instâncias. Interrupção sem
  confirmação ou boot divergente preserva desconhecido. Escolhas manuais do
  perfil seguem a reconciliação existente. Tentativas de versões anteriores eram
  voláteis e sua contagem histórica não pode ser reconstruída.
- `./dev check` final passou sequencialmente, Python 3.14.7 e HOME/XDG/TMPDIR
  privados. Headless **1412 passed, 2 skipped** em `run-z1mja7qi` e Qt
  **1846 passed, 2 skipped** em `run-ixlh8o8t`. `git diff --check` passou.
  Foco anterior de 159 casos em `run-u4rpvs6f`. Esse foco e as tentativas
  encerradas anteriores estão em `.scratch/dev-tests-reviewed/20261111-recovery-audit/`.
  O primeiro Qt completo teve uma falha de geometria da mini durante animação
  em `run-kq4s4e8u`. O ajuste inicial do teste tentou acessar a animação antes
  de sua criação diferida e falhou em `run-0zoxjymt`. O teste final aguarda a
  criação e dirige a animação ao último quadro, preservando as asserções.
- `tools/verify_accessibility_wayland.py` exercitou uma janela própria de
  800 × 565 no KDE/Wayland, com eventos Qt sintéticos, políticas e efeitos
  descartáveis. Conferiu botão independente de microfone, IDs de entrada
  preservados, opção persistente, seletor e rearme. Rolagem horizontal zerada.
  Captura de cliente e recibo em `.scratch/accessibility-wayland-b11-painted-20261111/`.
  A prova cobre apresentação e encaminhamento com backend simulado.
- Após os gates, `./dev setup` confirmou a versão instalada. Cada unit foi
  revalidada com apenas seu processo principal antes do carregamento. GUI
  `app-folego@autostart.service` PID 303337 e monitor
  `folego-accessibility.service` PID 303328 ficaram ativos, com `NRestarts=0`.
  O opt-in foi habilitado pelo comando oficial neste host, conforme o pedido.
  O diagnóstico posterior confirmou monitor recente, referência saudável,
  perfil `HiFi (Mic, Speaker)`, cadeia física saudável e guarda de energia
  habilitada em `balanced`, sem bloqueio. WirePlumber segue no PID 84948 da
  recuperação inicial. Recibos privados e configuração anterior em
  `.scratch/host-install-b11-20261111/`.
- Código `c4641e56c4bd9e5940993b55ab911f2161b00690` enviado e confirmado
  na continuidade do PR #9, com os seis checks aprovados. A tag anotada
  `v0.2.0b11`, objeto `1421fc435360498e976b1a9c687278f99cc45e14`, aponta
  para esse código. Os três jobs da tag passaram no run `43001052263`.
  O registro central vincula explicitamente essa tag ao commit autorizado.
  [PR #9](https://github.com/Misael-art/Folego/pull/9).
- A prévia foi publicada em 11/11 às 07:10 -03 com fonte completa, sdist,
  wheel e `SHA256SUMS`. Os quatro tamanhos e digests SHA-256 públicos foram
  conferidos. A fonte completa contém 1015 arquivos rastreados. Os 170 módulos
  do wheel e do sdist correspondem byte a byte à fonte commitada. O wheel
  passou em ambiente isolado sem Qt, incluindo persistência da nova opção.
  Recibos e artefatos em `.scratch/release-b11-20261111/`.
  [Prévia v0.2.0b11](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b11).
- Aceites físicos de falha natural e recuperação automática, cold boot,
  suspend/resume e uso prolongado permanecem pendentes. A voz foi confirmada
  pelo usuário na recuperação inicial. O diagnóstico da causa exata da
  enumeração incompleta e dos cortes físicos do host continua aberto.

## Microfone recuperado por nova enumeração às 06:02 — 11/11/2026

- Após o boot `c43ce589`, a placa acp5x estava em `off`. O WirePlumber
  apresentava somente `off`, `pro-audio` e `HiFi (Headphones, Mic)` indisponível.
  O ALSA/UCM reconhecia Speaker e Mic, e a preferência persistida era
  `HiFi (Mic, Speaker)`, ausente da enumeração PipeWire. A fonte virtual
  `mic-biglinux` existia, mas o AEC registrava ausência de fonte física.
  `Int Mic` e `DMIC Enable` estavam desligados.
- Recuperação manual solicitada pelo usuário. Após cópias do estado e intenção
  em `.scratch/microphone-recovery-20261111/`, foi revalidada a unit
  `wireplumber.service` com seu único processo, PID 2117, e executado
  `systemctl --user restart wireplumber.service` às 06:02:53 -03.
  O novo gerenciador, PID 84948, enumerou todos os perfis e restaurou a
  preferência `HiFi (Mic, Speaker)`. PipeWire, filtro e Pulse mantiveram os
  PIDs 2111, 2190 e 3720, iniciados às 05:42.
- Verificação confirmou fonte física HiFi, controles `Int Mic` e `DMIC Enable`
  ligados, cadeia físico → echo-cancel → mic-biglinux, fonte padrão `mic-biglinux`
  a 94% e ambas as entradas com `mute=false`. O usuário confirmou voz funcionando.
  A preferência correta permanece no estado do WirePlumber. Consultas nativas,
  journal, grafo e teste físico validaram a recuperação, com diff documental revisado.
- O journal mostra WirePlumber do usuário e do greeter enumerando ALSA durante
  o login. A causa exata da enumeração incompleta permanece indeterminada.
  O perfil correto indisponível explica a guarda do Fôlego permanecer desconhecida.

## Reinício solicitado pelo KDE às 05:41 — 11/11/2026

- O boot `f226e77c-d92b-441a-b43c-da02cacd2942` registrou às 05:41:40 -03
  `reboot requested from client PID 103190 ('plasma-shutdown')`, via logind,
  após iniciar a unit D-Bus `org.kde.Shutdown`. Os serviços encerraram e os
  volumes foram desmontados até 05:41:43. O novo boot,
  `c43ce589-1ca6-4f01-b1d5-5f676635a9bb`, começou a registrar às 05:42:08.
  O solicitante identificado foi o componente do KDE. A origem do acionamento
  dentro da sessão permanece indeterminada.
- Última amostra Fôlego às 05:41:27: bateria 89%, descarregando a 7,764 V e
  1,111 A, ACPI 48 °C, RAM disponível 8.140.256 KiB, swap usada 16 KiB e
  PSI de memória/I/O em 10 s zerado, com fontes válidas. O journal do boot
  consultado não registrou panic, OOM ou falha térmica antecedendo a solicitação.
- O boot atual usa o Desktop padrão, com `graphical.target` ativo e Vibe Code
  inativo. O gerenciador BigLinux iniciou automaticamente às 05:42:11,
  manteve perfil `balanced` e AMD P-State `active`; a unit residente do Fôlego
  ficou ativa, PID 3900, sem reinício por falha. Isso confirma a energia no
  Desktop padrão. A dependência específica do Vibe Code aguarda um boot desse modo.
- Investigação somente leitura, com `journalctl`, `last`, histórico do Fôlego,
  `powerprofilesctl` e consultas das units. A documentação foi revisada com
  `git diff --check`. O SHA anterior `13eb15f` tinha seis checks aprovados.

## Energia disponível no Vibe Code e perfil equilibrado — 11/11/2026

- O target `phasezero-vibe-code.target` iniciava `multi-user.target` e SDDM.
  Os serviços de energia do BigLinux estavam habilitados em `graphical.target`,
  que ficava inativo nesse modo. O mask da unit genérica existe desde a imagem
  do sistema, e o owner instalado é `power-profiles-daemon-biglinux.service`.
- Após o pedido de melhorar as configurações, o inicializador oficial do BigLinux
  foi executado com intenção e cópias prévias. Ele mudou AMD P-State de `guided`
  para `active`, com driver real `amd-pstate-epp`. O perfil-base foi salvo como
  `balanced` antes da inicialização e confirmado por `powerprofilesctl get`.
  `systemctl add-wants phasezero-vibe-code.target power-profiles-daemon-biglinux.service`
  criou a dependência para as próximas entradas naturais nesse modo.
- Às 05:35 -03, o owner estava `active/exited`, o daemon instalado
  `power-profiles-daemon-biglinux-start.service` estava `active/running`, ambos
  com `ExecMainStatus=0`. A listagem confirmou `CpuDriver=amd_pstate` nos três
  perfis. A leitura da CPU mostrou governor `powersave` e preferência
  `balance_power`, com perfil `balanced` confirmado em leituras sucessivas.
- `./dev run disk health --json` confirmou `power_guard.enabled=true`,
  `blocked=false`, perfil `balanced` e mensagem **Ativo. Perfil atual: equilibrado.**
  A guarda continua configurada para equilibrado em atenção e economia em crítica.
  A validação foi funcional no host, com consultas, journal e verificação das units.
  `systemd-analyze verify` retornou 0, com avisos de acesso a diretórios e à unit
  SteamZero protegida. O próximo boot natural ainda precisa confirmar a dependência.
- Evidência e cópias em `.scratch/host-power-config-20261111/`, incluindo
  `state.ini.before`, `starter.service.before`, intenção e resultado confirmado.
  A reversão exige remover somente o link criado em
  `/etc/systemd/system/phasezero-vibe-code.target.wants/`, parar os dois serviços
  de energia ativados neste lote, restaurar as cópias e o modo `guided`, e
  reconsultar o estado. As receitas e valores anteriores ficam nesta passagem.
- O monitor está preservado em `2887457`, com passagem em `0b9da58`, ambos
  confirmados no GitHub com os seis checks aprovados. Este lote ajusta o host e
  a documentação. A captura de panic continua pendente de uma revisão própria
  de boot pelo PhaseZero, com backend e recuperação verificados. O diagnóstico
  atual mostra `pstore` sem backend e detectores de travamento desabilitados.

## Monitor de alimentação e proteção indisponível — 10/11/2026

- A coleta existente alimenta o estado permanente na Central e em **Disco ›
  Saúde do host › Alimentação e proteção**, com energia externa, percentual,
  tensão, corrente e proteção de perfil. A bandeja avisa uma desconexão observada,
  descarga na presença de energia externa em duas leituras consecutivas e falha
  ou pausa da proteção. Cada tipo tem intervalo mínimo de 5 min. Dados antigos,
  lacunas de coleta e fontes desconhecidas interrompem a comprovação de transições.
- O worker reconsulta o guarda a cada 60 s. Falha do daemon preserva o opt-out
  persistido e aparece fora de Opções. A consulta periódica preserva escolhas
  manuais na fila; restaurar o perfil exige alimentação externa confirmada.
  `disk health [--json]` apresenta alimentação e proteção por consulta sem
  reconciliar/escrever recibos; `disk guide power` oferece orientação manual.
- Código `2887457f30f498a330ac7b67b4b5e78d2e2b8eb4` enviado e confirmado
  na branch do [PR #9](https://github.com/Misael-art/Folego/pull/9). Os seis checks
  do código passaram no GitHub. Gate local com Python 3.14.7 e HOME/XDG/TMPDIR
  privados: foco de 47 testes em `run-gpfiu72c`; headless completo **1383 passed,
  2 skipped** em `run-tn0up2fw`; Qt completo **1813 passed, 2 skipped** em
  `.scratch/dev-tests/run-as8odgya`. `git diff --check` passou.
- A primeira execução Qt, `run-0_4x0js8`, terminou com 1812 aprovados, 2 skips e
  uma falha em `test_ui_history::test_slow_history_never_runs_on_gui_thread_or_builds_a_queue`
  (1 disparo do timer em vez dos 3 exigidos em 150 ms). O reteste focado passou
  6 casos em `run-wbha3m32`, e a nova suíte Qt passou integralmente com o mesmo
  código e as mesmas asserções. Os dois primeiros runs citados e a tentativa Qt
  falha foram preservados em `.scratch/dev-tests-reviewed/20261110-power-monitor/`.
- `tools/verify_host_guard_wayland.py` abriu uma janela própria de 800 × 593,
  sem rolagem horizontal, com dados sintéticos e backend de energia descartável.
  O ensaio conferiu dois payloads de notificação, com captura de cliente e
  recibo em `.scratch/power-monitor-wayland-20261110.mIWOrM/`.
  Essa prova cobre layout e encaminhamento; leitura física dos pop-ups e corte
  real de energia continuam pendentes.
- CLI real confirmou energia externa conectada, carga a 63%, 8,43 V, 2,15 A e
  proteção habilitada porém indisponível pelo daemon. Após validar que a unit
  continha apenas seu processo principal, o serviço existente foi recarregado
  às 23:16:43 -03. Ficou `active/running`, PID 154344, `ExecMainStatus=0`,
  `NRestarts=0`, com novas amostras. A causa física dos resets continua aberta.
  Próximo passo é observar a alimentação no uso normal e revisar o serviço de
  perfis pelo seu responsável, preservando os registros dos próximos episódios.

## Resets e limites por modelo nas contas — 10/11/2026

- Relatório em [DIAGNOSTICO-RESETS-CONTAS-2026-11-10.md](DIAGNOSTICO-RESETS-CONTAS-2026-11-10.md).
  O reset gratuito do Claude visto no Desktop não vem em `oauth/usage`
  (leitura de 10/11) nem em endpoint do cliente instalado. Não ler a sessão
  web do Desktop para obtê-lo.
- O coletor Claude cria janelas para `limits[].weekly_scoped`
  (`Semana Fable`). `reset_notes` guarda um lembrete pessoal por conta, pela
  GUI (**Lembrete de reset…**) ou `ai reset-note`. `AlertTracker.reset_changes`
  avisa reset novo e últimas 24 h de validade, com pop-up e som `reset`.
- Headless focado 86 aprovados (`run-c7qf0ch2`), Qt focado 198
  (`run-ox_y14ut`) e 8 (`run-72t15vp5`). `ai status` real mostrou a janela
  Fable e o lembrete da conta Claude principal, válido até 17/11 04:59.
  Quatro runs antigos concluídos foram movidos, sem apagar, para
  `.scratch/dev-tests-reviewed/20261110-reset-signals/`.
- Código `142d139c593bb7055acfb9392c203a9ef009b855` no PR #9, SHA conferido no
  remoto. Suítes completas do CI ainda não consultadas para esse SHA. O
  `git fetch` local falha por uma ref `refs/codex/turn-diffs/...` sem objeto,
  anterior a este lote; `ls-remote` e `push` funcionam.
- Segundo lote: estimativa local de ritmo (`pace_forecast`), som ao resgatar
  no meio da janela, leitura de `spend` e lembrete de limite do Codex Web
  (`ai limit-note`). Catálogo de prompts com 16 modelos: `evolve` e
  `close-gaps` em Desenvolvimento, `optimize` em Desempenho; o contexto comum
  trata texto de arquivos e ferramentas como dado, e `implant` condiciona
  push/PR à autorização do projeto. Headless focado 127 (`run-f_jga585`), Qt
  focado em `run-ejddu5sj`. Host reiniciou sozinho às 09:20 durante o lote,
  sem perda de edições; mais quatro runs antigos foram para o mesmo arquivo.
- Pendente: pop-up, som e diálogo no KDE/Wayland real, na próxima abertura
  segura da GUI residente. Abertos no relatório: fonte do provedor para
  reset do Claude, ritmo e limite Web; `limit`/`balance` de `spend`.

## Evidência de queda de tensão e carga do Codex Web — 09/11/2026

- A linha do tempo grava e sincroniza o primeiro valor crítico em descarga e
  cada mudança confirmada de alimentação externa assim que a coleta os entrega.
  Cada evento guarda a tensão, a referência de projeto e a qualidade da fonte.
  Uma leitura desconhecida não encerra o episódio. A atenção mantém o episódio
  aberto e uma recuperação confirmada permite registrar a próxima queda.
- O caso normal mantém o intervalo de 15 s e os limites existentes de
  armazenamento. O worker de recursos é o mesmo. O `disk timeline` identifica
  os eventos e o resumo de incidentes inclui o último evento na janela lida.
  A coleta por amostras ainda pode perder transições breves, principalmente
  quando a leitura de recursos demora sob contenção.
- Na observação local somente leitura, um renderizador Codex Web liderou seis
  de oito janelas curtas e chegou a 151,5% de um núcleo. O cgroup do launcher
  chegou a 159%. Houve concorrência com Codex Desktop e Plasma. As métricas
  de processo não identificam a operação que desencadeou o consumo.
- Código `1458507e76d2f08155bf49f05d6d6a2329c760d6` no PR #9. Com Python
  3.14.7 e HOME/XDG privados, `./dev test-headless tests/test_host_timeline.py
  tests/test_host_guard.py tests/test_battery.py tests/test_cli_disk.py` teve
  **71 passed** em `run-q1db2hcp`. A contenção local foi acompanhada por
  amostragem breve; os gates amplos rodam no GitHub. A GUI residente ainda
  compartilha a unit com o Claude Desktop e precisa de uma próxima abertura
  segura para carregar a alteração.

## Prévia 0.2.0b10 · mini horizontal e modo de abertura — 09/11/2026

- A mini recolhida fica em 46 px. A área **···** revela **Menu**, **D**,
  **Copiar**, **Colar** e **Prompts** em uma fileira curta. O worker existente
  confere a posição ao abrir a gaveta e corrige somente a janela do widget
  quando a área útil exige. A Central mostra os botões **Widget flutuante**
  e **Mini horizontal**. **Opções → Modo de abertura** usa QSettings e vale
  para a próxima abertura, com a Central como padrão.
- O ensaio próprio KWin/Wayland de 948 × 593 verificou os seis modos de
  abertura e o retorno à mini, o recolhimento e o comando de desktop com duas
  janelas descartáveis. Na borda, a mini passou de 416 × 46 para 416 × 74
  e deslocou 28 px para manter os atalhos dentro da área útil. Capturas e
  recibo em `.scratch/mini-startup-wayland-20261109.MoTmJa/`. Os acionamentos
  foram sintéticos. O fluxo de entrada física segue pendente.
- Python 3.14.7 e HOME/XDG privados. O foco final teve **13 passed** em
  `run-zndpiluc`. A suíte Qt local anterior registrou 1791 aprovados, 2 skips
  e duas falhas por observar a animação antes do último quadro. O teste de
  geometria passou a dirigir as animações ao fim, preservando as asserções.
  Log anterior em `.scratch/dev-tests-reviewed/mini-startup-20261109/run-6nozb0ti/`.
  No SHA final, os seis checks do código passaram, com **1368 headless** e
  **1793 Qt**, 2 skips por perfil. Os três jobs da tag também passaram.
- Fonte `da6d3cce548e96a04ca94b622860bb6b16cb9d0f` no
  [PR #9](https://github.com/Misael-art/Folego/pull/9). Tag anotada
  `318ef2603c5fd48578f10849143e7c3cc2397f00`. CI do
  [PR](https://github.com/Misael-art/Folego/actions/runs/42724458064)
  e da [tag](https://github.com/Misael-art/Folego/actions/runs/42724785982).
- `./dev setup` confirmou `0.2.0b10` no ambiente GUI editável. A GUI residente
  compartilha seu cgroup com processos do Claude Desktop e a unit usa
  `KillMode=control-group`. O carregamento pelo processo residente ficou
  para a próxima abertura segura. O diagnóstico dos reinícios foi somente
  leitura, com registros locais em `.scratch/restart-review-20261109.X2vFro/`.
  A causa dos cortes segue aberta. O aceite do guarda de energia segue
  separado, especialmente a restauração e o orçamento.

- A [prévia v0.2.0b10](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b10)
  foi publicada com fonte completa, sdist, wheel e `SHA256SUMS`. Os tamanhos
  e os quatro digests SHA-256 públicos correspondem aos arquivos locais.
  O wheel confirmou a versão em venv isolada. A fonte completa contém os
  1011 caminhos rastreados e os 169 módulos do wheel e do sdist correspondem
  à fonte. Recibos em `.scratch/release-b10-20261109.bw69nw/`.

## Alerta de queda de voltagem da bateria e diagnóstico dos resets — 09/11/2026

- Diagnóstico de 09/11 (journal + `host-timeline` + upower): 8 boots; 5 terminam
  sem desligamento. Duas quedas na bateria com o medidor mostrando 74% (7,09 V) e 54%
  (**6,57 V** a 2,7 A, 81 °C): pacote GETAC com 63% da capacidade de projeto
  (3,28/5,2 Ah, ciclos=0) e medidor descalibrado; corte por queda de voltagem sem log.
  Três quedas na tomada (carregando, 54–60 °C, ~7 GB livres) sem mensagem do
  kernel: suspeita de energia/carregador, não comprovada. Três desligamentos
  limpos, dois pelo botão de energia.
- `BatteryInfo.voltage_min_design_uv` lê `voltage_min_design`;
  `battery_alerts.voltage_sag` sinaliza descarga abaixo de 90% dessa referência
  (sem referência = desconhecido, sem alerta). O cue crítico `battery-10` e o
  estado `Bateria X,XX V` da mini passam a disparar mesmo com percentual alto.
- Validação: `tests/test_battery.py` (11) e testes de UI/collector/timeline
  relacionados passaram com HOME/XDG/TMPDIR privados, venv GUI, Qt offscreen.
  `./dev check` bloqueado pelo limite de 20 workspaces retidos em
  `.scratch/dev-tests` (inspecionar antes de remover). Falhas que já existiam
  sem esta mudança (confirmadas com stash): `test_session_resilience::test_reconcile_known_journal_result_closes_started_review_once`,
  `test_ui_capture_alerts::test_desktop_options_persist_and_preview_only_on_explicit_click`.
- Incremento seguinte (mesmo dia): `voltage_level` classifica a descarga em
  estável/aceitável/atenção/crítica (≥96%, ≥93%, ≥90% e abaixo de 90% de
  `voltage_min_design`; 7,39/7,16/6,93 V neste pacote), com as mesmas faixas de
  cor do percentual. Compacto e modo topo mostram `Bat 82% · ~1h46 · 7,42 V`; a
  mini tem rótulo próprio de voltagem na célula BAT. Fora da descarga ou sem
  referência a leitura fica neutra, sem patamar. `VoltageSagNotice` exige duas
  amostras críticas seguidas e repete a cada 5 min; a bandeja publica
  "Bateria · voltagem crítica" (categoria recursos) com a ação manual.
- Nenhuma ação automática foi adicionada: perfil de energia, pausa de cargas e
  suspensão preventiva dependem de autorização do usuário. Observado no host:
  `powerprofilesctl` em `performance` durante descarga a 7,28 V com 82%.
- Guarda de perfil (autorizado em 09/11, ver `AGENTS.md`):
  `actions/power_profile_guard.py` pede `balanced` em atenção e `power-saver`
  em crítica após duas observações, nunca eleva, e restaura o perfil original
  quando a bateria deixa de descarregar e o perfil ainda é o que ele aplicou.
  Recibo em `state/power-profile-guard.json`, auditoria `power-profile`, 4 trocas
  por hora, pausa após troca não confirmada até o usuário religar a opção em
  Opções › "Bateria · perfil de energia". Testes só com daemon falso; o conftest
  esconde `powerprofilesctl` de toda a suíte. Sem CLI: o guarda roda na GUI.
  Não exercitado no host com queda real de voltagem.
- Pendente: aceite no KDE real em descarga (render conferido só em Qt
  offscreen); o alerta não evita o corte, só avisa.

## Sinalização por categoria e diagnóstico de OOM em cgroups — 09/11/2026

Pop-ups nativos usam cinco selos com forma e cor próprias. O adaptador
compartilha o payload entre a GUI e o Modo Desempenho, com `desktop-entry`,
imagem local empacotada e urgência independente. Na GUI o envio é assíncrono,
com fila e prazo limitados. A bandeja oferece o selo como fallback quando
o envio nativo ainda não foi iniciado. Os avisos de entrada, calor, PSI e
Codex Web mantêm as políticas de repetição existentes.

Entregas confirmadas produzem um pop-up por provedor no ciclo, com contagem.
A detecção e o som usam o mesmo rastreador. A preferência de som afeta só o
áudio. Recibo anterior à abertura, repetido ou com erro estruturado fica
fora do aviso de conclusão. O texto de respostas e os IDs de sessões ficam
fora dos pop-ups.

O journal e as units do systemd registraram seis encerramentos de `rustc`
por `CONSTRAINT_MEMCG` em scopes transitórios de testes Cargo. Cada scope
atingiu o teto de 3,42 GiB e tinha `MemorySwapMax=0`. As amostras globais
retidas do Fôlego imediatamente anteriores aos eventos tinham de 2,54 a
3,32 GiB de `MemAvailable`. Em dois episódios, o PSI global de
memória em 60 s ficou abaixo de 1% na amostra anterior. A telemetria global
e o OOM local são coerentes. O diagnóstico indica uma lacuna de cobertura
por escopo, pois o observador de saúde atual não lê eventos OOM. Próximo
incremento a considerar é observar o journal do kernel por boot e,
para grupos ainda ativos, correlacionar `memory.events` e o limite efetivo.
Em um build ativo, `memory.current` ficou a 80 KiB de `memory.max` e
`memory.events` já registrava tentativas de ultrapassar o teto. Esse sinal
local estava disponível antes do sexto encerramento pelo kernel.
Nenhuma reprodução de pressão nem mudança nos limites do host foi usada.

O foco passou 82 testes em `.scratch/dev-tests/run-2jgt8837/`. O envio real
pelo worker foi aceito nas cinco categorias pelo Plasma 6.7.4 com KWin e
D-Bus privados. O ensaio verificou a leitura dos selos e o retorno do envio.
O Spectacle capturou os pop-ups do compositor isolado em Breeze claro a
100% e Breeze escuro a 150%. Capturas e recibos em
`.scratch/notices-20261109.4tNvDD/`. A apresentação no histórico não fez
parte da inspeção visual. O worker recusa enviar na plataforma Qt offscreen.

Os logs dos dois jobs Qt do head anterior confirmaram uma falha de largura
na gaveta do compacto sob a fonte do Ubuntu. O texto **Apagar tudo** exigia
72 px com a margem verificada e recebia 71 px. O botão **D** passou de 38
para 32 px, devolvendo espaço aos três controles de texto. A asserção de
legibilidade foi mantida.

`./dev check` passou em Python 3.14.7 com HOME/XDG privados. O núcleo
teve **1358 + 2 skips** em 29,72 s em `run-u04h_7_m`. Depois dos ajustes
de layout e isolamento offscreen, a suíte Qt final passou **1772 + 2 skips**
em 137,51 s em `run-pzcexxce`. Os dois passes Qt intermediários foram
preservados em `.scratch/dev-tests-reviewed/notices-intermediate-20261109/`.
Código `746e3a497c1e50bb406e67f4bea4b1c453cbc317` confirmado no GitHub e
no [PR #9](https://github.com/Misael-art/Folego/pull/9). Na primeira
consulta, cinco jobs de produto estavam em execução e um na fila.

## Temas na mini e comandos do widget compacto — 09/11/2026

A mini horizontal tem **Controles → Tema de cores**, com as oito amostras
do seletor da Central e rótulo **em uso**. Ambos salvam a mesma preferência
QSettings e preservam a transparência. Falha de gravação restaura a marca
anterior e aparece no aviso da mini. O compacto usa **Monitoramento →
Pausar monitoramento** ou **Retomar monitoramento**. O estado e a memória
livre dividem o resumo. Laterais e topo mantêm a pausa na superfície.

A gaveta do compacto mantém seis atalhos em duas linhas de 22 px. **D**,
à direita, usa o comando nativo já usado por Custom. O worker consulta o
KWin e confirma a exibição. Repetir o comando com a área de trabalho já
visível conserva o estado. O teste em KWin Wayland com barramento e runtime
privados partiu de `showingDesktop=false`, acionou o botão e verificou
`true`, com duas janelas descartáveis abertas. O segundo clique confirmou
o resultado idempotente após o worker ficar livre.

Em janela própria Wayland de 948 × 593 px lógicos, a mesma amostra sintética
com quatro medidores, bateria e marcadores foi comparada com a base
`cac6764` nos temas SNES americano e PS2. O compacto recolhido passou de
280 × 256 para **268 × 197 px**. Com a gaveta aberta passou de 280 × 303
para **268 × 243 px**. Foram conferidos texto, dimensões dos marcadores,
pausa/retomada, troca de tema e mini de 46 px. As capturas são do cliente;
os acionamentos do ensaio foram Qt. Recibos e tentativas iniciais em
`.scratch/widget-design-20261109.uiocmC/`.

O foco inicial passou 146 testes e apontou uma expectativa antiga para o
menu. A asserção passou a conferir os itens visíveis. O foco de regressão
passou 10 testes, com 83 desmarcados. Evidência em `run-i0o_pqde` e
`run-7j3_oqrt` sob `.scratch/dev-tests-reviewed/widget-design-20261109/`.

`./dev check` passou com Python 3.14.7 e HOME/XDG privados. Foram
**1357 + 2 skips** headless em 32,32 s e **1769 + 2 skips** Qt offscreen
em 144,45 s, nos workspaces `run-dcbs8lq3` e `run-kz_1s0t9`, preservados
em `.scratch/dev-tests-reviewed/widget-design-20261109/`.
Código `90b0958402e6e3e09e8ab8b01d899a8afb38b4d6` confirmado no GitHub e
no [PR #9](https://github.com/Misael-art/Folego/pull/9). Os seis jobs de
produto estavam na fila na primeira consulta.

## Visibilidade de contas e entregas na mini — 09/11/2026

A consulta somente leitura encontrou duas entregas do Grok para revisitar.
Elas mantinham a célula visível com `0%`. Na **Mini horizontal**, cotas
positivas continuam ordenadas pelo percentual. Sem cota positiva, a célula
indica **Entrega**, **Entregas**, **Resgate**, reposição confirmada de cinco
horas ou instância Web aberta, conforme a evidência. O Web também mostra
entregas pendentes com o cliente fechado. Quando desaparece o último sinal,
a célula é recolhida e a conta fica acessível pelo menu. Zero confirmado e
cota desconhecida continuam distintos nos detalhes da conta.

Uma leitura que chegava durante o posicionamento do mini era descartada pelo
ajuste de largura quando o KWin não confirmava a posição. A falha de
posicionamento agora reagenda o mesmo ajuste, assim como a confirmação já
fazia. A regressão reproduziu 384 px com 587 px de conteúdo e passou após
a correção. O foco de mini, compacto e cotas passou 71 testes antes desse
ajuste. As execuções anteriores foram preservadas em
`.scratch/dev-tests-reviewed/mini-delivery-initial-20261109/`. A regressão
de posicionamento ficou em `run-jilf4__1` e `run-0_9pweiu`, preservados
em `.scratch/dev-tests-reviewed/mini-delivery-final-20261109/`.

No KDE/Wayland, uma janela própria com dados sintéticos percorreu três
estados em cada tema `snes-us` e `ps2`. A área útil real foi 948 × 593 px.
A faixa mostrou os lembretes com 585 px, o percentual do Grok com 573 px e
recolheu para 453 px, sempre com 46 px de altura e sem sobrepor os controles.
Recibo, falhas iniciais da QA e capturas de cliente estão em
`.scratch/mini-delivery-wayland-20261109.JdU3yp/`.

`./dev check` final, Python 3.14.7 e HOME/XDG privados, passou **1357 + 2 skips**
headless em 29,32 s e **1768 + 2 skips** Qt offscreen em 126,70 s, em
`run-oyqmrc0s` e `run-v4off3md`, preservados em
`.scratch/dev-tests-reviewed/mini-delivery-final-20261109/`.
Código `7ff9c2dc2086860d5f71751890050b2a0faeacb0` confirmado no GitHub e no
[PR #9](https://github.com/Misael-art/Folego/pull/9), com três jobs de produto
em execução e três na fila na primeira consulta. A evidência de interface
é da janela própria de QA com interação Qt.

Na verificação posterior, o head `81793ca4579e5d5b1285a374da30ccde4661e3de`
do PR passou os seis checks de produto. CodeRabbit e Sourcery ficaram
skipped. A GUI residente PID 453574, iniciada às 08:55:19 -03, usa o
checkout em instalação editável. O owner AT-SPI foi conferido pelo PID.
Na árvore da mini, a célula do Grok publicou **Entregas** com contador **2**
e cota não confirmada. A geometria observada do widget residente era do
modo compacto. A confirmação da apresentação da mini veio da janela
Wayland própria descrita acima.

## Diagnóstico da verificação do conector Codex Web por conta — 09/11/2026

O Fôlego passou a apresentar atividade do launcher, estado do conector, idade
do diagnóstico e próxima tentativa informada pelo PhaseZero no painel **Contas
e cotas de IA** e em `folego ai status --json`. A coleta continua no worker de
60 s, lendo o recibo limitado da conta. Após 150 s, os estados atuais viram
desconhecidos. A idade e a última previsão ainda futura ficam como histórico.
Somente estados e horários saem do adaptador. A verificação e o alerta de
tarefa longa pertencem ao PhaseZero.

A lista de ações do PhaseZero pode incluir `reverify-connector` após adiamento
ou launcher inacessível. O Fôlego reconhece resultado explícito de tentativa
no contrato opcional `schemaVersion: 1` e `connectorVerification` documentado
em [COMPACTO.md](COMPACTO.md#recuperação-do-codex-web). Recibos antigos ainda
informam espera e configuração incompleta quando observado. A leitura real
retornou infraestrutura `ready`, recibo recente e conector `unknown`. Próximo
passo no PhaseZero: publicar o resultado explícito no recibo do monitor e
comprovar a sequência espera → confirmação no launcher. O teste real de
resposta Web continua sendo uma evidência separada.

Validação com Python gerenciado 3.14.7 e HOME/XDG privados. A regressão falhou
antes da implementação em `run-lca6rw5y/`. Depois, o foco Qt passou 47 testes
em `run-cte9y96f/`. `./dev check`
passou **1357 + 2 skips** headless em 33,35 s e **1765 + 2 skips** Qt offscreen
em 137,34 s, nos workspaces `run-0dtpdjua` e `run-y3q66jyd`. As quatro execuções
foram preservadas em `.scratch/dev-tests-reviewed/web-monitor-20261109/`.
A janela própria
KDE/Wayland 560×470 mostrou adiamento, confirmação em outra conta, recibo
antigo e reabertura. Recibo, log da tentativa inicial e capturas de cliente em
`.scratch/web-monitor-wayland-20261109.ExFNzx/`. O popup aberto por acionamento
sintético não ficou visível na primeira tentativa. A interação física do menu
e o fluxo integrado com a confirmação do PhaseZero instalado ficam pendentes.

Código `56ace2dc37fc39ede1bfdfba210e1747d0146a0c` confirmado no GitHub e no
[PR #9](https://github.com/Misael-art/Folego/pull/9). Na primeira consulta,
três jobs de produto executavam e três aguardavam na fila. A GUI instalada
permanece na prévia anterior.

## Capacidade do Codex Web e recuperação pelo responsável — 08/11/2026

O erro nativo `Selected model is at capacity. Please try a different model.`
veio em `task_complete.error.message`, com `codex_error_info=server_overloaded`.
No episódio das 18:23:48.454Z, o launcher 6.1.17 registrou, 532 ms antes,
falha `new_chat_preparation`: `ChatGPT composer is unavailable`. O mesmo
pareamento aparece nos turnos das 17:01/17:02/17:03Z. O responsável instalado
informava `login-required`, serviço/rota/túnel prontos e nenhuma ação. Uma
inspeção somente leitura das superfícies ChatGPT no launcher encontrou uma
delas com controle de login e sem campo de mensagem. A evidência explica por
que trocar o modelo não remove essa falha local; não comprova indisponibilidade
global do modelo nem que login seja a única causa possível da mensagem genérica.

O Fôlego passou a detectar o erro estruturado na mesma cauda de 64 KiB das
entregas. A frase em resposta bem-sucedida não dispara recuperação. Novos erros
durante o monitoramento solicitam, em worker, o ciclo de recuperação do
responsável já habilitado **daquela conta**. O adaptador opcional reconhece
o protocolo existente PhaseZero, verifica manifesto/hashes, propriedade,
vinculação efetiva da unit e ausência de overrides; não há dependência dele
para observar o Web. Responsável ausente, alterado ou desligado bloqueia o pedido.
O coordenador grava intenção/ID antes da solicitação, deduplica após restart,
limita três intenções por dez minutos/intervalo de 60 s e bloqueia pedidos após
resultado incerto. O responsável mantém suas próprias verificações de
ociosidade, recursos, orçamento e disjuntor. Sem novo daemon, replay de tarefa,
troca de modelo/conta, renovação de credenciais ou restart direto pelo Fôlego.

GUI: erro com badge vermelho `!`, aviso na Central/bandeja/widget e sem som de
sucesso. O painel da conta e `ai status` mostram o diagnóstico do responsável
com validade de 150 s, distinguindo login, espera e infraestrutura pronta de
uma resposta Web comprovada. A CLI `ai recover-web --account ID --confirmar
--json` solicita o mesmo ciclo para erro recente, de até 15 min, ainda não visto;
`operation ID --json` consulta o registro. Versão e lock avançaram para 0.2.0b9.

Validação final: `./dev check` sequencial passou **1346 passed/2 skipped em
28,87 s** headless e **1753 passed/2 skipped em 116,33 s** Qt. Workspaces:
`.scratch/dev-tests/run-662lzpgn/` e `run-lhse6dk2/`. Antes disso, passaram
50 testes headless e 66 Qt focados. As primeiras tentativas expuseram o
isolamento XDG da sessão do agente e arredondamento submicrossegundo de
timestamps; foram corrigidos sem relaxar orçamento, propriedade ou expiração.
As tentativas falhas permanecem em
`.scratch/dev-tests-reviewed/web-capacity-20261108/`. Seis execuções antigas
concluídas/revisadas foram preservadas em `web-capacity-preflight-20261108/`,
no mesmo diretório de revisão, após excluir referências em processos vivos.
Nenhum payload de QA foi apagado. Durante o gate: ~4,4–4,7 GiB de RAM
disponível, PSI baixo e ACPI observado entre 73 e 85 °C, abaixo do passivo 100 °C.

Na sessão KDE/Wayland real, a janela própria de QA 600×510 mostrou badge `1!`
e orientação de login legíveis. Recibo e captura **de cliente** em
`.scratch/web-capacity-wayland-20261108/controlled/`. A primeira tentativa
de QA deixou o coletor real substituir os dados sintéticos; falhou e foi
preservada, sem virar aceite. Nenhum erro foi injetado em sessão real.

Teste de produção às 15:36:32 -03: a CLI instalada detectou o erro real da
conta e solicitou a unit existente; o systemd concluiu o ciclo com `success`.
Operação `7443bb0a5516c096240868e9c328ad9649ee9790502331c630f892226f9241a5`
tem intenção e resultado parcial duráveis em XDG_STATE_HOME real. Parcial
significa pedido aceito; o responsável manteve `login-required`, sem reparo.
Uma primeira consulta havia sido recusada antes do efeito por perder a ligação
com o launcher ao receber ambiente explícito; a descoberta foi corrigida e
ganhou regressão no gate final. `./dev setup` confirmou a instalação GUI b9,
e a unit própria `app-folego@autostart.service` foi recarregada às 15:39:35,
após confirmar que só tinha a GUI em seu cgroup. PID observado **3396409**,
`active/running`. AT-SPI/KWin confirmou Central 900×593, aviso real de
capacidade e badge `18+!` no widget. Abertura da Central/widget foi percorrida
pela acessibilidade. Não foi certificado recebimento de notificação pelo Plasma.

**Aceite ainda aberto:** renovar login no ChatGPT dentro do launcher e observar
uma nova resposta Web bem-sucedida; não repetir uma tarefa anterior sem conferir
seus efeitos. O usuário foi informado dessa ação pelo fluxo oficial. Esta prévia
entrega detecção, diagnóstico e solicitação limitada ao responsável, sem prometer
reparar indisponibilidade do provedor. Não há autorização de merge.

Publicação: código `71ab3df6725b1c18937480d7e13ee72d59853d5e` confirmado no
GitHub, branch `codex/web-mcp-session-alert-20261108`. O
[PR #9](https://github.com/Misael-art/Folego/pull/9) foi reutilizado e está
pronto para revisão sobre `main`. Os seis jobs de produto dos runs
`42511308867` (push) e `42511312946` (PR) passaram; CodeRabbit ficou skipped.
A [prévia v0.2.0b9](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b9)
foi publicada com tag anotada `e24d8a1480e5f49487710af85ddedb277079c368`
apontando para o código acima, sem merge. O CI adicional da tag, run
`42511573637`, ainda estava em andamento na última consulta.

Os quatro assets públicos foram baixados: wheel, sdist, fonte completa e
`SHA256SUMS`; manifesto e pacotes são idênticos aos locais, com hashes
conferidos. Os 166 módulos Python do wheel/sdist e os 1000 caminhos rastreados
da fonte completa foram comparados com o commit. Fonte completa: 22.175.384 B,
revisada como artefato, fora do Git. O wheel também foi instalado em venv
isolado, confirmou 0.2.0b9 e importou a recuperação sem Qt. Receitas, notas e
recibos estão em `.scratch/release-b9-20261108/`. O build offline exigiu usar
o cache oficial `.dev/cache/uv`; a primeira tentativa com o cache padrão
recusou resolver o backend, sem download ou instalação global.

O registro central foi atualizado para a branch de continuidade atual deste
checkout único e para a tag/SHA explicitamente autorizados pelo pedido de
prévia. A primeira tentativa de push com ref local `HEAD` foi recusada pelo
guard; o push normal com a branch registrada passou. Nenhum guard foi
desligado ou modificado. Próximo passo de produto permanece a renovação de
login e comprovação de nova resposta Web, sem presumir êxito por serviço local
pronto. Os aceites físicos e de estabilidade anteriores continuam pendentes.

## Sessão MCP encerrada relatada pelo Codex Web — 08/11/2026

Às 00:35:47 -03, a resposta final de um agente Codex Web registrou
`McpServerError: Session terminated` ao tentar acessar o Codex Native2. O
launcher havia encerrado o turno Web às 00:35:45 com estado `completed`.
Às 00:35:11, a recuperação existente do PhaseZero observou launcher, rota,
túnel e conector prontos, com sessão ocupada, sem falha local e sem ação; às
00:36:21, observou estado `ready` e nenhuma ação. A frase não constava nos logs
do launcher: apareceu na resposta do agente. A causa exata da terminação da
sessão MCP não foi comprovada. Um restart local nesse momento arriscaria o
turno ativo e não reconectaria necessariamente o cliente remoto.

O Fôlego agora reconhece **somente o relato** no registro nativo de conclusão
Web que o monitor de entregas já lia, dentro da cauda máxima de 64 KiB. Não há
novo daemon, consulta MCP ativa, nova varredura nem persistência do texto da
conversa. O recibo guarda só um booleano e os hashes de identidade usuais. Um
recibo novo apresenta badge `!` vermelho e texto acessível na célula Web, aviso
na Central, notificação pela bandeja se disponível, feedback no widget aberto
e despertar pela política de tela já habilitada. Repetições da mesma conclusão
na sessão atual são deduplicadas; o histórico em memória é limitado a 2048
identidades. O relato não toca o som de entrega bem-sucedida. O aviso não
equivale à indisponibilidade do serviço/túnel, que
seguem seus estados independentes.

Não foi implantado restart automático para `Session terminated`: a sessão e o
token pertencem ao turno do cliente MCP e um retry cego pode duplicar efeitos.
O owner existente do host já executa recuperação opt-in de falhas locais
confirmadas; o Fôlego não disputa essa propriedade nem depende dele para ler
o estado Web. A ação humana quando só esse relato existe é reconectar o
Codex Native2 no ChatGPT e conferir o resultado anterior antes de repetir.
Observação decisiva ainda faltante: erro bruto do cliente MCP com identidade
da sessão e instante, correlacionado ao estado do túnel e do servidor no mesmo
turno. Não registrar tokens ou conteúdo sensível. A detecção depende de a
resposta final conter a frase exata enquanto o Fôlego estiver monitorando;
outros modos de falha e mensagens que não cheguem à resposta permanecem
desconhecidos.

Validação: `./dev check` passou 1319 testes headless e 1724 Qt, com 2
ignorados em cada perfil. Após a revisão visual, a adição do `!` foi
revalidada por 9 testes Qt focados. Os testes focados do monitor passaram 17
e os de interface/bandeja 27. A primeira fixture falhou porque a conta foi registrada
depois do cache de inventário; foi corrigida e a tentativa permanece em
`.scratch/dev-tests-reviewed/`. Uma execução intermediária de `./dev check`
parou depois de 1318 headless aprovados porque o limite de 20 workspaces reteve
a etapa Qt; a suíte Qt separada passou 1723 antes do ajuste final do som.
As execuções completas finais ficaram em `.scratch/dev-tests/run-ngpknkiy/`
e `.scratch/dev-tests/run-9ql5ciee/`. Durante o gate, ACPI marcou 79–82 °C,
RAM disponível ficou em ~4,3 GiB e PSI de CPU/memória/I/O permaneceu baixo.
Uma coleta real de entregas levou 139,15 ms de parede/98,69 ms de CPU; é
amostra única do monitor inteiro, sem baseline antes/depois. O incremento
reutiliza a mesma leitura limitada a cada 5 s e não acrescenta sondagem.
Testes Qt offscreen não certificam entrega da notificação pelo Plasma,
visibilidade física da célula ou reconexão real do cliente. Capturas offscreen
de 200×63 em temas `snes-us` e `ps2` ficaram em
`.scratch/web-mcp-visual-20261108/`; badge `1!` legível nos dois temas,
sem evidência de compositor físico.

Incremento de produto `fade7927dd17029cb9d86464fcb1a4b8d5403d4a`
confirmado na branch remota `codex/web-mcp-session-alert-20261108`,
[PR #9](https://github.com/Misael-art/Folego/pull/9) em draft. Às 12:43 -03, a unit
existente `app-folego@autostart.service` foi reiniciada sem filhos de trabalho
sob seu PID anterior; ficou `active/running` no PID 2790076, com janela Fôlego
900×593 listada pelo KWin e 158,9 MB de memória de cgroup na primeira leitura.
Não houve injeção de erro MCP na sessão real. Os checks do SHA remoto estavam
em andamento na última consulta (núcleo e CLI aprovados; Qt pendente). Próximo
passo: confirmar CI e registrar, em uma ocorrência futura, erro bruto do
cliente e reação visual real sem provocar a falha.

## Prévia 0.2.0b8 publicada e instalada

O [PR #7](https://github.com/Misael-art/Folego/pull/7) foi integrado em `main`
no commit `ebd9a98abab5ba0d6137f218d444e4eea7e4c8e8`. Seis jobs do SHA
`abd735413a56bb968256c9f9405b6e1cb81de227` e os três jobs do merge
(`42436033055`) e da tag (`42436272994`) passaram. A
[prerelease v0.2.0b8](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b8)
tem tag anotada que resolve para o commit do merge e quatro assets: fonte
completa, wheel, sdist e `SHA256SUMS`. Os quatro arquivos foram baixados do
GitHub; o manifesto público é idêntico ao local e os três pacotes passaram
`sha256sum -c`. O wheel foi instalado em venv privado e a versão/importação
foram verificadas. Receitas e hashes estão em `.scratch/release-b8-20261107/`.

O checkout canônico foi atualizado para `main` e a unit existente
`app-folego@autostart.service` reiniciada para carregar 0.2.0b8. Ela ficou
ativa no PID **127571**, com janela Fôlego 900×593 localizada pelo KWin.
A árvore AT-SPI da sessão KDE/Wayland mostrou a célula Web visível na mini,
com `1 instância aberta` e a ressalva de que turno ativo não foi comprovado.
Esse percurso certifica a presença e o texto acessível; não certifica os
pixels da animação ou o desaparecimento após fechar um agente real.
A leitura direta do processo anterior revelou 115 MiB RSS e ~60 MiB anônimos
após 30 min; os ~974 MiB exibidos pelo systemd eram principalmente cache de
arquivos recuperável da unit. O inventário de processos nativos levou
10,77 ms de parede/10,69 ms de CPU nesta amostra. Isso não é prova de consumo
de longo prazo da nova animação. Clique físico, posição visual do círculo,
turno ativo, estabilidade prolongada e causa dos resets ainda exigem evidência.

## Quedas de 07/11 e presença Codex Web

Depois do boot `8b1a9e6b-e6ad-4c5f-b558-62d78a149dbf` (21:14–22:13),
houve dois boots curtos, `fbfdea8a-dd70-4a61-b690-13839ac6dcc3`
(22:14:20–22:14:37) e `aa29e4bb25454c189594660fdf517cff`
(22:22:20–22:23:07), antes de `7fb93068-0b66-415e-b394-a4144387e6d9`.
Na última amostra do primeiro corte, 22:13:22, ACPI marcou 92 °C,
RAM disponível ~5,86 GiB, swap ~2,7 GiB, PSI CPU 26,37%, memória 0% e
I/O 0,08%. Nos cinco minutos finais, ACPI variou de 81 a 98 °C; não há
registro de OOM, panic, thermal trip ou desligamento ordenado. A bateria
estava descarregando; a tensão medida de 7,603 V é observação, não prova de
colapso elétrico. O escopo de validação do tema ES-DE concluiu perto do corte,
sem evidência que o vincule como causa. Os boots curtos não dão amostras
estáveis; o segundo e terceiro cortes ocorreram durante a inicialização,
quando o agente `codex exec` anterior já não estava em execução. Pstore requer
acesso privilegiado; consulta com `bigsudo` neste boot retornou diretório vazio.
Causa raiz continua indeterminada;
correlacionar os próximos cortes com pstore, firmware/energia e GPU é decisivo.

O indicador Web passou a usar a contagem de processos nativos Codex que
selecionam perfil `chatgpt-web/*`, sem contar o launcher residente. A coleta
reutiliza o inventário já executado a cada 60 s, deduplica identidades e
vence em 120 s; falha de inventário não vira zero. O círculo verde “OK” pulsa
enquanto houver instância e desaparece com zero; a mini mostra “OK”. Entregas
concluídas mantêm badge próprio. Este estado não certifica turno ativo, cota,
resposta remota ou estabilidade do host. Testes focados: 76 headless e 12 Qt
após a correção dos contratos de UI; o teste Qt inicial precisou atualizar
expectativas antigas de cota Web. QA retido em `.scratch/dev-tests-reviewed/`
e `.scratch/dev-tests/`. O primeiro CI do PR #7 em `7202f07` passou núcleo/CLI,
mas falhou em 14 cenários de layout Qt que ainda presumiam um percentual Web.
As fixtures agora representam uma instância Web aberta e os 14 cenários
passaram localmente. O CI final e a publicação estão registrados acima.

## Candidato à prévia 0.2.0b8 — 07/11/2026

A integração autorizada foi verificada no GitHub, em ordem: PR #4 (merge
`67758464379d18b642fecc8374f6d32237c8c067`), PR #5 (merge
`b2fe49419df7ae7fdd63ab5dbabe27334d586b30`) e PR #6 (merge
`01de622f4f67af49e7cd8a96467b326fab1594c9`). Os PRs #5 e #6
tinham seis checks de produto aprovados nos respectivos heads. O workflow
de push de `main` no último merge (`42432443276`) terminou em sucesso;
o anterior do #5 foi cancelado pela chegada do merge seguinte, sem ser
contabilizado como gate verde.

O candidato b8 reúne a proteção dos helpers legítimos do Steam contra falsos
órfãos, a mini horizontal adaptativa com indicadores independentes de CPU,
RAM e temperatura, bateria e cotas confirmadas, além de observação do
Codex Web independente do PhaseZero e com estados de evidência separados.
Versão/lockfile avançados juntos; README e guia de pacotes apontam para o
marco de distribuição. Esta seção preserva o estado da preparação antes da
publicação; a evidência final está no início deste documento.

O host reiniciou abruptamente em boot anterior, sem causa atribuída. No
preflight desta rodada: 6,4 GiB de RAM disponível, 2,4 GiB de swap usada,
PSI em 10 s de memória e I/O em 0%, 122 GiB livres em `/home`, ACPI 87 °C
para trip passivo de 100 °C. Suites longas ficam delegadas ao CI remoto;
o status físico KDE/Wayland, a estabilidade prolongada e a franquia real do
WebGPT mantêm seus limites documentados acima.

## Observação independente do Codex Web — 07/11/2026

O parecer sobre a recuperação do WebGPT pelo PhaseZero foi confrontado com o
distribuidor `miuuyy/codex-chatgpt-web` v6.1.17 instalado e com seus arquivos
e endpoint próprios. A separação é: serviço local `/healthz` aceita turnos;
runtime local do túnel está pronto; catálogo de modelos retornou 200; nenhum
destes fatos comprova uma resposta ChatGPT Web completa, conexão remota do
broker ou saldo de cota. Smoke automático não foi executado porque consumiria
mensagens. O `limits.json` ativo continha `plan=unsupported`, verificação
antiga de outubro e nenhum evento; isso não comprova conta ilimitada, defeito
do launcher ou franquia esgotada. O rastreador do distribuidor só conta seus
próprios envios Pro e declara que as janelas locais não são resets OpenAI.
Fontes primárias: [release 6.1.17](https://github.com/miuuyy/codex-chatgpt-web/releases/tag/v6.1.17),
[`limits-store.cjs`](https://github.com/miuuyy/codex-chatgpt-web/blob/v6.1.17/launcher/electron/limits-store.cjs)
e [`profile.cjs`](https://github.com/miuuyy/codex-chatgpt-web/blob/v6.1.17/launcher/electron/profile.cjs).

O Fôlego agora lê os caminhos nativos do launcher instalado, inclusive
`--user-data-dir`, sem usar processo ou API do PhaseZero. A instalação
standalone oficial também é detectada sem processo em execução; caminhos
personalizados parados exigem conta explicitamente configurada. O registro
opcional de perfis do PhaseZero continua só como fonte de nomes e caminhos:
se estiver inválido, seus perfis não são adotados e as fontes nativas seguem
com aviso. O Web não consulta `auth.json` Codex e não herda sua cota. Dados
de Limits são expostos apenas como histórico parcial; percentual restante e
data de reposição permanecem desconhecidos. O painel e o menu apresentam
serviço, túnel, catálogo, histórico e limite como fatos separados. Não há
daemon, gravação periódica, ação de reparo ou novo envio ao ChatGPT.

O probe local usa loopback com timeout de 700 ms. A consulta somente leitura
`tunnel-client runtimes cleanup --json` é executada apenas para o binário
regular, próprio do usuário e não editável por grupo/outros, com timeout de
2 s e cache de cinco minutos. Medição no host: descoberta por `/proc` em
6,53 ms de CPU; primeira observação 50,33 ms de parede/15,45 ms de CPU;
observações em cache 1,31 e 1,00 ms de parede. O monitor de contas já roda
fora do loop gráfico a cada 60 s. Esses números medem a nova leitura, não
certificam consumo de longo prazo ou hardware.

Na primeira tentativa de `./dev check`, a suíte headless passou com **1312
passed/2 skipped em 50,13 s**. A suíte Qt teve **1712 passed/2 skipped e uma
falha** em um teste preexistente de temporização do dock
(`test_dock_recheck_waits_for_busy_shortcut_controller`), que passou isolado
depois. A tentativa não é gate verde. Uma borda de Limits corrompido foi
corrigida após essa tentativa. O host reiniciou abruptamente às 20:18 após
esse trabalho; não houve segundo gate pesado local. No novo boot, os testes
focados passaram: **74 headless** e **3 Qt**, incluindo o caso de temporização.
Os recibos próprios estão retidos em `.scratch/dev-tests-reviewed/`, inclusive
as tentativas falhas. O código foi publicado em
`adb0001d9875c3001097570e822ad14ce8aac984` (SHA remoto conferido) no
[PR #6](https://github.com/Misael-art/Folego/pull/6), sobre o #5. Seis jobs
de produto do SHA passaram no GitHub; CodeRabbit ficou skipped. O PR foi
aberto em rascunho e marcado pronto para revisão após os checks; não houve
merge nem release.

Após o novo boot, a GUI da unit `app-folego@autostart.service` foi recarregada
para usar o código publicado: PID 74212 ativo; supervisores de entrada e
desempenho mantiveram os PIDs 4462/4465. O frame Fôlego ficou visível no
KDE/Wayland via acessibilidade. O capturador de tela do Computer Use não
funcionou neste compositor e não se declarou inspeção visual/física do painel
Web. A CLI/passivo no hardware mostrou serviço local pronto e runtime local
pronto; saldo, reset e resposta Web permanecem não comprovados.

Incremento final de precisão: o painel e a dica agora exibem o horário da
última verificação local, para não apresentar o cache de cinco minutos do
túnel como leitura instantânea. Código em
`c300646a71fd2620febea88608bf78b5747af29f` (SHA remoto conferido):
**seis jobs de produto success**, CodeRabbit skipped. Após esse código,
**74 testes headless focados e 2 Qt focados passaram** no host; a GUI foi
recarregada pela própria unit, PID 94918, e os supervisores mantiveram
PIDs 4462/4465. A suíte completa permaneceu delegada ao CI remoto pelo
histórico de reset do host; não se fez outro teste longo local.

O boot anterior `4fd0200a-d5e5-48f1-a47f-fa90eb8dc337` terminou sem
desligamento normal visível no journal. Última amostra Fôlego às 20:18:38:
ACPI 58 °C, 5,81 GiB disponíveis, swap 2,95 GiB, PSI CPU 18,85%, memória
0%, I/O 0,14%. Nos cinco minutos finais houve pico ACPI de 88 °C e PSI CPU
41,07%, sem pressão sustentada de memória/I/O. Um `python` a 91% de um núcleo
aparece na última amostra, mas não há comando/árvore histórica que permita
atribuí-lo com segurança. Nenhum erro de kernel relevante foi registrado nos
minutos finais; pstore não estava legível ao usuário. Causa do reset segue
indeterminada. O Fôlego, PhaseZero e SteamZero não foram alterados por causa
desse evento. Por cautela, evitar nova suíte Qt completa neste host enquanto
se investiga estabilidade; usar o CI remoto para a validação integral.

Nenhuma inferência foi provocada para teste; observar resposta Web
real e ferramenta remota em uma sessão do usuário é a evidência decisiva que
falta para essas duas capacidades. Limite/reset exigem fonte explícita do
provedor; não devem ser inferidos de janela local.

## Bateria e franquias na mini — 07/11/2026

Depois de aprovar as células de CPU, temperatura e RAM, o usuário autorizou
bateria e franquias com os mesmos critérios, lembretes pequenos e reposição
de cinco horas para cota esgotada. Autorizou aumentar a largura conforme o
conteúdo, mantendo uma faixa baixa e coesa. Owner da apresentação:
`ui/compact.py` e `ui/mini_ai_strip.py`; fontes: Snapshot e AIMonitor existentes.
`core/ai_sessions.py` preserva a duração confirmada da janela como metadado
opcional e só oferece prazo curto quando todas as janelas esgotadas são de
cinco horas. Uma janela semanal também esgotada bloqueia essa indicação.

A faixa parte de 384 px, mede o conteúdo e conserva 46 px de altura. Bateria
usa as cores próprias já existentes e autonomia na dica. IAs positivas seguem
ordem decrescente; marcadores mostram entregas para revisitar e resets
resgatáveis. Fonte desconhecida conserva apenas lembretes confirmados e `—`.
Prazo vencido aguarda nova observação; não cria cota. O painel de contas usa
a célula visível como owner e âncora. Não há novo coletor, chamada de rede,
varredura de processos ou som duplicado. O temporizador local somente
reavalia os dados já em memória enquanto a mini está visível.

Foi perguntado opcionalmente se “quantidade de agentes” significava também
agentes em execução. Sem resposta durante o lote, foi adotado o significado
do widget atual: entregas e resets. Não inferir execução a partir de contas.
Diretrizes e contratos atualizados em DESIGN, COMPACTO e README. A extensão
foi gravada e relida no AI Memory na página existente
`_rules/qualidade-visual-nos-minimos-detalhes.md`, revisão
`01a1b75a-9eca-7512-ba92-86c77123dbf9`.

O [recibo visual](handoff/validation/mini-battery-quotas-2026-11-07/README.md)
registra 48 cenários próprios no KDE/Wayland, oito temas, seis estados e área
útil real de 948 × 593 px. A inspeção corrigiu cortes que o piso nativo do
botão Qt não reconhecia e manteve marcadores pequenos em células mais largas.
A fixture de QA teve os pedidos de workers isolados antes das capturas finais.
Clique Qt simulado abriu e dispensou os menus de contas e de controles
preexistentes; interação física dos menus permanece não certificada. Os
testes controlam também 948/1920/2560 px, sem alegar três monitores físicos.

`./dev check` final passou com **1306 passed/2 skipped sem Qt em 28,22 s** e
**1706 passed/2 skipped Qt offscreen em 115,91 s**; diff check aprovado.
Python 3.14.7 gerenciado, HOME/XDG privados e suites sequenciais. Recibos
`run-hddrhpmx` e `run-b5qurhyy`, retidos em `.scratch/dev-tests-reviewed/`. O primeiro
foco passou em 110 testes e falhou em três fixtures que forneciam uma função
onde o monitor exige um objeto `collect`; o foco corrigido passou em três
testes. Tentativas e logs próprios estão preservados em
`.scratch/dev-tests-reviewed/run-_4frw0su` e `run-4mjm2u0m`. O preflight
observou cerca de 5,2 GiB disponíveis, sem pressão sustentada de memória/I/O,
73–76 °C para trip passivo de 100 °C, e sem outro build/teste concorrente.
Não se interromperam processos alheios nem se ampliaram guardas de QA.

A primeira suíte completa passou no núcleo e falhou em três regressões de
largura: o contêiner de IAs conservava seu mínimo anterior ao ocultar as
células. A ativação e notificação do layout agora atualizam esse mínimo antes
de ajustar a faixa. O foco das três resoluções passou, seguido do gate final
acima. Logs dessa falha: `run-py87un01` e `run-cu2fyol_`; foco corrigido:
`run-v1c1f3k9`, preservados em `.scratch/dev-tests-reviewed/`. No Wayland,
o ensaio final confirmou redução de 676 para 410 px ao retirar as cotas.
Tentativas falhas não foram contadas como gates aprovados.

O código foi publicado em `d5945c3711af4d2a294dc204bdf71b466555edb0`,
com SHA remoto conferido, na mesma branch e no
[PR #5](https://github.com/Misael-art/Folego/pull/5), ainda sobre o #4.
Os seis jobs de produto desse SHA passaram no GitHub;
CodeRabbit/Sourcery ficaram skipped. Não houve merge
nem release deste incremento.

A GUI PID 925658 saiu por **Sair do Fôlego** na própria bandeja, após
revalidar owner DBus, PID e início. Saída e unit confirmadas em sucesso antes
de `./dev setup` e da abertura pela unit existente. Nova GUI **1192556**,
active/running, Result=success, ExecMainStatus=0, NRestarts=0; o KWin
reconheceu a janela. Entrada e Desempenho conservaram os PIDs 3817 e 3825.
Recibo privado: `mini-battery-quotas-20261107/host-update.json`, no diretório
de QA revisada. O formato continua acessível em **Mini horizontal**.

Próximo incremento: observar clique físico dos painéis e uso normal da
bateria no alvo, sem produzir descarga ou calor como fixture; esclarecer
contagem de agentes em execução caso o usuário queira ampliar os lembretes.

## Qualidade visual da mini horizontal — 07/11/2026

O usuário pediu separação entre CPU, temperatura e RAM e criticidade por
métrica, com a diretriz **qualidade visual nos mínimos detalhes**. A correção
de ditado enfatizou qualidade visual. Owner da apresentação é
`ui/compact.py`; o incremento `ba24c055c885df08b806624b60edc1fadfcd800f`
está no [PR #5](https://github.com/Misael-art/Folego/pull/5), branch
`codex/mini-visual-quality-20261107`, apoiada no PR #4 para conservar a
proteção dos helpers do Steam. Os seis jobs de produto desse SHA passaram
no GitHub; revisores automáticos ficaram skipped.

A faixa mantém 384 × 46 px lógicos. Cada leitura tem uma célula com fundo do
tema, raio de 6 px, rótulo discreto acima do valor e separação de 6 px.
CPU reutiliza o classificador da Central com 75%/95%; RAM segue as frações de
folga configuradas no monitor; temperatura usa os limites e a margem do
mesmo sensor. Cor, dica e descrição acessível identificam o estado. Fonte
parcial, valor antigo ou pausa retiram o valor e a cor. Temperatura medida
sem limite declarado conserva a leitura e usa apresentação neutra.

O [registro de design](DESIGN.md) e o [guia do compacto](COMPACTO.md) receberam
os critérios. A diretriz foi gravada e relida no AI Memory do projeto em
`_rules/qualidade-visual-nos-minimos-detalhes.md`, página
`01a1b718-0be9-7261-9fef-a715a61cc584`.

Validação local com Python 3.14.7, HOME/XDG privados e suites sequenciais.
O foco de compacto, temas e hover passou em 69 testes. `./dev check` final
passou em **1299 testes sem Qt e 1689 Qt offscreen**, com dois skips por
perfil. A revisão final do diff e das referências passou. O preflight
observou RAM disponível entre 5,6 e 6,6 GiB, pressão de memória baixa e
temperatura ACPI entre 72 e 83 °C para um limite passivo de 100 °C. Os
processos concorrentes foram inspecionados sem interrompê-los.

O [ensaio KDE/Wayland](handoff/validation/mini-visual-quality-2026-11-07/README.md)
passou em 48 cenários de janela própria, oito temas e seis estados. Células
e controles ficaram dentro da faixa, com a geometria confirmada pelo KWin.
Dados de demonstração, áudio isolado e capturas próprias. A primeira captura
de demonstração omitira a fonte de processos e mostrava estado geral crítico;
a fonte sintética foi completada e as capturas finais foram regeneradas.
Toque, arraste físico e outras escalas permanecem com aceite próprio.

A GUI anterior PID 667345 saiu pelo item da própria bandeja após conferir
owner, PID e início do processo. `./dev setup` sincronizou o ambiente e a
unit gráfica existente voltou em PID **925658**, active/running,
Result=success, com a Central aberta. Entrada e Desempenho mantiveram os
PIDs 3817 e 3825. O novo formato fica no seletor **Mini horizontal**.
As capturas de pixels pertencem ao processo QA. O backend de captura geral
do Computer Use estava indisponível no KDE desta sessão.

Próximo passo é revisar o PR #5 após o #4 e observar o uso normal da mini.
As áreas de testes desta tarefa foram retidas em
`.scratch/dev-tests-reviewed/`, incluindo o diretório
`mini-visual-quality-20261107-lHpFbu`.

## Falso alerta de três órfãos do Steam — 07/11/2026

A janela residente avisava sobre PIDs 5988 (`steamwebhelper`), 3942 e 5286
(`srt-logger`). No boot observado, os três tinham UID 1000 e pertenciam à
unit `app-steam\x2dinput@autostart.service`, ativa desde 10:45:14. O PID
5988 era o tratador de falhas do Steam: seu pai 5900 (`pv-adverb`) continuava
vivo e os demais helpers o referenciavam como `crashpad-handler-pid`. Os dois
registradores tinham descritores de log e pipes abertos; o 5286 escrevia no
pipe lido pelo 3942. Nenhum dos três estava comprovadamente dispensável.
Somavam cerca de 13,5 MiB de RSS estimado, sem garantia de que esse volume
seria recuperado por inteiro. Nenhum processo recebeu sinal.

A causa do falso positivo foi a regra que tratava qualquer líder de sessão
vivo com filho em sessão diferente como supervisor adotivo. Ela confundia
`pv-adverb` com `systemd --user`. O par de registradores era de fato adotado
pelo gerenciador, mas ainda servia ao Steam ativo; PPID adotivo e CPU parada
não provam desuso. O código `c74c9510faeb56ce6594cad4e925fc2b4e2ab60d`
restringe a adoção reconhecida ao gerenciador do usuário com identidade
coerente, protege os dois tipos de auxiliares Steam na lista e na checagem
imediata antes de sinalizar, e retira do painel a afirmação de “pai morto”.
Não foi criada automação de encerramento por padrão: a condição de segurança
solicitada pelo usuário não se cumpriu. Futuros alvos automáticos exigem
prova específica do owner, do fim do trabalho e uma forma segura de solicitar
encerramento, além de orçamento e disjuntor; a heurística atual não basta.

Testes focados: 104 sem Qt e 68 Qt. `./dev check`: 1299 passaram/2 pulados
sem Qt em 37,96 s; 1685 passaram/2 pulados com Qt offscreen em 110,63 s;
diff check passou. Suítes sequenciais, HOME/XDG e temporários privados em
disco. O primeiro `./dev check` foi recusado pelo teto de 20 áreas de QA;
as duas execuções focadas concluídas desta tarefa foram inspecionadas e
movidas para `.scratch/dev-tests-reviewed/`, sem apagá-las nem ampliar o teto.
Os dois workspaces completos passaram pelo mesmo exame e foram preservados
no mesmo destino após o gate, reabrindo margem para o próximo teste.
Uma consulta real somente leitura com a regra corrigida (`./dev run orphans
--janela 0 --ocioso 0`) retornou zero candidatos. Essa janela de zero segundos
valida a classificação atual, não uma prova de ociosidade de cinco minutos.
A GUI foi recarregada somente pela unit existente, agora PID 667345,
`active/running`, `ExecMainStatus=0`, `NRestarts=0`; Steam permaneceu ativo.
Às 13:51:09, após 5 min 31 s com a nova instância ativa, a árvore de
acessibilidade da janela KDE mostrava “Nenhum candidato confirmado nesta
leitura”; o Steam e os três PIDs originais continuavam vivos, e ambas as units
estavam `active/running` sem reinício por falha. PSI de CPU em 10 s era 0,51%,
memória e I/O em 10 s eram 0%, uma leitura pontual sem inferência causal.
[PR #4](https://github.com/Misael-art/Folego/pull/4) aberto para revisão, sem
merge nem release. A interface em Qt offscreen e a consulta CLI não provam
recuperação de memória, uso físico do Steam ou segurança de encerramento
automático.

## Integração em main — 07/11/2026

Pedido explícito do usuário autorizou o merge após revisão. O [PR #2](https://github.com/Misael-art/Folego/pull/2)
foi integrado em `main` pelo commit
`0f38a31d7a04234e43af3b658670b679f2f6dac9`. O último check Qt de sua
revisão documental estava cancelado; a tentativa 2 do mesmo SHA
`72932229feeb4e198739ea25fe889e784d60ed54` passou nos três jobs antes
do merge. O [PR #3](https://github.com/Misael-art/Folego/pull/3) foi então
apontado para `main` e integrado por
`810dd7f1ac9bb5eb01c106ab8522a7380215e8c7`. Sua árvore candidata de
merge era idêntica à árvore do SHA aprovado no PR
`40380dfba7a3205fb9bb93ce3cff6c1d3516f47d`; seis checks do PR e os
três jobs do [CI do merge em main](https://github.com/Misael-art/Folego/actions/runs/42391116027)
passaram. O checkout canônico passou para `main` sem trocar o conteúdo da
árvore de trabalho. A tag v0.2.0b7 continua no commit de produto `e15ddef`.
Os dois PRs estão fechados por merge; nenhum serviço externo foi alterado.

A integração harmoniza o código publicado, não determina o mecanismo físico
dos resets. Retenção com descarte seguro, captura antes da GUI e validação
física de energia/alertas continuam com os limites e owners abaixo e no
[roadmap](ROADMAP-RESILIENCIA-HOST.md).

## Prévia 0.2.0b7: avisos e observação passiva — 07/11/2026

O incremento da branch do PR #3 mantém a coleta de recursos a cada 5 s e o
gravador de 15 s, sem outro daemon nem varredura rápida. A Central passa a
mostrar pressão PSI sustentada mesmo sem bandeja. Se a leitura se perde após
um alerta, aparece como desconhecida até nova avaliação; uma leitura baixa
válida limpa o aviso. O inventário de serviços acrescenta uma consulta única
de até 2 s no observador lento de 5 min, com cinco units nomeadas e owner
explícito, sem reiniciar nenhuma. Units inativas e desabilitadas são apenas
observadas. Falta de resposta torna a qualidade parcial. Um único ACK privado
por pedido cooperativo confirma recebimento por hook opt-in do Codex, nunca
redução efetiva de carga. Pedidos preservam ID até perto da expiração e a
interface distingue publicação, recebimento e efeito não comprovado.

QA antes do ajuste final de qualidade do inventário: 15 testes focados sem Qt,
71 Qt; `./dev check` passou com **1292 passed, 2 skipped** headless e
**1678 passed, 2 skipped** Qt. Suites sequenciais, HOME/XDG e temporários
privados em disco. A zona `acpitz` chegou a 89 °C durante QA e retornou a
75 °C; memória disponível permaneceu acima de 7 GiB, sem pressão sustentada.
O ensaio de CLI real `./dev run disk health --json` levou **108,71 ms** na
observação propriamente dita, sem contar bootstrap; encontrou cinco units
nomeadas legíveis, serviço `sddm-wallpaper.service` em falha (owner ainda
desconhecido), Btrfs sem delta, nenhum aviso NTFS recente e 242 KiB do teto
de 4 MiB no histórico do boot. O custo não representa tendência de horas.
O primeiro bootstrap falhou por um temporário `kdotool` que desapareceu durante
`du`; repetição somente leitura passou. Isso merece revisão do bootstrap,
sem apagar temporários compartilhados para mascarar a corrida.

Publicação verificada: commit de produto
`e15ddef66e5f685bb48b4819fd49ef21d0f0a1a2` no [PR #3](https://github.com/Misael-art/Folego/pull/3),
que permanece draft e sem merge. Os seis jobs do PR passaram; os três jobs da
[tag anotada v0.2.0b7](https://github.com/Misael-art/Folego/actions/runs/42388916502)
também passaram nesse SHA. A [prévia pública 0.2.0b7](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b7)
contém fonte completa, wheel, sdist e `SHA256SUMS`. Os quatro arquivos foram
baixados de volta; os três pacotes passaram na verificação SHA-256 com o
`SHA256SUMS` público idêntico ao local. Hashes e ambiente descartável do wheel
estão em `.scratch/release-b7-20261107`.

A instalação do checkout canônico foi atualizada para 0.2.0b7 pelo `./dev` e
somente `app-folego@autostart.service` foi reiniciado. A unit ficou ativa no
PID **465224**, sem erro no journal; KWin encontrou a janela de 900×593 px e
ela ficou ativa. Depois de quatro minutos, o processo tinha ~132 MiB RSS e
11 s de CPU acumulada (~4,6% de um núcleo, incluindo a abertura). São uma
amostra curta e métrica do processo inteiro, não o custo isolado da coleta.
O histórico do mesmo boot continuou crescendo; três pontos recentes tinham
intervalos de ~20 s, leitura de 91–140 ms, fonte completa e bateria a 30% em
descarga. Esse intervalo real deve continuar sendo observado, sem aumentar a
frequência de polling somente para aproximar o alvo nominal de 15 s.

Continuam sem aceite: retenção que descarte amostras com prova de identidade e
integridade, boot antes da GUI/pstore, redução causal da carga após ACK,
validação física do aviso/energia/dock e guia de recuperação de disco com
pré-checagem de cópia. Não executar reparo ou provocar pressão para cobrir
essas lacunas. PhaseZero mantém boot/pstore; SteamZero mantém Gamescope/GPU.

## Pressão sustentada e folga da coleta — 07/11/2026

Incrementos de código `e6bdd59` e `a6b2b2f` na branch do PR #3. A validação do
texto/agrupamento do alerta passou em 19 testes focados sem Qt e 30 com Qt;
os 49 testes dos módulos de interface passaram após a guarda de pausa.
Depois de persistir `avg60` no histórico, 19 testes focados sem Qt e 17 Qt
passaram. `git diff --check` passou; a suíte completa anterior aprovou o
mesmo restante do produto antes desse acréscimo localizado.

Revisão do monitor passivo em
[evidência e limites](handoff/validation/pressure-alert-2026-11-07/README.md).
O histórico do boot atual tinha 227 pontos schema 2, com duração mediana de
67,62 ms e p95 de 1.785,23 ms para a fase de leitura; é parede, não CPU. O
poll da GUI era 2 s e passa a 5 s no código, sem alterar o gravador de 15 s,
seus tetos ou fsync. O aviso de capacidade começa em 85% de 4 MiB/boot ou
32 MiB totais, sem rotação nem descarte.
As médias PSI de 60 s passam a integrar a mesma linha privada e o dossiê
de boot, com pequeno aumento de bytes por amostra.

Novo alerta de PSI usa somente dados já coletados, exige fonte `ok`, idade
≤15 s e pressão em avg60 confirmada ao longo de 15 s sem lacuna >20 s.
Memória ≥5%, I/O ≥10% ou CPU ≥25% mostram um aviso de bandeja por tipo a
cada 5 min, com origens simultâneas reunidas, horário, idade e orientação
manual. Isso não atribui causa do reset nem reduz a carga automaticamente.
Sem bandeja, a aba Disco
continua mostrando PSI; apresentação proativa alternativa segue pendente.

QA: `./dev check` teve headless 1.289 aprovados/2 ignorados, mas Qt sofreu
segfault nativo no teardown de teste, sem aprovação nessa tentativa. O teste
novo que duplicava a ligação de objetos foi removido; os 49 testes dos
módulos Qt envolvidos passaram e `./dev test` completo passou com 1.674
aprovados/2 ignorados. Após o ajuste final de texto e agrupamento de fontes,
19 testes focados headless e 30 Qt passaram; a suíte completa não foi
repetida. Janela própria no KDE/Wayland real abriu Disco e
orientação com estado sintético, sem efeitos no host; não certifica entrega
de notificação real. A GUI residente não foi reiniciada; a nova frequência
e o aviso serão ativados na próxima abertura normal. Persistem retenção segura,
cobertura antes da GUI e evidência física/externa dos resets; ver roadmap.

## Novo corte às 09:11 e preservação GitHub — 07/11/2026

Registro e regra de continuidade em `7159418`, enviado à branch do PR #3.
Revisão de diferenças e `git diff --check` passaram; não se repetiu suíte
pesada após o reset para não criar pressão. O código do monitor já estava no
remoto em `df83a6a`, com checks headless, Qt e CLI aprovados.

O boot `5f684953-1eae-46d7-b025-0f5a29887a69` terminou sem registro de
desligamento normal. [Investigação do episódio](handoff/validation/reset-2026-11-07-0911.md):
houve um build RetroDevStudio com pico de 3,4 GiB sobreposto à QA do Fôlego;
às 09:07:59, `acpitz` marcou 100 °C, zram cresceu e PSI memória/I/O subiu.
Às 09:11:26, última amostra, havia ACPI 98 °C e bateria 68% descarregando,
mas RAM ainda disponível e PSI memória/I/O baixo. Journal prossegue até
09:11:31 sem panic, OOM, erro NVMe ou motivo térmico conclusivo. Btrfs não
teve delta novo. O mecanismo do reset permanece **indeterminado**; revisar
concorrência de cargas e preservar trabalho antes de ensaios adicionais.

Nove objetos Git locais ficaram vazios após o corte. O HEAD `df83a6a` já
estava no PR #3 do GitHub com checks aprovados; os objetos foram restaurados
individualmente de cópia bare verificada do remoto. `git fsck` local passa e
o checkout voltou a ler o HEAD. A alteração preexistente de `AGENTS.md` foi
revisada e preservada neste incremento, com reforço explícito de capacidade e
publicação no GitHub; nenhum stage global ou reset foi usado.
O usuário pediu que **todos os agentes neste projeto preservem cada incremento
revisável no GitHub**, além do desenvolvimento limpo: commit pequeno, push,
confirmação do SHA remoto e checks, sem incluir dados privados. A regra também
foi fixada na memória A em `_rules/folego-github-preservation-20261107.md`.
Dados fora do Git precisam de backup independente antes de eventual formatação.
Uma formatação do NVMe não é correção comprovada para este reset.

No novo boot, a GUI já iniciou com schema 2 e está registrando eletricidade
da bateria e duração da coleta; não houve novo corte com essa qualidade de
amostra. SMART atual exigiria acesso privilegiado e não foi lido; pstore e
flags de detecção pertencem ao PhaseZero. Não fazer scrub/reparo pesado no
volume ativo para tentar reproduzir o problema.

## Dossiê leve de reinícios — 07/11/2026

Incremento `1fb220f` na branch/PR #3. O observador lento do Fôlego agora
reconcilia até três boots encerrados com a última amostra privada de cada boot
e o último evento **retido** no journal. A leitura é limitada a 64 KiB e 80
amostras por boot, com cache dos boots anteriores durante a vida do observador.
O boot atual só usa o próprio ID. Ausência, janela ilegível, schema antigo sem
proveniência e registros incompletos são estados distintos; nenhum significa
host saudável. A distância amostra→journal usa monotônico quando disponível e
marca o relógio civil como menos confiável nos registros antigos. O resumo
aparece em `disk health`, no cartão Disco e em **Copiar dados**. O observador
informa a duração da consulta. Não há novo daemon, escrita, rotação, reparo,
SMART ou sondagem periódica Bluetooth/DRM.

No host real, os boots com amostra tiveram 7 s e 11 s até os últimos eventos
retidos; o boot de cerca de 14 s segue sem qualquer amostra. Isso não data o
reset nem estabelece sua causa. Duas consultas do mesmo observador mediram
67,27/25,15 ms de parede e 11,89/4,45 ms de CPU do processo Python; falta
medição prolongada que isole também subprocessos. O cartão abriu em um
processo próprio no KDE/Wayland real, exibiu o resumo e encerrou sem efeito.
A GUI residente não foi reiniciada: ela carregará este incremento na próxima
abertura normal; o CLI já usa o novo código.

QA final: `./dev check` sequencial, **1286 passed, 2 skipped** headless e
**1670 passed, 2 skipped** Qt offscreen; `git diff --check` passou. Os testes
focados cobrem boot sem arquivo, schema antigo, janela de 64 KiB, linha
interrompida, intervalo monotônico e integração do observador. As áreas de QA
criadas nesta rodada foram preservadas, sem limpar caches. `AGENTS.md` já
modificado antes desta tarefa não foi incluído. Evidência e limites em
[coleta passiva](handoff/validation/passive-energy-2026-11-07/README.md).
Permanecem pendentes: cobertura antes da GUI, retenção segura perto dos 4 MiB
por boot, pstore/journal completo com PhaseZero e correlação GPU com SteamZero.
SMART continua sem helper autorizado; não introduzir privilégio periódico.

## Energia, calor e pressão nos resets: coleta passiva — 07/11/2026

Incremento `02f586b` na branch/PR #3. A cronologia por boot ID e a distinção
entre leitura histórica e host atual estão em
[evidência e limites](handoff/validation/passive-energy-2026-11-07/README.md).
Nos cortes de 06/11, a última amostra do primeiro tinha ACPI 97 °C e
compilação; o boot de ~14 s não iniciou a GUI Fôlego; a última do terceiro
tinha ACPI 83 °C, PSI
CPU 41,63% e eventos Bluetooth posteriores à última amostra. O ledger não
registrou operação Fôlego na janela 23:23–23:55. Btrfs permanece sem delta no
boot atual e a cápsula SMART anterior não mostrou erro de mídia. Nenhuma dessas
observações identifica a causa; desconexão do carregador foi voluntária.

O mesmo gravador de ~15 s agora preserva tensão/corrente/potência da bateria
quando o kernel as expõe, com µV/µA/µW, sem inferir potência ou direção. Schema
2 acrescenta milissegundos, monotônico por boot, duração da fase de leitura e
qualidade esparsa das fontes. Campos ausentes são `null`; schema antigo continua
legível sem ganho retroativo de qualidade. Limites de 4 MiB por boot/32 MiB no
total e fsync limitado não mudaram. O CLI mostra as novas medidas. A GUI
residente não foi reiniciada; a gravação nova começa na próxima abertura normal.

Medida de 20 s no boot atual, sem separar efeitos de outras tarefas: supervisor
de entrada 3,24%, serviço de desempenho 1,35% e GUI 7,90% de um núcleo. A GUI
inclui renderização, portanto isso não isola o coletor nem prova causa do reset.
Uma consulta limitada ao journal Bluetooth/DRM sem entradas levou ~11 ms;
polling adicional não foi adotado porque poderia perder os segundos finais e
duplicaria o journal PhaseZero. SMART segue sem sondagem periódica privilegiada. Owner
PhaseZero mantém ICC/journal/pstore; SteamZero investiga GPU/Gamescope.

QA: 48 testes headless focados passaram; `./dev check` sequencial final:
**1282 passed, 2 skipped** headless e **1666 passed, 2 skipped** Qt offscreen;
`git diff --check` passou. Leitura CLI do histórico real schema 1 e consulta
somente leitura do observador de disco confirmaram compatibilidade e baseline
Btrfs estável; testes de coleta usaram sysfs/arquivos descartáveis. Não houve
validação de queda física de tensão, calor no corte ou recuperação pós-reset.
Áreas de QA concluídas/falhas foram movidas para retenção revisada, sem apagar
evidência. `AGENTS.md` preexistente não integra este incremento. Próximo passo:
dossiê pós-boot com lacunas explícitas e retenção segura antes do limite de
4 MiB por boot, em coordenação com os owners do journal e SMART.

## Faixa mínima flutuante e navegação entre visualizações — 07/11/2026

Incremento de interface `710197bd8ca6590c2d598eff83feae11b10cfa10` na
branch registrada, para o PR #3. A nova faixa **Mini horizontal** mede
384 × 46 px lógicos e usa a janela, o coletor e os dados do widget existente.
Mostra estado por palavra e cor, CPU agregada, temperatura com identificação
da fonte e RAM. Leitura antiga/ausente vira `—`. Calor próximo dos limites,
limite crítico e bateria crítica em descarga afetam também o estado breve;
mensagens de falha de posicionamento ficam visíveis como **Aviso**, com texto
completo no tooltip. A alça pontilhada move a faixa; **Expandir** leva ao
compacto, a grade abre a Central e o seletor oferece os cinco formatos em um
nível, com marca no atual. O mesmo seletor existe nos demais widgets; a Central
também oferece Mini em **Posição do widget**. O
[mockup e os critérios](handoff/validation/mini-widget-2026-11-07/README.md)
explicam a hierarquia e os limites do formato.

QA após a última alteração: `./dev check` sequencial com **1280 passed,
2 skipped** headless e **1664 passed, 2 skipped** Qt offscreen; `git diff
--check` passou. Testes focados cobrem navegação mini/compacto/laterais/topo/
Central, retorno à aba anterior, arraste e posição salva em X11, dados antigos,
calor/bateria críticos e confirmação de geometria no caminho Wayland. No
KDE/Wayland real, um processo de QA do próprio Fôlego abriu a faixa em uma
linha, exibiu o estado crítico sem corte e confirmou com o KWin a colocação
384 × 46 e a volta ao compacto; capturas estão em
`.scratch/dev-tests-reviewed/mini-widget-20261107/`. Não houve arraste físico
com o dedo/mouse nem teste de várias horas. A GUI residente não foi reiniciada:
o modo aparecerá na próxima abertura normal, sem interromper a sessão atual.
As áreas de QA interrompidas e concluídas foram revisadas e preservadas em
`.scratch/dev-tests-reviewed/`; nenhuma evidência ou cache compartilhado foi
apagado. A alteração preexistente de `AGENTS.md` não integra este incremento.

## Roadmap de resiliência e primeiro incremento — 07/11/2026

O pedido é melhorar o **Fôlego**, sem alterar serviços de PhaseZero,
SteamZero, RetroFE ou do sistema. Os sinais dos resets de 06/11 não comprovam
uma causa única: ACPI 97 °C e `rustc` perto de um, boot gráfico de ~14 s com
abortos de `kscreen-doctor`, e ACPI 83 °C/PSI CPU alto com eventos Bluetooth
HCI no seguinte. O SD ausente descarta sua sobrecarga como explicação suficiente
para os episódios posteriores. O [roadmap de resiliência](ROADMAP-RESILIENCIA-HOST.md)
registra evidência, apresentação e prioridades para histórico contínuo com
retenção segura, dossiê pós-boot, alertas, serviços externos observados, saúde
da própria coleta, alívio cooperativo e economia de energia.

Primeiro incremento `64aa566` na branch/PR #3: o parser de bateria agora exclui baterias
de periféricos com `scope=Device`; a alimentação externa é observada
separadamente. A amostra de 15 s guarda bateria/estado/energia externa somente
com fonte válida. Falha do gravador aparece na qualidade da amostra na Central;
capacidade próxima do limite aparece na aba Disco e CLI. O limite segue em
4 MiB por boot/32 MiB total, sem descartar automaticamente evidência. Dados
antigos continuam legíveis com campos novos ausentes. No hardware real,
`BAT1` foi lida em 82%, descarregando, `ACAD` offline; a bateria HIDPP do
periférico foi ignorada. A GUI em execução (iniciada antes desta alteração)
não foi reiniciada: o novo comportamento residente entra na próxima abertura
normal, sem interromper a sessão do usuário.

QA: 15 testes headless e 16 Qt focados passaram; o caso adicional de histórico
antigo consta dos gates completos. `./dev check` sequencial:
**1280 passed, 2 skipped** headless e **1660 passed, 2 skipped** Qt offscreen;
`git diff --check` passou. O cartão foi aberto por ~400 ms em processo Qt
isolado no KDE/Wayland real e a captura revisada em
`.scratch/dev-tests-reviewed/resilience-20261107/host-health-wayland.png`;
isso não testa reinício físico, persistência por horas nem o compositor da GUI
residente. A tentativa inicial de QA foi bloqueada pelo limite de 20 áreas;
quatro áreas encerradas, sem referência em docs, foram **movidas e preservadas**
em `.scratch/dev-tests-reviewed/resilience-20261107/` para liberar os gates.
Nenhum cache compartilhado foi limpo e nenhum serviço externo foi tocado.
Próximo passo: política de retenção segura e dossiê de boot, com teste de
incidente em fontes descartáveis antes de qualquer retenção automática.

## Recuperação de perfis do trackpad e microfone — 06/11/2026

Incremento de código `117cf1f35457a530b1804d053cf4dab9f96de9f5`, na branch
registrada e no PR #3. No episódio das 17:06, a enumeração do controle e da
placa de som fez ambos os cartões parecerem saudáveis, embora a Steam estivesse
no perfil `RetroFE Steam Deck Gamepad` sem saídas mouse/teclado e a placa acp5x
em `Pro Audio`. O PhaseZero também tinha uma preferência de headset ausente.
A operação antiga e incerta de toque, junto ao guardião PhaseZero ativo,
bloqueava a política KWin inteira. Sua causa original de troca de perfis não
foi demonstrada; a correção manual informada pelo usuário restaurou Desktop e
`HiFi (Mic, Speaker)`, com teste físico de trackpad e áudio relatado pelo usuário.

O monitor residente agora consulta o perfil real da Steam e o perfil/fonte
PipeWire, separa essas duas guardas do bloqueio antigo KWin e só repara a falha
exata após duas observações. Aprende a referência saudável em duas leituras;
grava intenção antes do efeito, revalida boot, KWin, Steam, jogo/lease,
template, placa e preferência PhaseZero, e verifica o resultado. Não retira
mute, troca fonte padrão, reinicia áudio/Steam ou mexe em perfil de jogo.
Preferência PhaseZero divergente, entrada externa, API Steam desconhecida e
resultado incerto bloqueiam a ação. O limite é três tentativas por hora e
120 s entre elas, com disjuntor persistente. CLI `profile-reconcile`,
`profile-rearm` e `profile-capture` fornecem recuperação manual do estado.
Contrato e limites em [ACESSIBILIDADE.md](ACESSIBILIDADE.md).

Host atual às 18:04 -03: `folego-accessibility.service` reiniciado uma vez,
`active/running`, PID 240787, escopo novo no status. Após duas observações,
política `enabled=true` registrou as referências de `touchpad` e `microphone`;
zero tentativas e nenhum disjuntor. Steam indica Desktop com mouse/teclado,
PipeWire indica `HiFi (Mic, Speaker)` e `mic-biglinux`. A unit da GUI própria
também foi recarregada, PID 244046. Na sessão KDE/Wayland real, os cartões
mostraram “guarda automática ativa” e o aviso antigo KWin separado. Nenhum
perfil foi degradado artificialmente, nenhuma sessão foi reiniciada e não houve
teste de efeito automático no hardware defeituoso. Uma recorrência natural
permitirá conferir o reparo no hardware, seguido de teste físico de gesto/voz.

Complemento no responsável opcional: PhaseZero commit
`154225b3e4b7dcf4a21331e297eefe893a08b588`, PR #132 draft, impede que seu
watcher substitua a preferência interna saudável por `pro-audio` com os
controles do microfone desligados ou por headset indisponível. Isso fecha a
janela de três segundos em que ele poderia salvar a falha antes da coleta do
Fôlego. O serviço PhaseZero foi recarregado, PID 307531, com preferência
`HiFi (Mic, Speaker)` e `mic-biglinux` preservadas. O Fôlego continua
independente: se o PhaseZero não estiver presente, usa sua própria referência.
O PR PhaseZero inclui commits anteriores da branch de continuidade; tentativa
de publicar branch isolada foi bloqueada pela guarda oficial e não foi forçada.

Validação: 13 testes focados da guarda; `./dev check` final com **1276 passed,
2 skipped** no núcleo e **1655 passed, 2 skipped** na GUI Qt offscreen, em
áreas privadas, sequenciais. O wrapper recusou uma tentativa intermediária da
GUI ao chegar ao limite de 20 áreas de QA; após revisar e remover somente as
áreas descartáveis desta tarefa, o gate completo passou. A checagem de diff
passou. CI do novo SHA ainda precisa ser conferido após push; sem merge/release.
Preservar a alteração preexistente de `AGENTS.md`, que não integra este commit.

## Economia de tela e pedido cooperativo — 06/11/2026

Incremento integrado no commit `5544fd157fc3ebfd4e6ce0be0dafd08f91926ff6`
da branch registrada e do PR #3.
**Opções → Economia da tela · Steam Deck** começa desligada. Ao ativar, guarda
antes os seis valores anteriores do PowerDevil, usa 120 s na bateria e 180 s
na tomada, e reverte somente valores ainda sob controle do Fôlego. Consulta
KScreen/KWin por worker; fullscreen, monitor externo e leitura desconhecida
pausam o temporizador. Um monitor externo ativo permite desativar apenas o
painel eDP, com intenção persistente, verificação posterior e recuperação do
painel quando o externo desaparece. Entrega confirmada, calor urgente/crítico
e evento de revisão/encerramento do hook pedem que KScreen reacenda a tela.
O [contrato e os limites](ENERGIA-E-AGENTES.md) descrevem dependências e
comportamento. Não há suspensão da sessão, ajuste de brilho/perfil ou sinal a
processos.

O pedido térmico cooperativo usa arquivo de sessão privado com ID, boot e
validade de 90 s; o hook `folego-agent-hook` apenas entrega contexto ao Codex.
Ele não confirma que o agente reduziu a carga. O `hooks.json` do usuário neste
host foi preservado e acrescido dos eventos `PreToolUse`, `PermissionRequest`
e `Stop`, com backup privado anterior. Os novos hooks **dependem da revisão de
confiança do Codex em `/hooks`**; não foi simulada essa confiança. Outros
agentes ainda não têm canal suportado de alívio.

Teste focado: 14 casos Qt de opções/tela e 3 casos headless do pedido/hook;
após corrigir o encerramento dos dois backends, 48 casos focados de janela,
dock, alerta e ciclo de vida passaram. Uma tentativa completa anterior teve
**1263 passed, 2 skipped** no núcleo e falhou na GUI ao fechar backends sem
`close`; seu log está preservado em `.scratch/dev-tests-reviewed`. A repetição
com a correção passou: **1263 passed, 2 skipped** no núcleo e **1640 passed,
2 skipped** Qt offscreen. HOME/XDG e temporários privados, sem efeitos no host.
O KDE/Wayland real confirmou a opção no topo da aba e o ciclo curto de ativar,
reconciliar, pedir `DPMS on` e restaurar PowerDevil. A opção observou a inibição
de ociosidade já mantida por outro aplicativo, sem forçar a tela a apagar.
O arquivo de intenção foi removido após restauração e o painel eDP permaneceu
`on`. Captura própria preservada em
`.scratch/dev-tests-reviewed/screen-energy-options-wayland-final-20261106.png`.
Sem dock físico conectado, o remapeamento real das janelas, hotplug e autonomia
em bateria seguem sem certificação; o teste de dock usa topologia descartável.
O gate final da versão `0.2.0b6`, após reduzir a sondagem de tela cheia para
30 segundos e usar o sinal imediato do Qt no hotplug, passou com **1263 passed,
2 skipped** no núcleo e **1641 passed, 2 skipped** Qt offscreen. Os 43 casos
focados de tela e ciclo de vida também passaram. A mudança reduz consultas em
bateria e mantém recuperação imediata quando o Qt informa remoção de monitor.

Publicação: seis jobs de produto do PR #3 passaram nesse SHA; os três jobs da
[tag v0.2.0b6](https://github.com/Misael-art/Folego/actions/runs/42242294738)
também passaram. A [prévia pública](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b6)
foi publicada em 06/11/2026 às 15:24:06 UTC, com tag anotada nesse commit.
Fonte completa, wheel, sdist e `SHA256SUMS` foram baixados de volta e conferidos
byte a byte contra os artefatos locais. O wheel instalado em venvs descartáveis
passou CLI sem Qt, `doctor` e preservação do estado ao remover a GUI. O pacote
inclui o entrypoint `folego-agent-hook`; o fonte completo inclui `dev` e
`uv.lock`. Arquivos locais e relatório de instalação em
`.scratch/release-b6-20261106`.

| Asset público | Bytes | SHA-256 |
| --- | ---: | --- |
| `Folego-0.2.0b6-source.tar.gz` | 21.799.335 | `0e3e7dfab4ed76903b6871ed5b24b3555d8a80673f42f8612b5c2f9a6ac530d4` |
| `folego-0.2.0b6-py3-none-any.whl` | 487.807 | `ad52de9cbf257c268714a41e5bf38e4cd6c43d8ca211049e3f6f8c6ad06a6326` |
| `folego-0.2.0b6.tar.gz` | 680.006 | `1a2b8b64ab72be6872e58e6cffa258413ea7baa0d79c30853c33db4c76b47a71` |
| `SHA256SUMS` | 281 | `ea328431c238a56c4af6f721695be794204cbfddc994f03a0c9a6cccab0a732f` |

O serviço existente `app-folego@autostart.service` foi reiniciado uma vez após
o push do código: PID **1424153**, `active/running`, `Result=success`, sem avisos
no journal recente. Tela interna `eDP-1` permaneceu `on` e a preferência da
economia está desligada. O arquivo de pedido cooperativo não existia em
temperatura normal. A tag permanece no commit de produto; este registro
documental posterior avança apenas a branch do PR. **Sem merge.**

## Alerta térmico e alívio cooperativo proposto — 06/11/2026

O canal cooperativo descrito nesta seção era uma proposta naquele commit;
consulte a implementação e os limites atuais na seção anterior.

Incremento integrado no commit `228366ba2866cd8f7bed90f101b9ec5e096a7daf`.
O card de temperatura da aba Disco agora acompanha os limiares da avaliação
geral e distingue a leitura atual do pico recente. No sensor ACPI deste host,
95–99 °C pede atenção, 100–104 °C pede redução imediata da carga e a partir de
105 °C aparece o limite crítico informado pelo equipamento. Esses valores são
derivados dos limites da própria zona; sem leitura válida/fresca ou sem limite
compatível, não se presume segurança. O card mostra os limites passivo e crítico
separadamente. A bandeja, quando disponível, emite avisos distintos ao subir de
faixa, com repetição limitada, apenas para calor atual. Não houve ajuste de
cooler, pausa de agente nem efeito automático no host.

Testes focados: **30 passed** no núcleo e **15 passed** na GUI; o primeiro
`./dev check` sequencial passou com **1260 passed, 2 skipped** headless e
**1632 passed, 2 skipped** Qt offscreen. Após acrescentar recusa explícita de
qualidade inválida da fonte, o teste focado final do núcleo passou (**5 passed**).
Uma repetição do `./dev check` passou no headless (**1260 passed, 2 skipped**),
mas teve três falhas em testes de tempo/geometria do widget compacto, sem
alteração nesse componente. A suíte isolada do widget passou (**41 passed**) e
uma repetição completa de `./dev test` passou (**1632 passed, 2 skipped**).
Os registros da falha e dos testes verdes foram preservados; não houve
afrouxamento de teste. QA em HOME/XDG privados e áreas preservadas de
`.scratch/dev-tests-reviewed`.
Janela própria no KDE/Wayland real mostrou o card de urgência vermelho e os
limites legíveis em 900 × 650; captura
`.scratch/dev-tests-reviewed/thermal-alert-wayland-20261106/card-themed.png`.
Essa prova visual não certifica a entrega da notificação pelo compositor; os
dados da janela foram sintéticos. A observação física posterior está abaixo.
Após o push, a unit de sessão `app-folego@autostart.service`, que executa este
checkout, foi reiniciada uma vez para carregar o código. O processo anterior
encerrou ordenadamente e a unit voltou `active/running`, `Result=success`, PID
128602 às 06:17:40 -03. Não foi gerado calor artificial no host.

Verificação somente leitura em 06/11, após mais de quatro horas de execução:
o mesmo processo seguia ativo, a bandeja estava registrada no Plasma e o
histórico do Fôlego tinha 997 amostras desde 06:17:43. O sensor físico `acpitz`
alcançou ao menos 95 °C em 15 amostras e 100 °C às 09:32:55; nenhuma amostra
chegou a 105 °C. Isso confirma leitura real nas faixas de atenção e urgência,
sem provocar aquecimento. O histórico não registra envio nem apresentação das
notificações pelo compositor, portanto a entrega visual não está certificada.
O controle cooperativo dos agentes continua apenas proposto.

O desenho de alívio cooperativo está em `docs/DESIGN.md`: pedido local com ID,
boot, prazo, confirmação e disjuntor para agentes que optarem por participar.
Cada owner reduziria paralelismo ou pausaria o próprio trabalho após checkpoint;
ausência de confirmação permanece desconhecida. Não há API de controle de
Codex/Qoder integrada nem autorização para congelar cgroups, sinalizar processos
arbitrários ou alterar a unit/scope misto da interface e do agente. Próximo:
confirmar com os owners um canal suportado de pedido/ACK e projetar opt-in e
reconciliação antes de acrescentar qualquer executor.

## Recuperação NTFS pelo Linux e registro de incidentes — 05/11/2026

Incremento integrado no commit `e051952e4e0bbe0fdaf13bf48a5e17e3b60766f9`.
O pedido de recuperação real do cartão foi autorizado, mas a pré-checagem
somente leitura ainda bloqueia qualquer efeito: `/dev/mmcblk0p1`, UUID
`58D14C064972BE55`, está montado `rw` em `/mnt/sdcard`; não há outro disco
persistente conectado, o NVMe oferece apenas cerca de 124 GiB livres para um
volume NTFS com cerca de 285 GiB ocupados, a conta não tem leitura bruta sem
autenticação e `ddrescue` não está instalado. Uma imagem integral da partição
exige **538.345.104.998 bytes livres** com a margem adotada pelo plano. Nenhuma
desmontagem, correção, scrub ou cópia do cartão ocorreu. O processo
`lowntfs-3g` PID 3504 confirma a origem `/dev/mmcblk0p1` dos avisos; três
inodes de índices se repetiram no boot atual. Isso confirma erro de metadados
NTFS, mas não a causa do reinício nem uma falha física específica.

O Fôlego agora orienta uma recuperação Linux: preservar dados, criar imagem
retomável do volume desmontado, investigar/corrigir somente cópias e restaurar
após verificação. A aba Disco agrupa os inodes de índice distintos visíveis no
journal limitado, sem percorrer o SD. `disk recovery` faz pré-checagem de
identidade, montagem, leitura bruta, ferramenta, ancestral físico e espaço do
destino; não cria imagem nem autoriza um efeito futuro. `disk timeline` lê
amostras privadas de RAM, swap, PSI, temperatura e maior CPU que o worker da
GUI grava a cada 15 s, até 4 MiB por boot e 32 MiB no total. Sem GUI ativa,
fonte válida ou espaço no histórico, o dado fica ausente/desconhecido; não se
infere estabilidade. A escrita fica no estado XDG do Fôlego, nunca no cartão.
`disk timeline --boot-id <ID>` consulta amostras de um boot preservado mesmo
depois de avançar o histórico recente; ID inválido é recusado.

Validação em HOME/XDG e QA privados: testes focados de núcleo **8 passed**;
teste GUI focado **5 passed**; `./dev check` sequencial **1259 passed, 2 skipped**
headless e **1630 passed, 2 skipped** Qt offscreen. A primeira tentativa ampla
teve uma falha na simulação de permissão do destino, corrigida sem afrouxar o
guard; o registro dela foi preservado em `.scratch/dev-tests-reviewed`.
Após a consulta por boot e a recusa de eventos malformados, as suítes finais
repetiram **1260 passed, 2 skipped** com `./dev test-headless` e
**1631 passed, 2 skipped** com `./dev test`. Nenhum gate foi afrouxado.
`disk recovery /dev/mmcblk0p1 --destination /home/misael/Projects/Folego --json`
retornou `can_image=false` com quatro bloqueios: origem montada, leitura bruta,
ferramenta ausente e espaço insuficiente. Próximo: obter destino externo
persistente independente com ao menos 539 GB livres, identificar consumidores,
autenticar pelo fluxo oficial e instalar a ferramenta necessária pelo método
revisado. Revalidar tudo antes de copiar; não reparar o original antes de cópia
certificada. A verificação visual KDE/Wayland e o registro do monitor real
foram realizados após reabrir somente `app-folego@autostart.service`. Após o
commit, a unit foi reiniciada para carregar a correção final: PID **536652**,
`active/running`, `Result=success`; `disk timeline --json` leu 58 amostras do
boot atual. O fluxo real Central → Disco →
Verificar agora mostrou três índices NTFS, o contador Btrfs estável e a última
amostra local com horário curto. O histórico incluiu um pico ACPI de 94 °C
durante um `rustc` de outra tarefa e, após o último restart, 97 °C às 19:54:35.
Uma leitura direta do sensor indicou 80 °C às 19:54:49, com pressão de memória
e I/O baixa; a relação com os reinícios anteriores permanece desconhecida. A
captura foi inspecionada no KDE/Wayland pela ferramenta de desktop; não há
aceite de duração longa. Em uma imagem NTFS descartável de 32 MiB na área de
QA revisada, `mkntfs -F -Q`, `ntfsfix --no-action` e
`ntfsresize --check --no-action` terminaram com código 0; esse ensaio não
certifica a recuperação dos índices corrompidos do cartão.

## Travamento observado em 05/11/2026 e correção da leitura de boots

Investigação somente leitura do host, sem reproduzir o travamento. O `last -x`
marca o boot iniciado às 04:42 como interrompido antes do seguinte, às 16:03;
o journal desse boot só reteve mensagens de 14:56 a **15:18:46**. Não há pedido
de desligamento no recorte final. A máquina ainda emitia logs às 15:18:46;
o intervalo até 16:03 não revela quando deixou de responder nem quem a
reiniciou. Os boots seguintes terminaram de modo **ordenado**: às 16:16:01 o
`systemd-logind` registrou pressão curta da tecla de energia e às 17:29:29 o
`sddm` recebeu `PowerOff` do greeter. `last -x` confirmou os dois shutdowns.

No boot interrompido, `plasmashell` abortou às 15:01, 15:03, 15:08 e 15:12;
três relançamentos relataram falha de inicialização do plugin Qt, sem core
disponível. O diário continuou ativo depois disso, então essas falhas explicam
instabilidade visual, mas não comprovam o colapso do kernel. Entre 15:00 e
15:18, o `lowntfs-3g` emitiu 319 avisos de fixup e 319 de índice corrompido
no cartão `/dev/mmcblk0p1` montado em `/mnt/sdcard`. O `systemd-swap` expandiu
o pool com `zram2` às 15:04, usou backing `/dev/loop12` e registrou writeback
de 32.707 páginas frias às 15:18:19. São correlações temporais, sem prova
causal. No journal retido não há OOM, panic, lockup ou erro de controlador
NVMe/MMC na janela final. O Btrfs seguiu com `corruption_errs=6741` e os
contadores de leitura, escrita, flush e geração em zero, sem delta novo.

Os boots anteriores usavam `nowatchdog` e `nosoftlockup` em `/etc/default/grub`,
o que reduz a chance de um travamento gerar uma pilha útil. O boot atual usa
`quiet splash steamzero.gamemode=1` e registrou o NMI watchdog habilitado;
essa diferença também impede comparação controlada de estabilidade. Acesso
sem privilégio não permitiu ler `/sys/fs/pstore` nem SMART do NVMe. Não houve
alteração de boot, swap, serviços, mounts, nem tentativa de reparo. Próximo:
preservar os dados insubstituíveis do SD, obter SMART/pstore por autenticação
oficial se disponível e observar um novo episódio com registro persistente de
temperatura, PSI, swap e I/O, sem provocar carga para reproduzi-lo.

O monitor de boots do Fôlego foi corrigido em `11923d2`: procurar só nas últimas 40 linhas
classificava os dois desligamentos limpos como inconclusivos, pois o ruído de
shutdown escondia o evento. Agora consulta o evento específico do `logind`
em cada boot; ausência permanece inconclusiva. A consulta real passou a
mostrar **1 boot inconclusivo e 2 com desligamento registrado**. Teste focado
passou em HOME/XDG privados. `./dev check` sequencial: **1255 passed, 2 skipped**
sem Qt em 26,44 s; **1626 passed, 2 skipped** Qt offscreen em 106,36 s. As
árvores de QA concluídas foram preservadas em `.scratch/dev-tests-reviewed`.
A prova de desligamento não atribui causa ao boot inconclusivo.

## Saúde do host e guarda preventiva — 05/11/2026

O incremento `59c5ff5` na branch canônica e no PR #3 acrescenta monitoramento
passivo, integrado à Central, ao início da aba Disco e à CLI (`disk health` e
`disk guide`). O [mockup e a validação visual](handoff/validation/host-guard-2026-11-05/README.md)
precederam a implementação. A Central resume itens para revisar e leva à aba
Disco; a aba apresenta temperatura atual/pico em quatro minutos, limite do
mesmo sensor, RPM quando disponível, PSI CPU/I/O, avisos NTFS em dez minutos,
contadores e diferenças Btrfs, units de usuário em falha ou reinício, e quatro
boots registrados. O botão Orientação só explica um próximo passo manual.
Verificar agora usa o worker de cinco minutos; Copiar dados copia o diagnóstico
observado. Nenhum reparo, scrub, fsck, sinal, ajuste de ventoinha ou reinício de
serviço/host foi acrescentado.

`./dev check` passou sequencialmente: **1254 passed, 2 skipped** sem Qt em
23,41 s; **1625 passed, 2 skipped** Qt offscreen em 114,94 s. Python 3.14.7,
HOME/XDG privados, QA em `.scratch/dev-tests-reviewed/host-guard-20261105-*`.
Os seis jobs de produto do PR #3 passaram no SHA `609ab45`; o revisor
automático foi pulado.
O teste focado final da GUI passou; os recibos de janela própria KDE/Wayland
clara/escura confirmam navegação Central → Disco, ausência de rolagem horizontal
em 800 × 600, abertura da orientação e acesso à análise antiga por rolagem.
Dados dessa prova visual são sintéticos e não medem o dispositivo físico.

A consulta real somente leitura `./dev run disk health --json` em 05/11 às
06:03 -03 observou ACPI 78 °C com limite passivo 100 °C, RPM indisponível,
PSI CPU 3,65% e I/O 0% em 60 s, 12 avisos NTFS em dez minutos com `/mnt/sdcard`
como candidato, e 6.741 erros de corrupção acumulados no Btrfs sem baseline
do Fôlego para datar a diferença. Os três boots anteriores do diário não
mostraram encerramento nas últimas 40 mensagens de cada um; **a causa é
desconhecida**. `codex-quota-panel.service` não estava na lista de units em
falha/ativação nessa consulta; isso não prova correção, e o owner continua o
SteamZero. O Fôlego não percorre nem repara o volume NTFS, e um único mount
`fuseblk` é apenas candidato. Journal, sensores e baseline ausentes aparecem
como desconhecidos, sem inferência de saúde. Leitor de tela, tacômetro físico,
integridade dos dados e duração longa ainda não foram certificados. Próximo:
observar o painel por horas reais e correlacionar novos eventos com evidência
do owner de cada recurso. Após o push, a unit gráfica existente foi reiniciada
com owner/cgroup conferidos: novo PID **427632**, `active/running`,
`Result=success`. A primeira coleta criou o baseline Btrfs no estado XDG do
usuário com modo 0600. Entrada e Desempenho continuaram `active/running` nos
PIDs **4233** e **4236**. A prova de pixels permanece a das janelas próprias;
o serviço residente ainda não tem evidência de uso prolongado.

## Prévia v0.2.0b5 e registro de design — 05/11/2026

A rodada entregou as melhorias da auditoria de `8033b0f` e a documentação
consolidada. A apresentação pertence a `src/folego/ui`, na branch
`codex/prompt-implantation-20261104` e no [PR #3](https://github.com/Misael-art/Folego/pull/3).
O incremento `9d67aa3` usa os componentes Qt, o snapshot e o posicionamento
KWin existentes. `02ea5d6` sincroniza os testes de remapeamento com a exposição
da janela. O PR é draft e depende do #2. No #2, um job Qt da revisão documental
posterior da b4 está cancelado, com o outro job Qt verde. O CI do SHA da b5 é
independente desses resultados.

O widget lateral mantém cabeçalho e gaveta de ações fora da área rolável.
O conteúdo cabe horizontalmente mesmo com trilho e a última cota fica
acessível por rolagem. O topo tem 120 px a partir de 900 px úteis, com a
marca e a folga em uma coluna, quatro cotas em faixa própria, leituras
agrupadas e controles à direita. Ao remapear, a confirmação só lê geometria
depois que o Qt expõe a janela própria. O fade usa animação com vida própria,
separada do efeito gráfico substituído durante as transições.

Atividade recente separa ação, resultado e horário, com detalhes expansíveis
e diagnóstico integral. Disco, Temporários e Órfãos mostram os estados antes
das tabelas. Desempenho prioriza apps observados, Acessibilidade aproxima
verificação e estado, Opções agrupa preferências e recuperação, e Prompts
quebra títulos longos em até duas linhas, com dica integral.
O [registro de design](DESIGN.md) reúne conceitos, mockups e revisões com
detalhes técnicos, evidências e propostas ainda em aberto.

- **Local.** 228 focados na revisão intermediária, 15 regressões de encaixe
  no código final e `./dev check` final com **1250 passed, 2 skipped** sem Qt
  e **1616 passed, 2 skipped** Qt offscreen. Python 3.14.7 e HOME/XDG privados.
  A primeira suíte completa falhou em dois testes de exposição do widget.
  As tentativas de validação com falhas foram preservadas integralmente
  em `.scratch/dev-tests-reviewed` e não integram as contagens finais.
- **Compositor.** [19 casos KDE/Wayland em janela própria](handoff/validation/design-b5-2026-11-05/README.md).
  Central em 900 × 620 na saída widescreen. Encaixes na área útil 948 × 593,
  laterais 112 × 593 e topo 948 × 120, quatro cotas com badges, atalhos
  recolhíveis e retorno. O teste de topo mediu rolagem zero com atalhos
  abertos. As capturas offscreen complementam o ensaio em 800 × 600.
- **Host.** A GUI PID 4173 saiu pelo item da própria bandeja, com owner e
  identidade conferidos. `./dev setup` instalou a fonte `0.2.0b5` e a unit
  gráfica existente iniciou em PID **155844**, `active/running`,
  `Result=success`, com janela confirmada pelo KWin. Entrada e Desempenho
  mantiveram os PIDs 4233 e 4236. A prova de pixels pertence às janelas de QA.
- **Distribuição.** O SHA `02ea5d650cbd535406359d58507ebf8d0baf40c8`
  passou nos seis jobs de produto do PR, com revisor automático skipped.
  O fonte arquivado conferiu 941 blobs do Git, o wheel 159 arquivos do pacote,
  e os metadados de wheel/sdist conferiram a versão b5. O teste de instalação
  em ambientes descartáveis confirmou CLI sem Qt e preservação do estado
  ao remover a GUI. Artefatos locais em `.scratch/release-b5-ilmYqx`.

A [prévia pública v0.2.0b5](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b5)
foi publicada em 05/11/2026 às 08:21:56 UTC. A tag anotada e a página da
release apontam para `02ea5d650cbd535406359d58507ebf8d0baf40c8`.
Os [três jobs da tag](https://github.com/Misael-art/Folego/actions/runs/41993576302)
passaram antes da publicação. Os quatro downloads públicos foram conferidos
contra os arquivos locais. O primeiro push da branch usou `HEAD` e foi
recusado pelo guard. O refspec da branch registrada passou pelo guard, assim
como a tag aprovada no registro central. O PR mantém a base #2.

| Arquivo | Bytes | SHA-256 |
| --- | ---: | --- |
| `Folego-0.2.0b5-source.tar.gz` | 19.694.640 | `29ab7245f0636d9079cf930e7c1ffac4c31c96835eb4398ab99b9a98f8adf923` |
| `folego-0.2.0b5-py3-none-any.whl` | 457.029 | `e170d83a4a249e539bccc6bd31c1039ede3ee305ed3e2dd8aba5fe19ef0f0928` |
| `folego-0.2.0b5.tar.gz` | 640.463 | `3ef2d88786b89920c5a296242ecda7ebf42315135d014a53e756466d9ce3d83a` |
| `SHA256SUMS` | 281 | `03c2c827b656dde83cbd24c9c0dd35610204005e5dbcdbea540d4a50d3c4f86b` |

Próximo incremento de design: validar toque, leitor de tela e escalas físicas
adicionais. A documentação registra como propostas a largura dos caminhos
longos e a densidade de tabelas com conteúdo realista. O aceite de bateria
física, tacômetro em hardware compatível e uso prolongado continua separado.

## Texto do quadro superior organizado — 05/11/2026

O pedido mencionava um quadro sem nova captura; foi solicitado esclarecimento
e, sem resposta durante a janela de trabalho, adotado explicitamente o quadro
superior da última captura. Owner: `ui/dashboard_tab.py`, na branch/PR #3
atuais. Aceite: separar estado geral dos valores de memória/app, manter alertas
e ação recomendada visíveis, preservar a cópia do diagnóstico e limpar os
valores quando a saúde perde validade, com layout ainda compatível com 800 × 600.

`af3da6f` troca a frase grande por título FÔLEGO + estado e três linhas
alinhadas: Disponível, Em uso e Aplicativo. Explicação, alertas e ação têm
espaços próprios. O sinal integral permanece no tooltip; a cópia recebe as
linhas em texto simples. Os widgets continuam apresentando dados do snapshot,
sem nova coleta ou efeitos de recursos. O fixture Wayland passou a declarar
as fontes sintéticas de memória/swap para exibir um resumo coerente.

`./dev test tests/test_ui_dashboard.py tests/test_ui_layout.py
tests/test_ui_main_window_tabs.py tests/test_ui_console_themes.py
tests/test_ui_transparency.py -q`: **103 passed** na execução final. Uma falha
anterior de coleta ausente foi corrigida mantendo "Coleta indisponível";
o teste de retorno ao widget foi sincronizado com a solicitação enfileirada
e o sinal de término, mantendo a exigência da duração de 260 ms. Houve uma
tentativa intermediária com importação incorreta no teste, corrigida. Logs
dessas falhas foram retidos em `.scratch/dev-tests-reviewed/hero-text-*` e
não contam como gates aprovados. O [recibo e capturas Wayland](handoff/validation/hero-summary-2026-11-05/README.md)
passaram nos oito temas em janela própria; a prova não certifica todas as
escalas físicas nem leitor de tela.

O SHA `af3da6f` passou nos seis jobs de produto do PR #3; revisor automático
skipped. A GUI antiga PID 94795 saiu pelo próprio item Sair do Fôlego da
bandeja, após revalidar o owner D-Bus. A unit ficou inativa com sucesso;
`./dev setup` sincronizou a fonte e a unit existente iniciou novamente em
PID 226852, `active/running`, `Result=success`. Os monitores de entrada e
desempenho mantiveram os PIDs 4501/4502. A nova instância usa o entrypoint do
ambiente gerenciado; o resultado visual medido em pixels é da janela QA,
não uma introspecção do processo residente. Próximo: uso normal do resumo
na Central e revisão do PR empilhado após #2. A tag b4 permanece anterior.

## Cooler junto à temperatura — 04/11/2026

Pedido: monitorar o cooler e mostrar RPM junto à temperatura; o usuário viu
CPU e cooler com apresentação estranha. Owner: `core/sysfs.py` →
`core/collector.py`/`Snapshot` → `ui/compact.py`, na branch canônica e PR #3.
O coletor lê `fan*_input` do hwmon, prioriza rótulo CPU, ignora GPU/disco e
mantém ausência/valor inválido como desconhecido; zero RPM é leitura válida.
Nenhum controle de ventoinha é acionado. O widget flutuante usa uma terceira
linha de duas colunas para ACPI/temperatura e RPM, sem encostar no percentual
de CPU; laterais e topo também exibem a rotação perto da temperatura.

Neste host, `/sys/class/hwmon` e `sensors` mostram somente temperatura `acpitz`
para o sistema, além de GPU/NVMe; não há `fan*_input` nem sensor específico da
CPU. O percentual CPU vem de `/proc/stat`, a leitura ACPI é explicitamente
rotulada e não comprova a temperatura da CPU. O cooler aparece **— RPM**, com
tooltip de indisponibilidade. A [captura Wayland própria](handoff/validation/cooler-monitor-2026-11-04/README.md)
mostra CPU 44%, ACPI 83 °C e — RPM sem quebra ou sobreposição; a janela QA foi
fechada pelo próprio aplicativo. Após o push, a instância residente antiga
PID 4436, confirmada na unit própria, saiu por **Sair do Fôlego** da sua
bandeja. A unit chegou a `inactive/dead`, `Result=success`, e foi iniciada
novamente em PID 94795, `active/running`, usando o entrypoint deste checkout.
Os monitores de entrada/desempenho mantiveram PIDs 4501/4502. A aparência
medida por pixels é da janela QA; a revisão carregada na residente é inferida
da reinicialização após o bootstrap do ambiente, não consultada dentro dela.

`./dev test tests/test_temperature.py tests/test_ui_compact.py -q`: **44 passed**.
`./dev check` sequencial, Python 3.14.7 gerenciado, HOME/XDG privados:
**1250 passed, 2 skipped** headless; **1612 passed, 2 skipped** Qt offscreen.
O hardware real não oferece RPM para aceite físico; os testes do sensor usam
sysfs descartável. Uma primeira rodada de UI falhou por quebra da tabela,
foi corrigida e está retida em `.scratch/dev-tests-reviewed`. Três execuções
antigas concluídas foram movidas integralmente à mesma área, sem exclusão,
para liberar slots de QA.

Código/evidência estão no commit `16fd251`. Uma corrida de stage chegou a
misturar o incremento com `ui/orphans_panel.py` num commit transitório;
o ajuste alheio ficou isolado em `d1fd7a6` e o código do cooler no commit acima.
O diff, a captura e os testes desta tarefa foram revisados. O PR #3 no SHA
`d39ace0` passou nos seis jobs de produto do CI; o revisor automático foi
skipped. Próximo: validar a rotação física numa máquina que exporte tacômetro
e revisar o PR empilhado após #2, sem merge ou release nesta tarefa.

## Controles modernos e navegação da Central — 05/11/2026

Pedidos integrados: modernizar a rolagem e revisar controles destoantes; dar
folga igual aos botões laterais, usar inicial maiúscula nos rótulos, marca
FÔLEGO e retirar Voltar do cabeçalho. Owner: checkout canônico, branch
`codex/prompt-implantation-20261104`, PR #3 empilhado sobre #2. Dependências:
tema central Qt e navegação já existente para o widget. Aceite: 6 px dos dois
lados das abas, marca em caixa alta, retorno por Modo widget/menu funcional,
rolagem vertical/horizontal utilizável e estilos coerentes nos oito temas.

Código em `cb5f16b`: uma receita global para barras de rolagem, com área de
12 px e polegar arredondado de 6 px que ganha destaque no hover/pressão; as
receitas locais de prompts e widget foram removidas. Medidores têm trilho e
preenchimento em cápsula, seletores usam chevrons vetoriais de contraste
claro/escuro e o menu da janela tem alvo de 32 × 32. As abas mostram Central,
Ajustes etc., com margens laterais iguais. A marca visual é FÔLEGO, inclusive
no compacto e na chamada da Central; os identificadores/captions usados pelo
KWin foram preservados. O botão Voltar e seu callback exclusivo saíram;
Modo widget e o menu Posição do widget mantêm a navegação.

Os **111 testes focados** finais passaram em `./dev test` (abas, dashboard,
layout, temas, transparência, hover e prompts), incluindo arraste e teclado
nas barras e os caminhos de retorno após remover Voltar. O
[ensaio KDE/Wayland e a revisão visual](handoff/validation/modern-controls-2026-11-04/README.md)
passaram em janela/HOME/XDG próprios nos oito temas, com captura atual da
Central sem Voltar. Abertura de seletores e do menu final foi nativa; seleção
no popup usa eventos Qt locais. O roteiro agora reconfere posição KWin antes
do clique e aguarda o clamp do widget. Tentativas anteriores que falharam
nessa entrada/saída ficaram preservadas e não contam como jornadas aprovadas.

Uma tentativa local de `./dev check` anterior ao último ajuste aprovou 1247
testes headless, mas perdeu o processo Qt antes do recibo final. O log parcial
e o registro de interrupção permanecem em `.scratch/dev-tests-reviewed`;
não declarar essa tentativa como gate completo. O CI do SHA publicado é a
verificação integral. Os seis jobs de produto da revisão conjunta `d39ace0`
passaram no GitHub; o revisor automático foi skipped. As execuções de
`d1fd7a6` foram canceladas pelo avanço da mesma branch e não são contadas
como aprovadas separadamente.

O primeiro CI de `cb5f16b` encontrou uma regressão real no Ubuntu: o seletor
com nome longo de grupo de processos exigia largura de 826 px. `d1fd7a6`
limita sua dica de conteúdo para permitir encolhimento sem perder a lista de
escolha. Os 46 testes de layout/abas passaram depois disso; o limite de
800 px no teste existente foi preservado. Um commit local temporário incluiu
por engano os arquivos que a outra atividade havia acabado de preparar;
antes de publicar, ele foi dividido com preservação do working tree e do
stage alheio. O commit enviado contém só as duas linhas do seletor. Nenhum
histórico remoto foi reescrito.

Preservação: outra atividade tratou CPU/temperatura/cooler em
README, COMPACTO, collector, snapshot, sysfs, compacto e testes correspondentes.
Esses hunks foram preservados fora de `cb5f16b`/`d1fd7a6`; o stage do compacto e dos
documentos foi seletivo. O owner registrou esse trabalho separadamente em
`16fd251` e `d39ace0`. Suítes locais dessa outra atividade não foram
interrompidas nem rodadas em paralelo com a verificação focada deste lote.
A GUI antiga PID 4436 foi preservada neste lote para não disputar a atualização
do host. A outra atividade concluiu a troca: a unit existente agora está
`active/running`, `Result=success`, PID 94795, iniciada às 00:02:42 de 05/11,
depois das alterações visuais. O KWin confirmou seu widget 280 × 253. A nova
instância usa o ambiente gerenciado do checkout atualizado; a prova de pixels
do cabeçalho/abas continua sendo a janela QA própria. Próximo: inspecionar a
Central residente pelo uso normal e revisar o PR #3 após #2.

## Cantos reais da Central — 04/11/2026

Pedido: a janela aberta da Central continuava quadrada, conforme captura do
usuário. Owner: checkout canônico `codex/prompt-implantation-20261104`, PR #3
empilhado sobre #2. Dependências: pintura Qt da `MainWindow`, alfa da janela
sem moldura no KWin e barra de rolagem da Central. Aceite: quatro cantos com
alfa real inferior a 32, borda central opaca ou com a transparência escolhida,
controles preservados e fluxo Central/widget funcional.

O tema preenchia todo `QMainWindow` como retângulo. `43d95bb` deu à janela
principal um seletor próprio, removeu esse preenchimento retangular e pinta o
fundo em um caminho arredondado com a cor/alfa do tema. O primeiro teste
focado ainda encontrou o canto inferior direito opaco: a barra de rolagem
chegava até ele. A janela passou a reservar 12 px à direita e embaixo para
manter essa barra dentro do contorno. A execução falha ficou preservada em
`.scratch/dev-tests-reviewed/central-rounded-first-failed-20261104` e não
conta como gate aprovado.

Depois do ajuste, `./dev test tests/test_ui_layout.py -q` passou com **9 testes**,
incluindo quatro cantos em fundos opaco e 50% transparente. `./dev check`
sequencial, Python 3.14.7 gerenciado, HOME/XDG privados: **1247 passed,
2 skipped** sem Qt e **1604 passed, 2 skipped** Qt offscreen. O
[recibo KDE/Wayland](handoff/validation/central-rounded-2026-11-04/README.md)
passou em janela própria: quatro cantos transparentes, frame/cliente 900 × 620,
volta ao widget e encaixes. Captura e JSON são sintéticos e versionados. O CI
do SHA `43d95bb` aprovou os seis jobs de produto do PR #3; revisor automático
skipped. `git diff --check` limpo.

Host: a GUI antiga PID 214646 tinha apenas o widget próprio mapeado. Depois de
confirmar bandeja `folego` no mesmo PID e item habilitado **Sair do Fôlego**,
ela saiu pelo evento DBusMenu; a unit existente ficou `inactive/dead`,
`Result=success`, sem sinal manual. `./dev setup` sincronizou o ambiente e a
unit `app-folego@autostart.service` iniciou novamente em PID **312387**,
`active/running`, `Result=success`. O KWin mostra a Central dessa instância em
`(1779,230)`, 900 × 620. Os monitores de entrada e desempenho permaneceram
nos PIDs 6654/6657. A nova instância usa o entrypoint do ambiente sincronizado
com o checkout corrigido; não houve consulta do módulo dentro do processo. A
medição de alfa foi feita na janela QA própria, não diretamente nos pixels da
residente. Nenhum outro serviço ou processo foi interrompido.

PR #3 segue draft e empilhado; b4 publicada permanece na tag anterior. Próximo:
inspeção visual pelo usuário na Central residente e revisão do PR após #2.
Outras escalas físicas e leitor de tela continuam com aceite próprio.

## Prompt de implantação entre diagnóstico e continuação — 04/11/2026

Pedido: incluir no menu **Prompts** o roteiro genérico de implantação escrito
nesta sessão, como segundo modelo, sem substituir o modelo existente de melhoria
pontual. Owner: catálogo único `core/development_prompts.py`; a GUI deriva dele
ordem, texto copiado e contagem. A ordem agora é **Diagnosticar o estado real do
projeto → Implantar o diagnóstico item a item → Continuar de onde o agente
anterior parou**; o menu tem 13 modelos. O novo texto orienta a reconferir o
diagnóstico, coordenar agentes em checkout único, concluir cada incremento com
regressão, gates, handoff, commit, push e PR, e preservar aceites físicos ou
incertos como pendências explícitas. O preâmbulo comum de autorização continua
aplicado; selecionar um título apenas copia, sem executar o pedido.

Base: `7293222`, branch b4 e PR #2 draft, ainda sem merge. Esta alteração usa
branch própria empilhada, `codex/prompt-implantation-20261104`; o PR dela deve
ter a branch b4 como base até que o PR #2 seja integrado. Testes focados
`./dev test tests/test_development_prompts.py tests/test_ui_prompt_panel.py -q`:
**7 passed**, Python 3.14.7 gerenciado, Qt offscreen, HOME/XDG privados.
`./dev test-headless tests/test_development_prompts.py -q`: **3 passed**, sem
Qt. Em sessão KDE/Wayland, painel próprio 480 × 540 mostrou 13 modelos e os
três primeiros na ordem correta; captura em
`.scratch/dev-tests-reviewed/prompt-implantation-20261104/prompt-panel.png`.
O ensaio Wayland verificou apresentação, não clique físico nem área de
transferência de outro aplicativo. A seleção/cópia integral foi exercitada no
teste Qt. Os 20 workspaces de QA ocupam o orçamento atual do wrapper; não
foram apagados para repetir as suítes completas. CI do PR é o gate completo.

O commit `92ecf9f` foi publicado na branch própria e abriu o
[PR #3](https://github.com/Misael-art/Folego/pull/3) como draft, com base na
branch do PR #2. O SHA `92ecf9f6b7c22ab8d8039ac5e11042b16c9f89f8`
passou nos seis jobs de produto do CI (dois núcleo/CLI, dois contratos CLI e
dois Qt offscreen); um revisor automático foi skipped. A GUI residente antiga
PID 6584 saiu pelo item **Sair do Fôlego** de sua própria bandeja, com
`Result=success`. `./dev setup` reconfirmou o ambiente b4 e a unit existente
`app-folego@autostart.service` foi iniciada novamente: PID 214646,
`active/running`, executando o launcher da raiz canônica. O ambiente GUI
carrega os 13 modelos na ordem aprovada. Não houve alteração de outros
serviços, sessão física, tag ou assets da prévia b4.

Próximo: conferir o painel pelo uso físico da instância residente; o ensaio
Wayland isolado já aprovou a apresentação, e os testes Qt aprovaram a cópia.
Revisar o PR #3 após o PR #2, sem promover a b4 a release estável por isso.

## Prévia v0.2.0b4 publicada — 04/11/2026

Pedido explícito desta rodada: resolver a continuidade e publicar a versão mais
atual. Owner: checkout canônico `codex/compact-header-quota-20261103`. O GitHub
não tinha essa branch; ela foi criada pelo fluxo de referência do GitHub a
partir do `main` integrado `3eabb6b`, conferida e avançada por push normal.
O guard de conteúdo aprovou todos os objetos enviados. O [PR #2](https://github.com/Misael-art/Folego/pull/2)
está aberto como draft, com base `main`; não houve merge.

O guard administrativo de tag em `.workspace/workspace.py` exigia apenas
`version.json`, ausente neste projeto. Ele agora lê `pyproject.toml` quando
`version.json` não existe; continua exigindo tag anotada, versão correspondente,
SHA aprovado no registro e commit já publicado na branch registrada. Os 19
testes descartáveis de `.workspace/test_workspace.py` passaram. O registro
central fixou `refs/tags/v0.2.0b4` em
`cc0f8133f66bc437ff839780c3d13207d70110d0` antes do push da tag.

O primeiro CI do PR falhou no Qt offscreen: no Ubuntu, as seis ações coloridas
mediam de 88 a 91 px apesar das colunas iguais. `cc0f813` deixa a grade
distribuir a largura, independente da dica de tamanho de cada botão. O teste
focado passou. Depois da correção, `./dev check` no código final passou:
**1247 passed, 2 skipped** headless e **1602 passed, 2 skipped** Qt offscreen,
com Python 3.14.7 gerenciado e HOME/XDG privados. O ensaio KDE/Wayland final,
em janela própria, aprovou topo `(0,0,948,132)`, laterais `112 × 593`, ações
recolhíveis, retorno flutuante e retorno da Central ao topo; recibo em
`.scratch/dev-tests-reviewed/release-b4-native-20261104/result.json`. As duas
execuções CI do PR no SHA final passaram com seis jobs de produto; o CI da tag
passou com três jobs. As falhas anteriores seguem registradas no GitHub e não
contam como aprovação do SHA final.

A tag anotada remota `v0.2.0b4` aponta para `cc0f813`; o campo de destino da
[release b4](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b4) também
foi fixado nesse SHA. Ela é uma **prerelease**. Os pacotes de
`.scratch/release-b4-current` foram regenerados do SHA da tag: 916 blobs do
arquivo fonte conferidos contra o Git, 157 arquivos de `folego/` no wheel
idênticos aos fontes, metadados b4 em wheel/sdist e CLI do wheel aprovado em
venv isolada. Os quatro downloads públicos foram conferidos por tamanho e
SHA-256; `SHA256SUMS` público é idêntico ao local:

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `Folego-0.2.0b4-source.tar.gz` | 18.924.007 | `c547f11db1a75d806531804a702a59a20cb9072fbbee4f92feec4eb88ec56916` |
| `folego-0.2.0b4-py3-none-any.whl` | 451.029 | `12b97d5d23a84a0fcc22116a21ff174d7b7a1725f5a9ab9600632eac15f9fb4b` |
| `folego-0.2.0b4.tar.gz` | 634.228 | `cb78d63e665fc040d72e795d95016eb14c1809f828d8ba00064839c3a1173197` |
| `SHA256SUMS` | 281 | `9463998dfa242c4150aa544d414f77b9e5637eb9d2f9a21269bb3e4799d984ef` |

A GUI residente do host permaneceu ativa no PID 1674038; não foi reiniciada
por este lote de publicação. Limites: HD/widescreen e outras escalas físicas,
leitor de tela, cruzamento e áudio real de limiares da bateria e observação
longa ainda não têm aceite. O PR permanece draft; revisão e eventual merge são
passos separados. Próximo incremento: validar essas experiências no alvo real
sem perturbar trabalhos em execução. A versão b4 publicada é prévia, não
declaração de estabilidade.

## Barra fora da tela ao voltar da Central — 04/11/2026

Incidente reportado pelo usuário na instância residente: a barra superior
948 × 132 reaparecia em `(604, 368)` na área útil `(0, 0, 948, 593)`, fora do
topo e com a alça de retorno fora da tela. A regra própria `folego-widget` do
KWin ainda tinha `position=604,368`, `positionrule=3`; ao remapear a mesma
janela após visitar a Central, o compositor reaplicava essa posição inicial.
O código anterior conferia apenas se o alvo calculado tinha mudado, então não
reposicionava a barra. Owner: checkout canônico na branch
`codex/compact-header-quota-20261103`. Dependências: controlador de posição
KWin já usado pelo produto e geometria da área útil Qt. Aceite: reabrir o topo
em `(0,0,948,132)`, poder escolher laterais e flutuante pela Central, não perder
clique durante conferência de posição, e deixar o flutuante inteiro na tela.

Commits locais: `b2d189f` reconcilia o encaixe ao exibir a janela e acrescenta
o menu **Posição do widget** na Central e no widget; **Voltar** na Central abre
o flutuante. `7645b26` corrige o booleano enviado por `QAction.triggered` ao
abrir o widget pela bandeja, detectado na primeira instalação do host.
`8f7a42e` confere a posição flutuante com o KWin, limita a janela à área útil
quando sua altura muda e, após remapear uma barra, verifica mudanças tardias
do compositor antes de considerar a posição estável. As correções tardias são
limitadas e ocorrem somente após uma leitura confirmada de divergência. A
escolha de lateral feita durante a conferência é preservada.

Teste focado final `./dev test tests/test_ui_compact.py
tests/test_ui_main_window_tabs.py tests/test_ui_hover_actions.py -q` passou;
após o último ajuste de limpeza de estado, `./dev test tests/test_ui_compact.py
-q` passou. `./dev check` com Python 3.14.7 gerenciado, HOME/XDG privados e
suítes sequenciais: **1247 passed, 2 skipped** headless;
**1602 passed, 2 skipped** Qt offscreen. `git diff --check` limpo.
[Recibo e capturas KDE/Wayland](handoff/validation/dock-remap-2026-11-04/README.md)
confirmam topo 948 × 132 ao voltar da Central, laterais 112 × 593, menu da
Central para esquerda e retorno flutuante. Tentativas nativas intermediárias
encontraram corrida com a conferência de geometria e reposicionamento tardio;
foram preservadas em `.scratch/dev-tests-reviewed`, não somadas ao aceite.

Host: a GUI original PID 1163759 era a unit transitória do launcher. Ela foi
encerrada pelo item **Sair do Fôlego** da sua própria bandeja, sem sinal manual.
Uma abertura por `gtk-launch` caiu no escopo do Codex; essa instância temporária
foi encerrada pelo mesmo item, e a aplicação passou a ser iniciada pela unit
existente `app-folego@autostart.service`. A primeira tentativa nessa unit
exibiu a falha do booleano da bandeja; depois da correção, o PID 1591351 foi
encerrado pelo próprio menu. `./dev setup` sincronizou a revisão final e a
unit foi iniciada novamente: PID **1674038**, `active/running`, `Result=success`.
O item da bandeja abriu o widget flutuante; KWin confirmou `(604,331)`,
280 × 256,3, inteiro na área útil 948 × 593. A Central foi ocultada pelo menu
da própria aplicação e o widget ficou visível. Os monitores de entrada e
desempenho permaneceram ativos nos PIDs 6593/6597. Nenhum outro processo ou
serviço foi interrompido.

Limites: a instância residente final teve a abertura flutuante conferida no
KWin; os cliques de encaixe/retorno da revisão final foram exercitados na
janela de QA própria, não na instância residente. HD, widescreen e outras
escalas no compositor físico seguem sem aceite. O remoto não contém esta
branch nem PR. O push normal de `8f7a42e` foi recusado pelo guard local:
“criação, exclusão ou destino de branch fora da continuidade registrada”. Não
contornar o guard. Próximo owner: criar a branch remota pelo fluxo oficial,
conferir base/SHA, enviar por push normal, abrir/reutilizar PR e aguardar os
checks. Release depende dos gates e artefatos do SHA elegível; pacotes b4
locais são de revisão anterior.

## Monitoramento de bateria — 04/11/2026

Pedido autorizado: percentual por cor (verde, amarelo, laranja, vermelho),
toques nas passagens de 75%, 50% e 25%, aviso recorrente a cada minuto em 10%
ou menos e estimativa de tempo restante quando comprovável. Owner: checkout
canônico, branch `codex/compact-header-quota-20261103`. Dependências: leitura
somente de `/sys/class/power_supply`, coletor existente, worker de avisos e
componentes do widget/Central. Critérios de aceite: leitura inválida/antiga
não mostra percentual nem produz aviso; descarregamento cruza uma faixa de
cada vez, sem repetição acidental; barra superior conserva 132 unidades com
quatro cotas e laterais conservam rolagem/ações acessíveis.

Código nos commits locais `ca93ef3` e `e00b86a`: `BatteryInfo` no snapshot,
leitura da ABI do kernel com qualidade de fonte, estimativa nativa ou por
energia/potência (ou carga/corrente), estado puro de limiares e quatro melodias
curtas no worker de áudio existente. O percentual do widget fica verde de
51–100 (inclusive 75), amarelo de 26–50, laranja de 11–25, vermelho até 10.
O primeiro valor de descarga acima de 10 estabelece referência silenciosa;
em 10 ou menos há aviso inicial e depois a cada 60 s de observação válida.
Carregamento, leitura perdida ou pausa não emitem sons de descarga. A Central
mostra o valor em texto e a estimativa quando há dados. As opções permitem
testar os quatro toques e o interruptor de som existente também os governa.
Fonte da semântica de `capacity`, `status`, energia/carga e tempo:
[documentação da classe power_supply do Linux](https://cdn.kernel.org/doc/html/latest/power/power_supply_class.html).

Validação focada final: `./dev test tests/test_ui_main_window_tabs.py
tests/test_ui_compact.py tests/test_battery.py -q` passou. `./dev check`
final, Python 3.14.7 gerenciado, HOME/XDG privados e suítes sequenciais:
**1247 passed, 2 skipped** headless; **1594 passed, 2 skipped** Qt offscreen.
`git diff --check` limpo. A primeira tentativa do gate falhou porque o teste
antigo esperava exatamente sete melodias; a asserção foi atualizada para exigir
que todas as 11 sejam distintas, curtas e suavizadas. Essa tentativa não conta
como aprovada. [Recibo e capturas KDE/Wayland](handoff/validation/battery-2026-11-04/README.md)
confirmam laterais 112 × 593 e topo 948 × 132 com percentual/estimativa
sintéticos, quatro cotas e ações recolhíveis. A primeira tentativa nativa
detectou 17 unidades excedentes no topo; após colocar a bateria junto das
métricas, a repetição integral passou com `scroll_max=0`. A falha foi preservada.

O leitor real deste host retornou `ok`, estado `Not charging` e sem estimativa;
portanto os cruzamentos de limiares e a acústica não foram observados numa
descarga real. Não há prova nativa de HD/widescreen, outras escalas, leitor de
tela ou horas de monitoramento. Múltiplas baterias ficam em estado desconhecido
até haver uma regra de agregação comprovada. `./dev setup` sincronizou o
ambiente GUI; a GUI residente já estava `inactive/dead` e assim permaneceu.
Os monitores de entrada/desempenho permaneceram ativos nos PIDs 6593/6597;
nenhum recurso do usuário foi alterado para criar uma descarga de teste.

O remoto segue sem a branch e sem PR desta linha. O push normal de `ca93ef3`
foi recusado pelo guard local: “criação, exclusão ou destino de branch fora da
continuidade registrada”. Não contornar o guard. Próximo owner: resolver a
criação da branch remota pelo fluxo oficial, conferir base/SHA, enviar os commits
por push normal, abrir/reutilizar PR e aguardar gates remotos. Release depende
de versão, artefatos e notas do SHA elegível e autorização vigente; os pacotes
b4 locais são de SHA anterior e não representam esta revisão. A GUI residente
pode ser aberta pelo usuário para verificar o monitoramento real; não foi
reiniciada durante a QA para preservar o estado encontrado.

## Barra superior fina e ações recolhíveis — 04/11/2026

Pedido aprovado após mockup: folga primeiro à esquerda, depois cotas de IA/CLI,
métricas sem intercalar cotas, teclado/menu na ponta direita com Pausar abaixo;
seis atalhos coloridos recolhíveis também nas barras esquerda, direita e
superior. Owner: checkout canônico, branch
`codex/compact-header-quota-20261103`. Dependências: os mesmos componentes Qt,
observações de cota e geometria KWin existentes; nenhum novo grant ou efeito
de recurso. Aceite: topo mais baixo sem corte de quatro cotas com badges,
atalhos revelados/recolhidos por hover nos três encaixes e retorno funcional.

Em largura útil a partir de 900, a barra superior tem 132 unidades lógicas de
altura (antes 190 em 948). O cabeçalho, indicador principal, cotas, leituras e
três controles à direita são reorganizados numa faixa compacta; as margens
internas do medidor e das métricas são reduzidas só nesse modo. A alça de
retorno fica no centro da borda superior, estável durante a animação dos
atalhos. Os seis botões começam recolhidos em qualquer encaixe, abrem em 140 ms
ao entrar com o ponteiro e se recolhem após sair; nas laterais, o conteúdo
continua rolando separadamente dos botões. Larguras abaixo de 900 mantêm o
arranjo superior em duas linhas e 190 unidades de altura.

Validação da fonte: `./dev test tests/test_ui_compact.py
tests/test_ui_hover_actions.py -q` **35 passed**. `./dev check` final com Python
3.14.7, HOME/XDG privados e perfis sequenciais: **1242 passed, 2 skipped**
headless; **1586 passed, 2 skipped** Qt offscreen. `git diff --check` limpo.
Testes Qt simulam áreas úteis de 948 × 593, 1920 × 1080 e 2560 × 1080.
[Recibo e capturas KDE/Wayland](handoff/validation/top-hover-2026-11-04/README.md)
confirmam 948 × 132 no topo, quatro cotas com badges sem rolagem mesmo com
atalhos abertos, hover físico de entrada/saída nas três barras e retorno ao
compacto. As tentativas nativas anteriores pararam por sobreposição do Plasma
ao alvo do ponteiro e pela alça superior que mudava de posição; foram
preservadas e não contam como aceites. Uma suíte focada falhou por observações
reais sobrepondo dados sintéticos após reexibição da faixa; o teste passou a
isolar o coletor sintético e o gate final passou. O primeiro teste da altura
de 130 detectou corte; a versão de 132 com margens próprias eliminou a rolagem
superior de quatro cotas.

Limites: a sessão física só cobre 948 × 593, sem QA de gesto real de scroll
lateral, outras escalas/monitores, áudio, leitor de tela ou soak. HD/widescreen
seguem simulados no Qt offscreen. Código, testes, documentação e capturas:
commit local `a2b2d53`. `./dev setup` sincronizou o ambiente GUI; o entrypoint
importa `src/folego/ui/compact.py` deste checkout e calcula topo 948 × 132.
A GUI residente já estava encerrada às 08:33, antes da instalação; não foi
reiniciada para preservar esse estado. `app-folego@autostart.service` continuou
`inactive/dead`, `Result=success`, sem outra GUI própria mapeada. Os monitores
de entrada/desempenho permaneceram ativos nos PIDs 6593/6597; Modo Desempenho
seguia `paused=false`, sem disjuntor ou falhas, com 21 eventos. A nova GUI foi
exercitada somente na janela de QA isolada; não há prova visual da instância
residente desta revisão.

O remoto continua sem a branch `codex/compact-header-quota-20261103` e sem PR.
O push normal de `a2b2d53` foi recusado pelo guard local por criar branch fora
da continuidade registrada. Nenhum push, PR, tag, release ou merge ocorreu;
não contornar o guard. Próximo passo: owner criar a branch remota pelo fluxo
oficial, conferir base/SHA, push normal, PR/CI; só então avaliar nova versão,
artefatos/notas e elegibilidade de release. Os pacotes locais b4 anteriores
não representam esta revisão. Depois validar a barra superior na GUI
residente e em outras resoluções/fatores de escala físicos.

## Alinhamento, cantos e cotas nas barras — 04/11/2026

Owner: checkout canônico, branch `codex/compact-header-quota-20261103`.
Dependências: componentes Qt existentes, cotas confirmadas e geometria da
área útil informada pelo compositor. Aceite do incremento: grip de retorno na
borda externa de cada lateral, cantos realmente recortados, métricas alinhadas
na direção da barra, quatro cotas alcançáveis sem serem cobertas pelas ações e
recomposição do topo para Steam Deck, HD e widescreen.

O grip esquerdo agora fica em `x=0`, o direito em `largura-16`, e ambos terminam
antes das seis ações fixas. As leituras de RAM, CPU, temperatura, swap, tmpfs e
espaço livre se alinham à esquerda ou à direita conforme o lado; o scroll fica
na borda interna. A superfície é pintada dentro de um caminho arredondado e a
janela recebe máscara com o mesmo raio. O topo usa duas linhas na área útil
de 948 × 593 e uma linha de informação em larguras a partir de 1200; a área
de leitura pode rolar, com ações fixas abaixo. Altura do topo curto: 190.

Validação: `./dev test tests/test_ui_compact.py tests/test_ui_ai_quota_rings.py
tests/test_ui_hover_actions.py tests/test_ui_desktop_shortcuts.py -q`:
**47 passed**. `./dev check`, Python 3.14.7, HOME/XDG privados, perfis
sequenciais: **1242 passed, 2 skipped** headless e **1583 passed, 2 skipped**
Qt offscreen; `git diff --check` limpo. Os testes Qt cobrem as áreas úteis
948 × 593, 1920 × 1080 e 2560 × 1080 com quatro cotas. [Recibo e capturas
KDE/Wayland](handoff/validation/dock-adaptive-2026-11-04/README.md) confirmam
na área real 948 × 593 ambas as laterais 112 × 593, topo 948 × 190, grip na
borda externa, alfa transparente nos quatro cantos, última cota após rolagem,
ações sem sobreposição e retorno/saída pelo próprio controle. Uma tentativa
anterior de `./dev check` falhou porque o teste de tema procurava a cor na
folha de estilos após a pintura ter passado para o widget; o teste corrigido
confere o pixel renderizado. Essa tentativa não é gate aprovado.

Limites: HD e widescreen foram simulados no Qt offscreen, sem compositor real
nessas resoluções. A rolagem foi posicionada por código, sem gesto físico;
não há novo aceite de leitor de tela, áudio, outros fatores de escala ou uso
prolongado. Código, documentação e evidência: commit local `4e7be98`.

Instalação no host: `./dev setup` reutilizou o ambiente GUI e o entrypoint
continua apontando para `src/folego/ui/compact.py` deste checkout. Antes da
troca, a única janela própria mapeada era o widget à direita, sob
`app-folego@autostart.service`, PID 84943, UID 1000 e starttime 149690.
`performance auto-off --json` pausou temporariamente o fechamento automático.
Após revalidar unit, PID e comando, o item **Sair do Fôlego** da bandeja desse
processo foi acionado; a unit ficou `inactive/dead`, `Result=success` e o PID
saiu. A unit própria foi iniciada novamente como PID 270899, `active/running`.
Pelo menu da bandeja do novo PID, o widget foi exibido e seu controle esquerdo
foi acionado após validar janela, owner e alvo do ponteiro. O KWin confirmou a
barra direita em `(836, 0, 112, 593)` (valores lógicos arredondados), como
antes da troca. Os monitores de entrada/desempenho permaneceram ativos com os
mesmos PIDs 6593/6597. `performance auto-on --json` restaurou `paused=false`,
disjuntor vazio, zero falhas e histórico de 17 eventos. Nenhum outro app,
serviço ou sessão foi parado. A revisão carregada pelo processo é inferida do
entrypoint e do reinício posterior ao setup; não foi consultada dentro dele.

Próximo passo: publicação da branch, PR e release dependem do guard remoto
descrito abaixo, sem autorização de merge. O comportamento visual em outros
monitores e fatores de escala ainda precisa de verificação nativa.
Após o commit de passagem `28385cb`, `git ls-remote --heads` continuou sem
essa branch, `gh pr list --head` retornou vazio e o push normal foi recusado
pelo guard local por criar branch fora da continuidade registrada. Nenhum
push, PR, tag ou release b4 foi criado; não contornar o guard.
Prévia local em `.scratch/release-b4-responsive`: wheel e sdist b4 gerados
offline; os 156 arquivos `folego/` do wheel coincidem byte a byte com as fontes.
O wheel foi instalado sem dependências numa venv descartável própria e
`python -I -m folego --help` passou. O arquivo fonte sai de `git archive` do
commit final; `SHA256SUMS` dos três pacotes foi conferido. Artefatos permanecem
locais e precisam corresponder ao SHA elegível quando a publicação for possível.

## Refinamento das barras adaptativas — 04/11/2026

Pedido mais recente: a barra encaixada continuava larga e apenas transportava
o layout compacto. Owner: o checkout canônico, branch
`codex/compact-header-quota-20261103`. Dependências: layout Qt existente,
observações de cota já confirmadas e posicionamento do próprio widget via
KWin; sem novo grant ou efeito sobre recursos. Aceite nesta saída: laterais
estreitas com indicador principal centralizado, estado/métricas/espaço livre
em coluna, pausa abaixo da coleta, cotas positivas ordenadas e menores que o
indicador principal, seis ações individuais na base, cantos arredondados;
topo organizado na largura útil, retorno funcional e dados sem recorte.

As laterais passaram de 180–220 para 112–128 unidades lógicas conforme a tela.
O cabeçalho e as métricas se rearranjam para a largura disponível; o indicador
de saúde mantém 68 unidades e os anéis de cota passam a 42 nas laterais. Ações
ficam em coluna visível no rodapé, ou numa linha no topo. Espaçamentos,
tipografia e aviso de espaço livre foram ajustados para caberem junto das
duas cotas de demonstração na saída menor. A barra de rolagem só aparece se
o conteúdo exceder a altura. Badges sem entregas ou resgates confirmados não
reservam altura. O efeito de chegada da cota é removido após a animação, o que
também permite que a composição aninhada apareça na captura do widget.

Validação: teste focado **38 passed**; `./dev check` final, com Python 3.14.7
gerenciado e HOME/XDG privados, **1242 passed, 2 skipped** headless e **1574
passed, 2 skipped** Qt offscreen. [Recibo e capturas KDE/Wayland](handoff/validation/dock-adaptive-2026-11-04/README.md)
confirmam direita/esquerda 112 × 593, topo 948 × 142, duas cotas inteiras,
seis ações acessíveis e retorno à posição anterior. Uma tentativa do gate
combinado foi interrompida após a suíte headless; ela não foi contada como
aprovada. O primeiro ensaio nativo desta revisão falhou no alvo do ponteiro;
a repetição integral passou. Outras escalas/saídas, leitor de tela, som real e
soak permanecem sem aceite. O remoto ainda não contém esta branch nem PR;
publicação continua sujeita ao guard local descrito abaixo.

Commit de código e evidência: `34ed8d4` (local). A GUI do host estava na unit
`app-folego@autostart.service`, PID 6531, com apenas o widget próprio mapeado;
o Modo Desempenho tinha `paused=false`, disjuntor vazio e 17 eventos no histórico.
`performance auto-off` confirmou a pausa temporária. Após conferir unit, PID,
UID, comando e starttime 8362, o item **Sair do Fôlego** da bandeja pertencente
à mesma GUI foi acionado. O PID saiu e a unit ficou `inactive/dead`, com
`Result=success`; nenhum sinal manual foi enviado. `./dev setup` reutilizou o
ambiente GUI sem alterar dependências. A unit própria foi reiniciada: PID
84943, `active/running`, nova bandeja do mesmo PID e widget compacto visível.
O código instalado no ambiente gerenciado aponta para a fonte desta branch;
como não houve consulta de revisão dentro do processo, a revisão carregada é
inferida do início posterior ao setup e do entrypoint, não medida diretamente.
Os monitores de entrada e desempenho permaneceram ativos nos mesmos PIDs
6593/6597. `performance auto-on` restaurou `paused=false`, disjuntor vazio e
17 eventos. O encaixe da borda não persiste entre reinícios, logo o widget
residente reabriu no modo compacto; a nova barra encaixada foi exercitada na
janela própria da validação, sem mover o ponteiro da sessão de trabalho para
reencaixar a instância residente. Nenhum outro serviço, app ou sessão foi parado.

## Prévia b4 instalada no host — 04/11/2026

Pedido explícito: atualizar a aplicação neste host. O checkout estava limpo em
`221e7ca819f653fa8cd52ee16beb285b334e91e6`; a instalação local já tinha
metadados `0.2.0b4` nos ambientes GUI/headless, mas os processos residentes
tinham sido iniciados antes da atualização. Antes da troca, início com a sessão
estava ativo, `folego-performance.service` tinha `paused=false`, sem disjuntor,
e histórico com 16 resultados; a revisão `accessibility.activate` para toque
(`58176bdf86c94e759e43f661630c5ce8`) seguia pendente. GUI e monitores
próprios tinham PIDs 5889, 5936 e 5944. Carga e espaço foram conferidos; não
houve instalação global nem alteração de grant.

`performance auto-off --json` confirmou a pausa temporária. O item habilitado
**Sair do Fôlego** da bandeja DBusMenu foi acionado depois de confirmar que o
owner da bandeja, PID 5889 e starttime 6295 pertenciam à GUI própria. A unit
da janela ficou `inactive/dead`, `Result=success`, e o PID desapareceu sem
sinal manual. Apenas `folego-performance.service` e
`folego-accessibility.service` foram parados; ambos ficaram inativos e seus
PIDs antigos saíram. A revisão pendente manteve o mesmo ID.

`./dev setup` sincronizou o ambiente GUI b4 usando o lockfile existente. As
duas units próprias e depois a unit gerada `app-folego@autostart.service`
foram iniciadas, sem habilitar nova automação. Na verificação inicial após a troca,
as três estavam `active/running`, `Result=success`, com PIDs novos 747308
(entrada), 747571 (desempenho) e 747850 (GUI). Os entrypoints apontam para o
ambiente gerenciado b4; isto sustenta a inferência de que os processos novos
carregaram b4, sem uma consulta de versão dentro de cada processo. A bandeja
registrada pertencia ao PID 747850 e mostrava telemetria atual. Pelo item
próprio **Mostrar controle compacto**, abriu-se uma superfície KWin
`Fôlego — widget` de 280 px, sem tocar em outras janelas. `performance auto-on`
restaurou `paused=false`; disjuntor vazio e histórico ainda com 16 resultados.
`startup status` permaneceu ativo, unit de entrada active/enabled e
`effects_authorized=false`. O monitor de entrada ficou em observação, com
baseline 5 e política de efeito desligada; a revisão durável de toque continua
pendente. Nenhum outro app, agente ou serviço foi encerrado e a sessão gráfica
não foi reiniciada.

Observação posterior, que substitui o estado da GUI no parágrafo anterior:
`app-folego@autostart.service` encerrou às 05:10:14 com código 0 e sem erro no
jornal; a causa do encerramento não foi observada. Às 05:10:22, o lançador
`~/.local/share/applications/folego.desktop` iniciou outra instância própria,
PID 761910, sob a unit transitória
`app-folego@6e32f6b0ccac441d959b5ba76aabf7bc.service`, que ficou
`active/running`. Bandeja e superfície `Fôlego — widget` pertencem a esse PID.
Uma única tentativa de iniciar a unit de autostart depois disso saiu com código
0 e informou que a instância 761910 já controlava o aplicativo; nenhuma janela
duplicada foi criada. Os monitores continuam ativos com PIDs 747308/747571.
Não atribuir a primeira saída a crash ou ação do usuário sem evidência.

Validação: estados do systemd, owner da bandeja, título/geometria nativos da
janela, metadados b4 nos dois ambientes, preferência de inicialização,
automação restaurada e ID da revisão foram conferidos no host. O `./dev check`
de b4 aprovado no lote anterior cobre 1242 testes headless e 1574 Qt, com 2
skips em cada perfil; não foi repetido para esta troca sem alteração de código.
Não há novo aceite de clique físico, múltiplas saídas/escalas, áudio real,
leitor de tela ou soak. A branch remota continua ausente; PR e release b4
continuam pendentes conforme a seção seguinte.

## Widget encaixável e prévia b4 local — 03/11/2026

Pedido explícito: bordas escuras com seta ao passar o mouse, barra vertical
direita/esquerda, barra horizontal superior, reorganização dos controles,
transição suave, testes, commit, PR e release. Owner da implementação: este
checkout único, branch `codex/compact-header-quota-20261103`, commit
`18da024` sobre `93906da`. A versão em `pyproject.toml` e `uv.lock` é
`0.2.0b4`. O commit inclui código, testes, documentação, capturas sintéticas e
notas da prévia. A GUI residente instalada no host não foi reiniciada.

O widget usa as mesmas seções nas quatro formas. As bordas esquerda/direita e
superior mostram faixa de dois tons e seta no hover. As laterais ocupam a altura
útil, ordenam as cotas em coluna, põem o rodapé na base e permitem rolagem; o
topo ocupa a largura útil em uma ou duas linhas. O cálculo usa
`availableGeometry()` para respeitar painéis informados pelo desktop. Em X11,
a geometria anima por 260 ms. No KDE/Wayland, o worker consulta a posição real
da própria janela pelo KWin, solicita a geometria final uma vez, confirma a
posição e faz o conteúdo reaparecer suavemente. Falha ou unicidade desconhecida
bloqueia o encaixe; resultado incerto não dispara repetição automática.
Retornar restaura a posição original confirmada. O modo não persiste ao reiniciar.

Validação final da fonte b4: `./dev test tests/test_ui_compact.py
tests/test_desktop_tools.py -q` **30 passed**; `./dev check` com Python 3.14.7,
HOME/XDG privados e perfis separados: **1242 passed, 2 skipped** headless e
**1574 passed, 2 skipped** Qt offscreen, diff check aprovado. QA na sessão
KDE/Wayland real, janela/dados/áudio próprios: direita `(728, 0, 220, 593)`,
esquerda `(0, 0, 220, 593)`, topo `(0, 0, 948, 118)`, retorno exato a
`(20, 120, 280, 185)`, temas claro e escuro, saída explícita. [Recibo e
capturas](handoff/validation/dock-widget-2026-11-03/README.md). A primeira
tentativa nativa de retorno revelou que o Qt informava `(0, 0)` no Wayland;
a consulta ao KWin corrigiu o erro, e uma rodada posterior passou. Duas
tentativas anteriores de `./dev check` falharam em testes sem interface fora do
incremento (prazo variável do backup e resultado intermitente da supervisão de
entrada); seus workspaces `run-aep92j_i` e `run-f5v8r38f` foram preservados e
não contam como gates verdes. O teste de entrada passou isolado, as duas suítes
passaram completas separadamente e o `./dev check` final passou sem mudar
limites. Workspaces concluídos e revisados foram movidos integralmente para
`.scratch/dev-tests-reviewed` para respeitar o teto; nenhum payload foi apagado.

Prévia local: `.dev/bin/uv lock --offline` avançou só a versão do pacote;
`.dev/bin/uv build --offline --out-dir .scratch/release-b4` gerou wheel e sdist.
Os **156** arquivos de `folego/` no wheel correspondem byte a byte aos fontes.
O wheel foi instalado sem dependências numa venv descartável própria, e
`python -I -m folego --help` e metadados `0.2.0b4` passaram. Os artefatos
ficam em `.scratch/release-b4`, fora do Git. O arquivo fonte completo de um
commit exato foi gerado por `git archive`, com 989 entradas e sem `.dev` ou
`.scratch`; `SHA256SUMS` passou para os três pacotes. O arquivo fonte e os
hashes precisam ser regenerados do SHA desta passagem antes da publicação.
A tag e a conferência remota dependem da branch publicada; nenhuma tag foi
criada agora.

Publicação pendente: em 03/11 a branch remota ainda não existia. O guard
`/home/misael/Projects/.workspace/workspace.py prepush` recusa criar branch
remota por push. `git push -u origin codex/compact-header-quota-20261103`
foi recusado novamente após os commits locais, sem publicar dados. O owner
precisa criar no GitHub a branch
`codex/compact-header-quota-20261103` a partir do `main` integrado; então
confirmar base/SHA, fazer push normal, abrir PR, conferir CI, criar tag da
revisão elegível e publicar a prerelease b4 com os artefatos e notas preparados.
Não contornar o guard nem presumir PR/CI/release publicados. A release foi
autorizada pelo usuário neste lote, mas ainda não aconteceu. Sem merge
autorizado. Aceites físicos, outras escalas/saídas e soak continuam abertos;
o Qt offscreen e a sessão de QA não os substituem.

## Cabeçalho compacto e cotas disponíveis — 03/11/2026

O PR #1 foi integrado antes deste lote: `main` local/remoto estava limpo em
`3eabb6bb8d783a458fa1694bb911c71ab95dbd9f`. O novo incremento está na
mesma raiz canônica, branch `codex/compact-header-quota-20261103`, commit de
código `c3274fec9950d450a93abfd954637b515ea94426`. A GUI b3 residente no
host não foi reiniciada nem substituída; a mudança foi exercitada numa janela
própria com dados sintéticos, sem interromper supervisores ou agentes.
O commit de passagem é `2508ecc4cc638d025aa451c55c21ac675d7b3af5`.
O working tree estava limpo após os dois commits.

O cabeçalho do widget de 280 px tem marca em Noto Sans, teclado e seta unidos,
e ícone da Central com seta para ocultar, sair e consultar todas as contas.
A faixa mostra somente cotas positivas confirmadas, da maior porcentagem
disponível para a menor; empate tem ordem estável. A conta padrão é usada quando
elegível, senão aparece uma conta verificada do provedor, com clique e painel
coerentes. Zero e desconhecido ficam fora da faixa, mas continuam distintos no
menu. Expiração retira o indicador imediatamente; uma nova cota entra com
animação curta quando o estilo Qt permite. Reabrir o widget não repete a
descoberta. O som existente de reposição só toca numa transição confirmada pelo
monitor; primeira leitura, falha e data de reset vencida não o disparam.

Validação final do código: `./dev check` com Python 3.14.7 gerenciado, perfis
separados e HOME/XDG privados: **1241 passed, 2 skipped** headless e **1570
passed, 2 skipped** Qt offscreen. Teste focado de ordenação, conta alternativa,
retorno e animação: **7 passed** após a última revisão do teste. QA em
KDE/Wayland real, janela e HOME/XDG/áudio próprios: oito casos aprovados,
incluindo Central/Voltar, três combinações de tema/transparência, ocultação e
retorno de cota, hover e clique nativos no indicador, e saída pelo menu.
[Captura e recibo](handoff/validation/compact-header-quota-2026-11-03/README.md).
O cliente de IA foi interceptado em memória; nenhum som real nem conta pessoal
foi usado como fixture.

A primeira tentativa visual falhou no clique do menu após o widget crescer sob
o ponteiro; registro em `.scratch/dev-tests/run-header-quota-20261103`. A
segunda passou após estabilizar o drawer antes desse clique. A execução final
após a última revisão do código também passou, com captura/recibo publicados no
link acima. Uma execução de
`./dev check` foi interrompida antes de registrar o resultado Qt quando houve
uma nova mensagem do usuário; seu workspace `run-2iu_gd3o` permanece preservado
e não conta como gate. O headless dessa tentativa tinha recibo verde; a suíte
Qt foi repetida e aprovada. Workspaces concluídos com recibo e runner ausente
foram movidos integralmente a `.scratch/dev-tests-reviewed` para respeitar o
teto de 20, sem apagar payloads nem alterar limites.

Limites: a captura e o Qt offscreen não certificam leitor de tela, clique físico
em todos os monitores/escalas, áudio real nem uso prolongado. Os aceites de
entrada, retenção de temporários e Modo Desempenho abaixo seguem abertos.
Publicação pendente: `git push -u origin codex/compact-header-quota-20261103`
foi recusado pelo guard `.workspace/workspace.py prepush`, que bloqueia criar
branches remotas por push mesmo após registrar a branch de continuidade. A
branch remota ainda não existe; nenhum PR ou CI deste incremento foi criado ou
observado. Os commits e a evidência estão preservados localmente. O owner deve
criar a branch remota de mesmo nome a partir do `main` integrado, pelo fluxo
oficial do GitHub; depois confirmar SHA/base, enviar os commits sem forçar,
abrir o PR e observar os checks.
Após integração, reiniciar o
Fôlego pelo fluxo do próprio aplicativo para testar a nova faixa com contas
reais, sem usar credenciais como fixtures nem presumir que uma data de reset
confirma cota. Não gerar release por este ajuste visual isolado.

## Instalação no host e aceites ainda pendentes — 03/11/2026

Antes da instalação, a GUI e as units próprias estavam ativas no ambiente
`0.2.0b2`; início com a sessão habilitado e Modo Desempenho automático sem
pausa/disjuntor. A revisão pendente `accessibility.activate` foi preservada.
Para evitar fechamento durante a troca, `performance auto-off --json` pausou o
supervisor e o histórico continuou em nove registros após um ciclo. A GUI antiga
foi encerrada pelo item **Sair do Fôlego** da sua própria bandeja DBusMenu,
após conferir PID 8370, starttime 18115, owner e item habilitado. Sua saída foi
acompanhada; nenhum sinal manual foi enviado. Somente
`folego-performance.service` e `folego-accessibility.service` foram paradas.

`./dev setup` sincronizou a GUI de b2 para **b3**; a consulta
`./dev run startup status --json` sincronizou a CLI headless para b3. As duas units próprias foram
reativadas, seguidas da unit gerada `app-folego@autostart.service`; os três
serviços ficaram `active/running`, sem reinício automático e com novos PIDs
811491, 809642 e 814766, respectivamente. A GUI nova registrou uma bandeja
própria no Wayland e 11 superfícies consultáveis; `importlib.metadata` em ambos
os ambientes confirma `0.2.0b3`. Não há diferença em `src`, `pyproject.toml`
ou `uv.lock` entre a tag b3 e a branch instalada. `performance auto-on --json`
restaurou `paused=false`; disjuntor vazio, histórico com nove registros.
`startup status` confirma preferência/autostart ativos e unit de entrada
`active/enabled`, sem novo grant de efeito. Nenhum outro app, agente ou serviço
foi encerrado; a sessão gráfica não foi reiniciada.

O host está pronto para testar a prévia instalada. A instalação e a inspeção
da bandeja/superfícies não substituem os aceites seguintes:

| Pendente | Estado observado e prova necessária |
| --- | --- |
| Retenção real de temporários | O inventário **atual** do host mostrou 3 runs `complete` e 0 retidos; os 192 runs e cinco leituras `/proc/environ` negadas pertencem à inspeção anterior. Revalidar identidade, término, consumidores e referências de cada candidato no ato. Sem essa prova, preservar origem e payload. |
| Entrada física e acessibilidade | Supervisor atual em `waiting`, backend KWin, baseline 5, dois bloqueios, zero erro e zero operação ativa na consulta; uma revisão durável `accessibility.activate` segue pendente. Toque FTS3528 não estava disponível; reconciliar o ID, sem repetição cega, e testar toque/leitor de tela com hardware e sessão própria. |
| Desktop e interação | Central/Desempenho/Opções foram vistas anteriormente em janelas próprias Wayland; a GUI b3 registra bandeja e superfícies agora. Faltam arraste e cliques físicos sobre o fluxo atual, login/SDDM, logout, suspend/resume, dock, Steam e Orca em janela de QA que não interrompa trabalho. |
| Modo Desempenho | Regras automáticas e unit ficaram como antes da instalação. Os 225 s de observação anterior não provam horas reais; fazer soak contínuo da fonte b3 com orçamento, duração e alvos descartáveis próprios, incluindo foco, áudio, downloads, arquivos de projeto, agentes, carência e disjuntor. |
| Gate local | O gate histórico da b3 teve uma falha de deadline preservada; o novo incremento passou `./dev check` com 1241/1570 testes aprovados (2 skips por perfil) após revisão manual e preservação integral dos workspaces concluídos. O CI deste novo SHA ainda precisa ser observado após push. |

Próximo: executar esses aceites no alvo apropriado, preservando o diário e as
políticas atuais. A prévia publicada não é aceite físico ou produto estável.

## Prévia v0.2.0b3 publicada — 03/11/2026

Pedido explícito de release: `pyproject.toml` e `uv.lock` avançaram juntos para
`0.2.0b3`; commit/tag `172bbc1f5837fbcd3c7e00ec614738e52dda7397`.
[Release v0.2.0b3](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b3)
publicada em 03/11/2026 19:37:39 UTC como **prerelease**, com o PR #1 ainda
draft e sem merge **naquele momento**; o PR foi integrado posteriormente em
`main` no SHA `3eabb6b`. A versão b2 e sua tag permanecem imutáveis. O CI do commit
teve seis jobs de produto aprovados. Na referência da tag, nove checks success
(incluindo os do PR e os três novos do tag), dois revisores skipped e nenhum
check ativo ou falho na consulta final.

`uv lock --offline` alterou apenas a versão do pacote; `uv build --offline`
gerou sdist e wheel com Python gerenciado. Os 156 arquivos `folego/` do wheel
correspondem byte a byte aos fontes. Wheel instalado em venv descartável sem
Qt: versão `0.2.0b3` e `python -I -m folego --help` aprovados. A fonte completa
foi criada por `git archive` do commit exato, inclui `dev` e `uv.lock` e não
inclui `.dev`, `.scratch` nem dados de sessão. Os quatro assets públicos foram
baixados sem autenticação e conferidos por tamanho e SHA-256:

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `Folego-0.2.0b3-source.tar.gz` | 17.949.442 | `cbf0944fa3bedfb5716ba1e4382f960bd246987b5985d3581db06819c100c73c` |
| `folego-0.2.0b3-py3-none-any.whl` | 438.941 | `0b2d62d2d403ae71129d27ef33c936d553c7a32162aaa1cfd1c2f5fb81386669` |
| `folego-0.2.0b3.tar.gz` | 619.726 | `212c21f593714f31ebb4b7986f92a052f9488e077c1e33c2efdfb7bbd06b9240` |
| `SHA256SUMS` | 281 | `f43451ecfbac2742e65e4e0c3036beb293cf65124683d452cd9b9766e9691dc8` |

O gate local headless falho por prazo e seus dados em
`.scratch/dev-tests/run-b4jvfeyr` continuam preservados; não houve novo gate
local completo após a versão porque os 20 workspaces de QA já estão ocupados.
Os aceites físicos e de retenção abaixo seguem pendentes nesta prévia. Nenhum
app real, grant, unit de trabalho ou sessão física foi alterado para publicar.
Próximo: concluir a matriz em sessão própria e o soak desta fonte; não promover
esta prévia a estável por inferência.

Ferramenta Rust solicitada depois do release: `rustup 1.29.3`, `rustc 1.99.1`
e `cargo 1.99.1` instalados exclusivamente em `.dev/rustup` e `.dev/cargo`,
perfil mínimo e `--no-modify-path`. O `rustup-init` oficial de 21.347.088 bytes
foi conferido pelo SHA-256 publicado
`b1c8cb14e30889e7e2999e6b69e62d9e9b9ffc0f4df8180564d306d9680e6c55`.
`rustup show active-toolchain` apontou para `1.99.1-x86_64-unknown-linux-gnu`;
um programa mínimo compilou e executou (`rust-ok`). `.dev` ficou em 3,6 GiB,
abaixo do limite de revisão de 10 GiB. Nenhum perfil de shell foi alterado.
O Fôlego permanece um projeto Python/Qt e não ganhou dependência Rust.

## Estado vigente e matriz de aceite — 03/11/2026

Na branch `codex/portable-handoff-20261024`, os incrementos publicados
`98bd49c`, `e199e24`, `a7edb43`, `c363363`, `9981fd9`, `e5dfb5c`,
`9fcbbd2` e `426ae39` cobrem, respectivamente, diário incompleto, oráculo Qt,
swap parcial, corrida de início, recibo reconciliado, proteção de uso incerto
no Desempenho, inventário/recuperação de temporários e revisão pelo mesmo ID
em “Dar fôlego”. O SHA `426ae39` passou nos seis jobs de produto do CI (dois
headless, dois Qt e dois de contratos CLI; revisores automáticos skipped).
Último gate local de código: `./dev test-headless` **1241 passed, 2 skipped** e
`./dev test` **1569 passed, 2 skipped**, Python 3.14.7 gerenciado, HOME/XDG
privados e Qt offscreen. As seções abaixo guardam reproduções, comandos,
contagens, evidências e limites de cada incremento.

Neste lote de passagem e texto da aba Opções, `./dev test-headless` terminou
**1240 passed, 2 skipped, 1 failed**: `test_backup.py::test_roundtrip_property`
excedeu o deadline existente de 200 ms na primeira tentativa (329 ms) e levou
9 ms ao repetir internamente; uma repetição focada no mesmo workspace próprio
teve o mesmo tipo de falha (334 ms e depois 115 ms). O código de backup não foi
alterado e nenhum limite foi elevado. A execução e o log falhos foram
preservados em `.scratch/dev-tests/run-b4jvfeyr`; o limite de 20 workspaces
impediu abrir outro pelo wrapper sem remover evidências alheias ou incertas.
Com o ambiente privado do wrapper e base exclusiva dentro desse workspace,
`test_ui_options.py` deu **9 passed** no Qt offscreen. `git diff --check` passou.
Uma janela própria de Opções foi mostrada no plugin Wayland da sessão KDE real,
com HOME/XDG privados; o novo texto ficou visível e a captura
`run-b4jvfeyr/options-wayland.png` foi inspecionada. A captura do widget não
certifica entrada física nem o login.
O CI do incremento `b9aac10` passou nos seis jobs de produto.

| Aceite | Evidência nesta fonte | Dependência ainda aberta |
| --- | --- | --- |
| Diário, swap, início e revisão | Regressões pelos fluxos oficiais CLI/GUI; CI verde em `426ae39` | Nenhuma para o contrato simulado; comportamento físico segue linhas abaixo. |
| Desempenho | Unit e regras atuais consultadas; cinco fechamentos históricos no diário; 225 s de observação somente leitura, 16 amostras; aba inspecionada em janela própria no KDE/Wayland; desligar/ligar testado em estado privado | Soak de horas com orçamento definido na fonte atual e efeito seguro apenas em alvos descartáveis próprios. Não fechar apps reais para prova. |
| Temporários | Inventário, localização de recuperação e bloqueios testados em árvores próprias; 192 runs vivos observados, nenhum movido | Cinco processos do mesmo UID negam `/proc/environ`; sem prova de ausência de consumidores, retenção real fica bloqueada. Não mudar permissões ou ignorar a incerteza. |
| “Dar fôlego” | CTA e aba vistos no Wayland; plano, confirmação, efeito em filho próprio, consulta e repetição pelo mesmo ID validados pela CLI; clique duplo e arraste cobertos por Qt | Entrada física de arraste/clique no compositor não foi ensaiada. |
| Entrada e acessibilidade | Sessão Wayland real; supervisor de entrada ativo; consulta mostrou cinco entradas no baseline, dois bloqueios e uma operação pendente sem efeito novo | Toque FTS3528 ausente; concluir operação pendente e testar hardware em QA própria. Leitor de tela Orca está instalado, mas não foi operado. |
| Desktop e sessão | Janelas próprias da central abertas e inspecionadas no KDE/Wayland; startup da central/unit consultado como ativo e habilitado | Login/SDDM, logout, suspend/resume, dock, Steam e leitor de tela exigem janela de QA física sem interromper a sessão de trabalho. |
| Soak de duas horas | 7200,057 s aprovados em 30/10 para fonte congelada `a65b5f7`; relatório histórico abaixo | Repetir na fonte atual, em janela real de duas horas e com orçamento/telemetria próprios. Não somar tentativas nem tratar 225 s como soak. |

Próximo passo executável em ambiente apropriado: resolver a leitura dos
consumidores pelo owner sem ampliar permissões às cegas; depois testar retenção
de runs próprios elegíveis. Agendar QA física de entrada/login e soak da fonte
atual. A prévia b3 foi publicada com estes aceites ainda abertos; a instalação
local no host está documentada acima.

## Dar fôlego: análise, revisão e resultado pelo mesmo ID — 03/11/2026

Reprodução do caminho anterior: a recomendação prioritária de memória voltava
à própria central; o fechamento Assistido no Desempenho confirmava texto antes
de criar o `ActionPlan`, então o usuário não revisava o ID que seria executado.
A ação principal agora abre a aba Desempenho para investigar consumidores, e
as mensagens de PSI/swap não prometem alívio de Edge ou `/tmp` sem medição.
No fechamento manual, o worker usa `review.plan` para registrar plano, alvo e
ID duráveis; só então apresenta esses bytes para confirmação e chama
`review.execute` com o mesmo bundle. O `Coordinator` grava a intenção antes do
closer, revalida o alvo no ato e acompanha a saída. `review.reconcile <ID>` na
CLI e a consulta em Opções retornam o mesmo resultado. Resultado desconhecido
mantém a revisão pendente e bloqueia nova revisão do mesmo alvo; não atribui
saída do processo ao Fôlego sem resultado no diário. Clique repetido durante a
revisão fica bloqueado; arrastar o botão não navega nem pede operação.

Teste integrado com **filho descartável próprio** percorreu CLI real do plano
ao fechamento: nenhum closer na revisão, intenção presente antes do pedido,
saída acompanhada, repetição pelo mesmo ID sem segundo efeito e consulta CLI.
Regressões adicionais cobrem resultado desconhecido sem retry, GUI antes/depois
da confirmação, CTA de memória e arraste. Focados: `test_performance_close.py`
**7 passed**, `test_session_resilience.py` **25 passed**, UI Desempenho **6
passed**, UI janela **34 passed**. Host `./dev test-headless` **1241 passed,
2 skipped**; `./dev test` **1569 passed, 2 skipped**. QA na sessão KDE/Wayland real com HOME/XDG
privados: captura da central com “Dar fôlego: investigar memória”, clique
levando à aba Desempenho, ambos inspecionados. Nenhum app/unit real foi fechado;
entrada física e efeito real pelo compositor não foram ensaiados.

Próximo: matriz física e continuidade do item 8; retenção real permanece
bloqueada por `/proc/environ` inacessível em cinco processos do UID.

## Temporários próprios: inventário e localização de recuperação — 03/11/2026

Reprodução descartável: após arquivar uma execução concluída, `jobs status`
não listava o diretório retido, e o manifesto do item movido não podia ser
validado em `.retained` porque a leitura tomava essa pasta como a raiz original.
Agora o inventário lista IDs e estados dos itens retidos, preservando entradas
desconhecidas; `jobs recover <run-id>` e o seletor em Opções localizam o payload
certificado pelo mesmo ID e mostram seu caminho persistente. A recuperação é
somente leitura: não recoloca o item no limite de 256 execuções, não sobrescreve
conteúdo e pode ser consultada repetidamente. Manifesto, UID, inode da raiz e
do run, sessão/filho encerrados e persistência são verificados antes de indicar
o caminho. `jobs retain` informa recusa ou parcialidade se alguma prova faltar.
Inventário incompleto não inicia movimento; a varredura de tamanho agora propaga
erros, e o rename recusa destino já existente mesmo se vazio.

No host, `jobs status --json` mostrou 192 runs ativos: 108 `complete`, 84
`unknown`, zero retidos. Cinco processos do mesmo UID negam leitura de
`/proc/environ`; a ausência de consumidores e referências não é comprovável.
Nenhum run vivo foi movido ou apagado para produzir aceite. Testes de árvore
descartável: ciclo arquivo → inventário → CLI/GUI de localização → conteúdo
preservado; consumidor ilegível produz recusa e nenhum movimento. Focados
`test_session_resilience.py` **23 passed** e `test_ui_options.py` **9 passed**;
suíte `./dev test-headless` **1238 passed, 2 skipped**; `./dev test` **1564
passed, 2 skipped**. Aba Opções aberta em janela própria no KDE/Wayland real:
seletor, contagem, estado desconhecido e botão de localização visíveis; captura
inspecionada com HOME/XDG privados, sem entrada física ou retenção real.
Python 3.14.7 gerenciado, HOME/XDG privados, sem fixtures pytest adotadas.
CI de `9fcbbd2` passou nos dois jobs Qt, dois headless e dois contratos CLI.
Próximo: integrar a revisão do mesmo plano/ID no caminho Dar fôlego e encerrar
aceites físicos disponíveis. Retenção real segue bloqueada pela leitura dos
cinco processos; não há autorização para mudar permissões ou ignorá-los.

## Modo Desempenho: uso desconhecido protege o alvo — 03/11/2026

Reconfirmação viva, somente leitura: `folego-performance.service` está enabled e
active, sem reinícios; as regras Steam, Edge e autostarts seguem em `automatic`,
as duas regras de conselho em `suggest`. O diário automático registra **cinco**
fechamentos com sucesso (três autostarts, um Steam e um Edge), zero falhas e
disjuntor fechado; o resumo de apenas um fechamento abaixo é histórico.
Observação, regra, proteção, aviso/carência, plano, Coordinator, acompanhamento
e orçamento foram conferidos nos caminhos de produção. Nenhum app real foi
fechado nesta revisão.

Reprodução descartável antes da correção: `kdotool` com saída vazia e áudio
ativo sem PID davam resposta de uso livre; inventário de `fd` negado ou
`fdinfo` ausente também era ignorado. `core/usage.py` agora devolve motivo
desconhecido nesses casos, inclusive PID inválido, linha `flags` malformada e
arquivo de download aberto marcado como deleted. O plano e a revalidação já
bloqueavam qualquer motivo de uso; nenhum grant foi ampliado. Regressões
focadas `tests/test_usage.py`: **5 passed**; antes da correção duas falhavam.

QA em janela própria na sessão KDE/Wayland real: aba Desempenho aberta no
`MainWindow`, plataforma `wayland`, captura da janela inspecionada com navegação,
estado, cards e regras visíveis. HOME/XDG privados, sem iniciar supervisor ou
executor da sessão. Desligar/ligar pela CLI sobre esse estado privado mostrou
`paused=true` e depois `false`, sem falhas ou histórico; os testes de UI cobrem
o botão e o pedido de confirmação. Observação contínua somente de leitura:
**16 amostras em 225 s**, uma a cada 15 s, todas `interactive`, CPU protegida
entre 19,3% e 78,1% de um núcleo após a primeira amostra sem taxa; PSI de
memória máximo 0,02%. O gatilho `busy` visto durante build/testes não persistiu
com a carga menor. Isto não é um soak de horas nem valida entrada física,
leitor de tela ou a unit real por alternância forçada.

Host: `./dev test-headless` **1237 passed, 2 skipped**; `./dev test` **1562
passed, 2 skipped** após o ajuste final de parsing. Python 3.14.7 gerenciado, HOME/XDG privados e
suítes sequenciais; nenhuma unit, app ou estado automático real foi alterado.
CI de `e5dfb5c` passou nos dois jobs Qt, dois headless e dois de contratos CLI.
Próximo: retenção de temporários administrados e fluxo Dar fôlego. A retenção
viva segue bloqueada por cinco processos do mesmo UID com `/proc/environ`
inacessível: não interpretar a ausência de referência como comprovada.

## Revisões: recibo reconciliado libera slot ativo — 03/11/2026

Reprodução em HOME descartável antes da correção: `review.reconcile(id)`
retornava o resultado já conhecido no diário, mas mantinha o bundle `started`
em `reviews/`; uma segunda chamada repetia a resposta e o arquivo ainda
ocupava um dos 256 slots. Agora a reconciliação compara plano/ID/resultado,
fecha o recibo e só então devolve o resultado. O fechamento grava a cópia
`closed`, cria o destino sem sobrescrever (`link` exclusivo), sincroniza o
diretório e remove a cópia ativa; se uma queda deixou ambas, confere conteúdo
antes de terminar. Recibo conflitante preserva os dois lados e gera erro.
Clique repetido com resultado conhecido passa pela mesma reconciliação; o
efeito não é reaplicado. Cancelamento com recibo fechado continua consultável.

Testes focados `test_session_resilience.py`: **22 passed**, incluindo resultado
conhecido, repetição, queda entre link/unlink e conflito. Host:
`./dev test-headless` **1236 passed, 2 skipped**; `./dev test` **1561 passed,
2 skipped**. HOME/XDG privados, efeito somente em fixtures. Próximo: Modo
Desempenho no host e aceites físicos seguros. CI de `9981fd9` passou nos dois
jobs Qt, dois headless e dois de contratos CLI.

## Início com a sessão: escolha e unit em ordem única — 03/11/2026

Reprodução descartável antes da correção: habilitação A pausada em `install`,
desabilitação B gravou preferência/autostart e terminou, A ligou a unit por
último; teste falhou com preferência falsa e unit ligada. `startup.configure`
agora mantém uma trava própria, entre processos, durante a escolha durável e o
efeito da unit. O lock global do Coordinator continua restrito às escritas de
preferência/autostart; a GUI permanece em worker. Desabilitar usa
`systemctl --user disable --now` para encerrar também o monitor atual. Após
cada efeito, o estado da unit é consultado; timeout, falha ou estado não
comprovado devolvem `desconhecido`, preservando a escolha gravada e exibindo o
motivo na CLI/GUI. Unit pessoal e destino inesperado continuam protegidos.

Teste concorrente e teste de timeout usam apenas mocks e HOME privado. Host:
focados `test_session_resilience.py` + `test_cli_operations.py` **24 passed**;
`./dev test-headless` **1234 passed, 2 skipped** e `./dev test` **1559 passed,
2 skipped**. CI de `c363363` passou nos dois jobs Qt, nos dois headless e nos
contratos CLI. Nenhuma unit real foi alterada; confirmar o comportamento na
sessão KDE apenas por escolha normal do usuário, sem reinício de sessão como
QA. Próximo: recibo de revisão reconciliada.

## Swap: inventário parcial ou ausente — 03/11/2026

No coletor anterior, qualquer arquivo `/proc/swaps` existente marcava a fonte
`ok`, mesmo quando `read_swaps` descartava a única linha inválida e devolvia
total/uso zero. `procfs.SwapRead` agora distingue `ok` (inclusive cabeçalho
válido sem entradas), `missing`, `partial` e `error`, com motivo. O coletor
propaga a qualidade; snapshot, saúde, card, detalhes, compacto, bandeja,
sugestões e `doctor --json` não inferem “sem swap/zram” de inventário
incompleto. `doctor` marca a falha como erro e `healthy=false`; a saúde fica
desconhecida quando os demais sinais não indicam condição pior. Entradas
legíveis de um inventário parcial permanecem nos dados diagnósticos, sem
autorizar percentual ou veredito de folga.

Fixtures descartáveis cobrem vazio válido, ausente, ilegível, cabeçalho
inválido, linha malformada e cauda sem terminador. Host: focados headless
**60 passed**, UI Qt **52 passed**; suíte `./dev test-headless` **1232 passed,
2 skipped** e `./dev test` **1557 passed, 2 skipped**. CI de `a7edb43`
passou nos dois jobs Qt, nos dois headless e nos contratos CLI. Python 3.14.7 gerenciado,
HOME/XDG privados; nenhum efeito em swap real. Próximo: corrida da preferência
de início com a sessão.

## Oráculo de texto Qt no runner Ubuntu — 03/11/2026

No SHA `98bd49c` o CI repetiu as duas falhas anteriores do Qt offscreen;
`tests/test_ui_transparency.py` exigia que algum pixel do glifo chegasse a
alpha 255. O código aplica cor de texto opaca (`theme.apply_theme`,
`AccountPanel.line`) e mantém `windowOpacity() == 1`. O Qt desenha texto com
antialiasing por padrão e a cobertura depende da fonte/renderizador
([QPainter](https://doc.qt.io/qt-6/qpainter.html)); alpha máximo 250/244 na
fonte do Ubuntu não prova uma camada de texto translúcida. Captura offscreen
local inspecionada: texto presente sobre fundo transparente, alpha máximo 255
no painel e na renderização isolada do mesmo label, cor do palette alpha 255.

O teste agora compara a composição do painel com o mesmo glifo renderizado
isoladamente, usando a cobertura da própria fonte, e verifica separadamente
cor de texto e opacidade da janela. Mantém a prova de ausência de caixa de
fundo na linha. Host: `./dev test tests/test_ui_transparency.py` **15 passed**;
`./dev test` **1544 passed, 2 skipped**, Qt offscreen, HOME/XDG privados,
Python 3.14.7. CI de `e199e24` passou nos dois jobs Qt offscreen, além de
headless e contratos CLI. Offscreen não prova
compositor, leitor de tela ou entrada física. Próximo: swap parcial.

## Diário: cauda JSON sem terminador — 03/11/2026

Em `395cfd6`, `Journal.load()` usava `splitlines()` e aceitava uma última linha
JSON válida sem `\n`. O próximo append poderia colar registros e o Coordinator
atingir o executor antes de descobrir a corrupção. A leitura agora exige o
terminador em toda linha; não altera nem trunca o diário. Teste descartável pelo
Coordinator: duas tentativas com o mesmo ID recusadas antes do efeito, bytes
preservados e consulta explicitamente bloqueada. Após completar manualmente a
linha **somente na fixture**, o mesmo ID permanece intenção pendente; registrar
resultado permite consulta sem reaplicar. Testes no host: `./dev test-headless`
**1220 passed, 2 skipped**; `./dev test` (Qt offscreen) **1544 passed, 2 skipped**.
Linux/Python 3.14.7, HOME/XDG privados, suítes sequenciais; nenhum efeito real.
O runner Ubuntu ainda tinha duas falhas Qt no SHA anterior; verificar no novo
SHA. Próximo: investigar o oráculo de transparência Qt no CI.

## Pontes MCP: inventário e finalização assistida — 03/11/2026

Investigação: o servidor MCP real é o `ai-memory` (:49374). As duas
"instâncias" eram pontes `mcp-remote` do próprio Claude Desktop (entrada
`ai-memory` em `claude_desktop_config.json`, `npx -y mcp-remote@latest`),
iniciadas às 08:22 e 08:28, ambas ainda conectadas ao Desktop e ociosas. As
sessões do Claude Code e o `hermes` não usam essas pontes. Finalizar uma não
afeta o servidor; no máximo o chat do Desktop perde as ferramentas até
reiniciar o servidor nele.

`core/mcp_bridges.py`: inventário (npm + node, cliente dono depois dos
wrappers, endpoint, conexão stdio pelo `ss -xp`), status única/duplicada/órfã;
sem leitura do `ss` nada vira órfã nem pode ser finalizado. `stoppable` só aceita
órfã ou duplicada com outra ponte conectada do mesmo cliente.
`actions/performance/bridges.py`: plano/diário, revalidação no ato, SIGTERM via
`Reaper.terminate_group` (pidfd, filho antes do npm) e reverificação: 1 ponte
conectada + servidor local respondendo = "MCP OK". É a única ação do Modo
Desempenho com sinal, sempre manual. CLI `performance bridges` e
`bridge-stop --pid N [--confirmar]`. A aba ganhou a seção **Pontes MCP**, com
Finalizar por ponte e a mais antiga marcada como recomendada. Testes de efeito só
com filhos do próprio teste. Host: inventário correto e dry-run; nenhuma ponte
real foi finalizada. Testes: headless **1218 passed, 2 skipped**; Qt **1542
passed, 2 skipped**. A pedido do usuário, a ponte 125124 (08:22) foi finalizada
pela CLI (operação 0ec684ac…): `sucesso`, npm, node e wrapper saíram; a 143281
ficou "única" e conectada, e o servidor :49374 continua escutando. Pendente:
fixar a versão do `mcp-remote` no Desktop.

## Interruptor simples do automático — 03/11/2026

Pedido do usuário: desligar o automático de forma simples pela UI. Botão no topo
da aba desempenho ("Automático: ligado — clique para desligar"); desligar não
pede confirmação, ligar pede. A chave `paused` fica no estado automático
(schema 1, campo opcional validado). Desligado: nada é anunciado nem fechado;
sugestões e **Fechar** manual continuam. A chave também é relida no ato do
fechamento; desligar durante a carência gera recusa sem contar no disjuntor.
CLI `performance auto-off|auto-on`. Host: serviço reiniciado com o código novo,
chave alternada para desligado e de volta para ligado. Testes: headless **1214
passed, 2 skipped**; Qt **1537 passed, 2 skipped**. Pendente: conferência visual.

## Modo Desempenho ativado no host — 03/11/2026

A pedido do usuário, `steam-idle`, `edge-after-login` e `autostart-extras` foram
postas em `automatic`; os dois conselhos continuam em `suggest`. Unit instalada
com `performance install --confirmar`:
`~/.config/systemd/user/folego-performance.service`, enabled e active, ~21 MB.
Primeiro fechamento automático real às 09:53, com resultado `sucesso`: o
`biglinux-welcome.service` foi parado pelo systemd do usuário e todos os
processos revisados saíram. O gatilho foi "agentes em build/teste". Os outros
autostarts aguardam o orçamento de 1/h por regra. Observação: com o Claude
Desktop ativo, o gatilho por agentes ocupados fica quase sempre ligado; avaliar
o limiar (`agents.BUSY_CPU`) após uso real. Desfazer:
`performance uninstall --confirmar` ou o modo das regras na aba.

## Modo Desempenho, incremento 5 (endurecimento) — 03/11/2026

`core/usage.py`: janela em foco (`kdotool`), áudio por PID (`pactl`), download em
andamento e arquivo de projeto aberto para escrita (`/proc/<pid>/fd`); foco ou
áudio desconhecido protege. `PerfView.in_use` é sondado só para grupos
candidatos e bloqueia plano e revalidação. Navegador real com CDP/Marionette
conta como agente. `WindowClose`/`GroupTerm` e portas ficaram fora por decisão
registrada em `docs/MODO-DESEMPENHO.md`.

Soak a seco no host (executor trocado por registrador, regras de fechamento em
automático, suítes completas como carga de agente): 36 ciclos/6 min, 4,4 s de
CPU, 24 MB, ciclo máx. 200 ms, sem erro; gatilho "agentes em build/teste"
observado, aviso e carência funcionaram e um fechamento foi planejado a seco.
**Achado e corrigido:** o `steamwebhelper` usa CDP interno e tornava o Steam
"agente"; a regra de CDP agora vale só para navegadores. Segundo soak (18
ciclos/3 min): Steam observado, sem erro. Nada foi fechado no host. Nota: uma
recusa na revalidação conta para o disjuntor (conservador). Testes: headless
**1212 passed, 2 skipped**; Qt **1534 passed, 2 skipped**. Pendente: ativação
pelo usuário (regras em automático e `performance install --confirmar`),
primeiro fechamento real e soak real de horas com efeito.

## Modo Desempenho, incremento 4 (Automático) — 03/11/2026

Modo `automatic` por regra. `core/perf_auto.py` (puro) decide: disjuntor
fechado; pressão (PSI memória ≥ 5% em 60 s, RAM disponível < 15% ou agentes em
build/teste); sem adiamento; app não fechado com sucesso neste boot (reabertura =
repouso até o próximo boot); orçamento 3/h no total e 1/h por regra; aviso e
carência de 60 s; no máximo um fechamento por ciclo. Duas falhas seguidas abrem o
disjuntor; só `resume` fecha. Estado versionado com trava em
`performance-auto.json`; ilegível desliga o automático.
`actions/performance/auto.py`: ciclo (mesmo executor, gatilho `auto`, que exige
regra em automático na revalidação), `notify-send` no aviso, `watch` com trava
de instância única e unit opcional `folego-performance.service`
(`install|uninstall --confirmar`; **não instalada no host**). CLI `auto`,
`watch`, `resume`, `snooze`, `protect` (exclusão `app` do processo raiz). Aba:
estado do automático, motivo de espera por card, **Adiar 30 min**, **Proteger
sempre** e **Retomar automático**. Host real com estado privado e regras no
padrão: `watch` 3 ciclos sem efeito; segundo executor recusado. Testes:
headless **1208 passed, 2 skipped**; Qt **1530 passed, 2 skipped**. GUI
reaberta pela bandeja: 50 ticks/10 s. Pendente: o usuário escolher regras em
Automático e instalar a unit; primeiro fechamento real; conferência visual.
Próximo: incremento 5 (WindowClose/foco, downloads e CDP, soak com agentes).

## Modo Desempenho, incremento 3 (Assistido) — 03/11/2026

Modo `assisted` por regra. `actions/performance/closers.py`: `tray_quit` aciona
o item de saída do menu dbusmenu do próprio app, só em ícones cujo dono no
barramento é membro do grupo (ensaio a seco no host achou "Exit Steam");
`unit_stop` pede `systemctl --user stop --no-block` (Edge e autostarts).
`executor.py` usa `perform`/Coordinator: intenção no diário antes do pedido,
revalidação no ato (boot, identidade raiz, regra em assistido, agente/exclusão,
condição atual), acompanhamento de 20 s; app que fica é `parcial` sem repetição.
CLI `performance close <regra> --unit U [--confirmar] [--json]`; aba mostra
**Fechar** só em card pronto de regra assistida, com confirmação e `TuneJobs`.
Corrigido: gravar modos em HOME novo criava o diretório de estado. Testes de
efeito só com filho Python do próprio teste. Host real: ensaio sem
`--confirmar` contra o Steam respondeu dry-run; nada foi fechado. Testes:
headless **1198 passed, 2 skipped**; Qt **1519 passed, 2 skipped**. GUI
reaberta pela bandeja: 57 ticks/10 s. Pendente: primeiro fechamento real
confirmado pelo usuário e conferência visual da aba. Próximo: incremento 4
(Automático: gatilho por pressão, orçamento, disjuntor, carência e aviso).

## Modo Desempenho, incremento 2 (regras e sugestões) — 03/11/2026

`core/perf_rules.py`: regras embutidas e só de permissão (`steam-idle` com
marcadores de jogo, `edge-after-login`, `autostart-extras` por units exatas,
`mcp-duplicate` e `electron-bloat` como conselho). O usuário escolhe só o modo
por regra (`off`/`suggest`) em `performance-rules.json` (state, schema 1);
arquivo ilegível, regra desconhecida ou modo assistido/automático desligam tudo.
Espera contínua por identidade (`ConditionTracker`); qualquer intervalo reinicia.
Exclusões/`keep_active` agora protegem grupos (`snapshot_checker` movido para
`core/process_protection.py`, mesmo uso no CLI). CLI `performance plan|rules|set`;
aba com cards de sugestão e seletor por regra. Host real (CLI): Edge 2,4 GB,
Steam 550 MB, ponte MCP duplicada e quatro autostarts sugeridos. Testes:
headless **1193 passed, 2 skipped**; Qt **1513 passed, 2 skipped**. GUI reaberta
pela bandeja: 51 ticks/10 s. Pendente: conferência visual da aba no KDE. Próximo:
incremento 3 (Assistido: closers bandeja/unit, journal, revalidação, seguimento).

## Modo Desempenho, incremento 1 (observação) — 03/11/2026

`core/agents.py` protege árvores de agentes (Claude/Codex/Desktop/Web) e todo
processo com cwd em work tree Git, com ancestrais; `core/perf_model.py` agrupa
por unit/scope folha da sessão: só `app-*` sem agente fica **observado**; sessão,
sistema, não identificado e classes fixas ficam protegidos. CLI
`folego performance status [--json]` e aba **desempenho** somente leitura, com
coleta própria em worker apenas enquanto visível. Host real: Edge 2,5 GB e Steam
586 MB observados; Claude, Codex Web e Browser pane como agente. Testes:
headless **1188 passed, 2 skipped**; Qt **1507 passed, 2 skipped**. GUI reaberta
pela bandeja: 54 ticks/10 s. Pendente: conferir visualmente a aba no KDE real.
Próximo: incremento 2 (schema de regras e cards de sugestão).

## CPU da GUI no pulso de entregas — 03/11/2026

A thread da GUI consumia ~35% de CPU: o pulso infinito de entregas redesenhava o
anel a cada quadro, inclusive minimizado. `_pulse_deliveries` agora redesenha em
passos de 1/8 e pausa com a janela minimizada. Host real (KDE/Wayland), GUI
reaberta pela bandeja e `./dev gui`: 353 → 55–57 ticks/10 s (inferência causal,
sem A/B). Removidos, com aprovação, 9 runs anônimos `passed` de QA. Testes:
headless **1185 passed, 2 skipped**; Qt **1503 passed, 2 skipped**. Próximo:
oportunidades levantadas no host (agrupar árvores Electron/navegador, MCP
duplicado, units falhadas, PSI, inventário de cache).

## Limits do Codex Web alinhado ao 6.1.17 — 03/11/2026

- `web_limits` passou a exigir `initializedAt` válido e a recusar eventos anteriores a ele, como faz o store do app.
- Janelas que começam antes do início da contagem mostram "contagem iniciada em …".
- A fonte informa que o número é um piso: só conta mensagens Pro enviadas pelo app.
- O motivo `unsupported` avisa que, se a verificação falhar, o app precisa de atualização. Hoje o seletor do composer no 6.1.17 está quebrado no ChatGPT, e a correção fica no upstream.
- A tabela do 6.1.17 confere com `WEB_LIMITS` (gpt6Weekly 200, solDaily 170, combinedDaily 200, combinedWeekly 50).
- Testes: headless 1185 passed/2 skipped; Qt offscreen 1502 passed/2 skipped.

## Atalho e data do Limits do Codex Web — 03/11/2026

O launcher não tem deep link nem API externa para a verificação de plano do
Limits; ela continua um clique do usuário no aplicativo (modo Automatic exigido,
conferido como `automatic` no host). Hover agora mostra data e resultado da
última verificação; botão direito do Codex Web ganhou **Abrir Limits no Codex Web**,
pelo mesmo abridor existente (`agent-open`). Menu separado em `options_menu`
para teste sem `exec`. Testes HOME novo: headless **1183 passed, 2 skipped**;
Qt **1500 passed, 2 skipped**. GUI reaberta pela bandeja, compacta.

## Codex Web pelo Limits e renovação do Claude — 03/11/2026

Correção do usuário: Codex Web é túnel da cota ChatGPT Web da conta Principal
(Pro), não a cota Codex da conta logada na raiz (MHMAIL). A leitura Codex da
raiz Web foi removida. Fonte agora: `launcher-data/limits.json` do próprio
aplicativo (mesma tabela oficial: GPT-6 Pro 200/7 d, GPT-5.6 Pro 170/24 h,
combinado 200/24 h; Pro 5x 50/7 d), janelas móveis contadas como no app.
No host o arquivo está `unsupported`, sem eventos desde 19/10: **?** até o usuário
refazer a verificação em Limits no aplicativo com a conta Pro.
Claude: token vencido com renovação válida pede ao cliente oficial
`claude doctor` (sem inferência, cwd temporário, variáveis `CLAUDE_CODE_*` do host
removidas), no máximo uma vez a cada 10 min por raiz; falha mantém **?**. Só no
coletor nativo; testes nunca executam o cliente. Host: Claude 70%, Grok 0%.
Testes com HOME novo: headless **1182 passed, 2 skipped**; Qt **1498 passed,
2 skipped**. Falha de `test_ui_capture_alerts` vista antes era resíduo de QSettings
de HOME reaproveitado pelo agente, não do código.

## Leitura de cota Codex Web, Claude e Grok — 02/11/2026

Sobre `51e3fed8ea5c728163f094feef9ca8288f6a954f`, mesma raiz/branch/PR #1.
**Grok:** o próprio CLI responde `_x.ai/billing` via ACP stdio (`initialize` +
billing, sem prompt, cwd temporário vazio, sai no EOF). `creditUsagePercent`
e `currentPeriod` viram janela (Semana/Mês/Dia) com reset; plano do
`subscription_tier`. Cache de 5 min por raiz/auth; troca de auth descarta.
**Codex Web:** a raiz Web usa a mesma consulta oficial do Codex da sua conta;
fonte rotulada como cota Codex da conta (turnos `chatgpt-web/` não trazem limite).
**Claude:** token de acesso vencido com renovação local válida não é mais
"login expirado"; mostra plano, validade da renovação e pede uso do Claude Code.
Fôlego continua sem renovar credenciais; a cota volta quando o cliente renovar.

No host (CLI, mesmo `collect`): Codex 30%, Web 18%, Grok 0% SuperGrok
(semana até 07/11), Claude **?** com token local vencido em 01/11. Sem processo
Grok remanescente. Testes: headless **1176 passed, 2 skipped**; Qt offscreen
**1492 passed, 2 skipped**, sequenciais, HOME/XDG/TMP privados no scratchpad
do agente — `./dev test` recusou por 20 workspaces retidos em `.scratch/dev-tests`
(nada apagado; inspecionar antes de liberar). GUI em execução ainda carrega o
código anterior até ser reaberta pela bandeja. Reaberta depois: "Sair do Fôlego"
via DBusMenu (PID 1827618, starttime conferido) e uma chamada `./dev gui`; novo
PID **2275351**, starttime **10748131**, compacto restaurado pela bandeja.
Anéis na GUI real: Codex 30, Codex Web 11, Claude ?, Grok 0.

## Medidores circulares animados de IA — 02/11/2026

Sobre `0239f4921e144ac839c5a4ead86c5d315bbf921d`, mesma raiz/branch/PR #1.
Código, testes e provas em `604f1f515cfcc929133d4393177addc0fd9baa47`.
Codex, Codex Web, Claude e Grok seguem o medidor circular do PhaseZero:
disco de identificação, percentual disponível no centro e arco de cota.
Nome completo Codex Web, entregas/presentes abaixo e largura de 280 px.
Dados vêm do monitor existente, sem importar/iniciar PhaseZero. Fontes sem
percentual, antigas ou incompletas mostram **?** com anel cinza; zero mostra
**0** com arco vazio. Padrão de cores da referência preservado entre temas
e transparência. Contas, hover, cliques e presentes mantêm seus contratos.

Transição de 450 ms entre valores conhecidos; número/descrição atuais desde
o início. Expiração/falha cancelam imediatamente. Entregas confirmadas fazem
a borda interna pulsar em 1,8 s, separada de cota/tickets. Sem contagem
confirmada ou widget visível, não pulsa; ocultação para todas as animações.
O monitor de consultas continua independente da visibilidade.

Focados **16 passed**, 1,48 s. `./dev check`: **1168 passed, 2 skipped**
headless, 25,31 s; **1484 passed, 2 skipped** Qt, 97,45 s. Python 3.14.7,
sequencial, HOME/XDG/TMP/Pulse privados. Oito cenários KDE/Wayland aprovados:
três combinações de tema/transparência, animações, expiração, clique/hover
nativos, presente por Qt, ocultação, Central/Voltar e saída. Inspeção visual
das capturas próprias em 135%, nomes inteiros e contadores sem sobreposição.
Abertura do cliente interceptada em memória; métricas/contas sintéticas.
[Provas, comandos e limites](handoff/validation/ai-quota-rings-2026-11-02/README.md).

Primeiro QA nativo não aprovado: hover abriu o painel durante calibração e
interceptou o clique. Corrigida a sequência do harness, mantendo 45 s e a
tentativa anterior. Baseline remoto já tinha Qt vermelho em duas variantes
de transparência de texto com fonte Ubuntu (alpha 250/244, linha 31).
Asserção preservada e nenhuma alegação de CI inteiramente verde.

GUI real atualizada pela saída da bandeja e uma chamada `./dev gui`, com
lock liberado e posição/preferências preservadas. Novo PID **1827618**,
starttime **10085542**, widget (2902,197;33,954), 280×217, central oculta.
Recibo privado `.scratch/dev-tests/run-ta5pjkkq/host-replacement/replacement-primary.json`,
com boot/identidade observados após a saída do launcher. Revalidar antes de
agir. QA/auxiliares encerrados, nenhum trabalho alheio sinalizado e nenhum
diretório anterior apagado. Sem release/merge/grant; b2 imutável.
Próximo passo: usuário conferir os sinais nas suas contas; Web/Grok continuam
sem fonte percentual confirmada. Matriz geral de desktop permanece parcial.

## Transparência dos fundos e painel contínuo — 02/11/2026

Sobre `fdceab8095c62a68e3efdc32f942b959a91608ce`, mesma raiz/branch/PR #1.
Código, testes e provas em `c28b8d4eedd763fb72b82922f87c1e6f6d4aa87e`.
Complemento do preenchimento primário e focados em `6c653cd20d6c984cc6717631444f660ae746fb89`.
Corrigidos estilos genéricos que pintavam rótulos/contêineres como caixas no
painel de contas. Popup sem moldura preta, superfície única arredondada,
filhos transparentes e cartão de janela de uso com seletor próprio.
Barra em opções/Aparência, 0% opaco a 100% sem fundo, padrão 0%. Muda pinturas
de fundo de todas as superfícies; conteúdo/contornos/indicadores continuam
opacos e windowOpacity fica 1. Prévia durante arraste sem I/O de configuração,
salvamento ao soltar e por teclado/acessibilidade, preservação entre temas e
restauração ao abrir. QSettings existente, `appearance/background_transparency`.
Inválido é informado sem sobrescrever; falha de gravação restaura o estado.

ARGB preparado antes de mapear. Raízes com WA_NoSystemBackground pintam QSS
explicitamente; diálogos e superfícies novas seguem o tema. Checkbox desmarcado
mantém contorno e estado distinto. Nenhum novo serviço, grant ou operação de
recurso. Fontes e dados das contas permanecem nos seus owners existentes.

`./dev check`: **1168 passed, 2 skipped** headless (50,68 s) e **1473 passed,
2 skipped** Qt (142,25 s). Após a regressão de checkbox, Qt final `./dev test`:
**1478 passed, 2 skipped**, 126,64 s. Focados finais **15 passed**, 3,84 s, incluindo preenchimento primário
e estados de checkbox.
Python 3.14.7, sequencial, HOME/XDG/TMP/Pulse privados. Host com carga 18–20,
sem encerrar trabalhos alheios. Duas execuções KDE/Wayland de sete cenários,
SNES/PS2 com 0/50/100%, cinco superfícies, salvamento, navegação e saída.
Composição real por portal sobre fundo próprio: alpha 8 bits, mistura de 50%
coincidiu exatamente nos dois pixels medidos; textos e indicadores opacos.
Captura pública retém somente recorte interno do fundo próprio na escala 135%.
[Provas e limites](handoff/validation/background-transparency-2026-11-02/README.md).

Tentativas interrompidas preservadas. Oráculo corrigido para medir popup nativo,
em vez de QWidget filho com preenchimento sintético de raiz. Perfis finais
separados para respeitar os 45 s existentes, sem somar tentativas como aprovação
ou ampliar watchdog. QA/auxiliares encerrados. Sem release/merge; b2 imutável.
GUI real substituída por Sair na bandeja e `./dev gui`, lock liberado e sem
sinais manuais/outros clientes encerrados. PID **586685**, starttime **7047120**,
widget (2702;32,885), 280×219, central oculta; posição e tema atuais preservados.
Recibo final privado `.scratch/background-transparency/replacement-primary.json`.
Revalidar identidade/boot antes de agir. Próximo passo: usuário regular a barra
em Central → opções → Aparência · consoles clássicos.

## Temas de consoles em toda a interface — 02/11/2026

Sobre `1cf92789aa10eaad608956cab6d5c9eb4799d82c`, mesma raiz/branch/PR #1.
Código, testes e provas em `4f64b091e04b62303f5b3848c14b2dee2ce681eb`.
Seletor no topo de opções: oito temas do anexo (SNES americano, SFC, Mega Drive,
Master System III, PC Engine, NES, TurboGrafx-16 e PS2). Padrão SNES americano.
Tokens compartilhados, receitas nos próprios widgets e atualização em uso de
central, compacto, prompts/submenus/Custom, contas e teclado, mesmo ocultos.
Ícones de controles e sinais redesenhados com a paleta; alertas preservam
semântica/texto. Sem recriar monitores, alterar grants ou fontes de conta.
Preferência `appearance/theme` na autoridade QSettings existente; restauração,
chave desconhecida informada sem sobrescrever e falha de gravação explícita.

Focados finais **46 passed**, 16,09 s. `./dev check`: **1168 passed, 2 skipped**
headless (48,15 s), **1465 passed, 2 skipped** Qt (120,81 s), Python 3.14.7,
sequencial, HOME/XDG/TMP/Pulse privados. Contraste texto/semântico/categorias
4,5:1 nas três superfícies, tinta dos botões, foco, persistência e views abertas,
ocultas e futuras. Doze cenários KDE/Wayland, oito temas selecionados e salvos
com clique nativo e navegação Qt no popup; capturas de quatro superfícies por
paleta. Inspeção visual das matrizes de widget/prompts/teclado e central.
Dados de demonstração, sem clipboard/processos/textos do usuário como fixtures;
teclado validado na apresentação, sem repetir efeitos de digitação/volume.
[Provas e limites](handoff/validation/console-themes-2026-11-02/README.md).

CI anterior do SHA base tinha Qt vermelho por larguras 91/88 na fonte Ubuntu;
política horizontal dos seis botões corrigida para preservar colunas iguais,
sem afrouxar a asserção. Núcleo/CLI anteriores verdes. Tentativas de QA
interrompidas preservadas; harness ajustado para clique nativo no seletor e
navegação no popup próprio. Sem novo release/merge; b2 continua imutável.
GUI real substituída pela ação Sair na bandeja e `./dev gui`, com lock
liberado, sem sinais manuais ou outros clientes encerrados. PID **389475**,
starttime **6736851**, widget (3108,315;187,814), 280×219, central oculta.
Posição atual do usuário preservada. Recibo privado
`.scratch/console-themes/replacement.json`; revalidar identidade/boot.
Consulta ampla lslocks excedeu o prazo antes da intenção, sem efeito; autoridade
confirmada por flock não bloqueante e fdinfo do inode exato, evitando varrer
outros processos. Próximo passo: usuário escolher a paleta em
Central → opções → Aparência · consoles clássicos.

## Atalhos recolhíveis e temperatura — 02/11/2026

Sobre `b2969ac5280cc2ed477b258ddbe13701264c3332`, mesma raiz/branch/PR #1.
Código, testes e provas em `ee4a756203d7e1708e0ecda0d31d5383a88195ee`.
Seis atalhos pareados em duas linhas iguais, ocultos em repouso, animação
descendente de 140 ms e espera de 200 ms ao sair; menus preservam a escolha.
Teclado no cabeçalho, padrão embaixo e seta separada para cima. CPU/Tmp
alinhados e temperatura em °C à direita da CPU. O antigo Temp era ocupação
de tmpfs: agora Tmp, sem inventar relógio. CPU/SoC preferenciais, ACPI de
sistema como fallback identificado; ausente/ilegível permanece — °C. Leitura
no coletor, somente sysfs, sem Qt no núcleo ou ajuste de ventoinhas.

`./dev check`: **1168 passed, 2 skipped** headless (21,64 s) e **1453 passed,
2 skipped** Qt (45,89 s), Python 3.14.7 gerenciado, HOME/XDG/TMP/Pulse privados,
sequencial. Doze cenários finais KDE/Wayland: recolher/revelar, prompt e seis
macros com foco preservado, navegação e saída. Corrigida reconciliação de Enter
sintético do Qt ao fechar popup e entrar em outra superfície. Guardas de PID
e posição mantidos; tentativas anteriores preservadas e não somadas como
aprovação. Inspeção visual das capturas próprias: botões iguais, teclado
disponível, métricas legíveis e alinhadas. Temperatura da captura é demonstração.
[Provas e limites](handoff/validation/hover-actions-2026-11-02/README.md).
Sem release/merge ou ampliação de grants. GUI real substituída por Sair na
bandeja e `./dev gui`, com lock liberado, sem sinais manuais/outros clientes.
PID **234379**, starttime **6504957**, widget (3108,315;187,814), 280×219,
central oculta. Preservada a posição atual do usuário; revalidar identidade/boot
antes de agir. Recibo privado `.scratch/hover-actions/replacement.json`.
Sensor de sistema `acpitz` disponível no host, leitura real somente leitura;
não tratado como prova de temperatura de CPU. Próximo passo: usuário validar
o hover e a disposição dos controles na instância atual.

## Seletor com faixas laterais aprovado — 02/11/2026

Sobre `1512658a885c6574b1525bd69401c893a3c3be77`, mesma raiz/branch/PR #1.
Código, testes e provas em `0c592a162f0ed2c97ef0d769bc83861bea05b86b`.
Opção aprovada implementada no próprio Qt: 12 títulos em seis categorias com
faixas coloridas, cabeçalhos horizontais e copiar por linha. Painel até 480×540,
rolagem e rodapé fixo com Janelas/Edição/Terminal/Custom. Setas/Tab/Enter/Escape;
nomes longos quebram linha. Categorias no catálogo Qt-free, sem mudar os corpos
dos prompts. Custom preservado, carregado no worker e sem migração/regravação.
Menus fecham antes de copiar/solicitar macros para retornar o foco ao destino.

Focados finais **20 passed**, 5,61 s. `./dev check`: **1165 passed, 2 skipped**
headless (21,16 s), **1448 passed, 2 skipped** Qt (44,62 s). Python 3.14.7,
sequencial, HOME/XDG/TMP/Pulse privados. Onze cenários finais KDE/Wayland com
cliques em prompt e seis macros, foco e navegação. Clipboard/colagem integral
em Xvfb próprio; Custom/Mostrar área de trabalho em KWin/Xvfb/D-Bus isolados.
Guardas de ponteiro mantidos; rota entre saídas com escalas distintas corrigida
no harness após bloqueios. Auxiliares de QA encerrados.

Comparação visual conjunta e detalhe em [design-qa.md](../design-qa.md), resultado
passed. Corrigidos separadores/ícones afetados pelo estilo herdado e densidade
inicial. Último título pode exigir rolagem na fonte nativa, com rodapé preservado.
Ícones de tema com fallback Tabler/MIT incluídos no wheel; offline build e bytes
de todas as fontes/assets verificados, sem dados privados no pacote. Sem release,
merge, regra persistente ou ampliação de grants. [Provas e limites](handoff/validation/prompt-groups-2026-11-02/README.md).

Após o commit, GUI real substituída por Sair na bandeja e `./dev gui`, com lock
liberado, sem sinais manuais ou encerramento de outros clientes. Nova GUI
**126200**, starttime **6331748**, widget (439,695;97,407), 280×274,815, central
oculta; posição atual do usuário preservada. Recibo privado
`.scratch/prompt-groups/replacement.json`. Revalidar lock/PID/starttime/boot antes
de agir novamente. Próximo passo: usuário validar o seletor em Prompts. Publicação
de b2 continua imutável.

## Prompt de Product Design para seleção — 02/11/2026

Sobre `f82e9974937de69ce312ff5149551f13c12b33d6`, mesma raiz/branch/PR #1.
Código, testes e provas em `9b138147918266e3f725fb87d79c1dd5d530c72a`.
Incluído **Design e mockups para aprovação**, ID `design-mockups`, logo após
usabilidade. Texto integral do anexo do usuário, 9866 bytes UTF-8, SHA-256
`679b411c224337653971fe662e62a854f704a703203310f393c59bed06b0e8a9`.
Sem adicionar o preâmbulo genérico neste item; contexto dos demais preservado.
Biblioteca com 12 títulos, corpo embutido no Python, sem depender do caminho
do anexo. O conteúdo é um prompt para copiar, não uma instrução executada neste
lote. Não foram produzidos mockups nem alterado o design por causa do texto.

Focados: **11 passed** Qt (1,54 s) e **2 passed** headless (0,27 s), Python
3.14.7, sequenciais, HOME/XDG/TMP/Pulse privados. Cópia real do menu e colagem
Shift+Insert em Xvfb próprio preservaram texto/hash e Custom `123`. KDE/Wayland:
cinco cenários incluindo clique nativo no novo título; clipboard interceptado
somente no QA para não usar o físico como fixture. Aguardar escala do popup e
posicionar seu próprio widget corrigiu o oráculo sem afrouxar guardas. Não
repetidas suítes integrais neste incremento de conteúdo. [Provas e limites](handoff/validation/design-prompt-2026-11-02/README.md).

Fôlego substituído pela bandeja e launcher oficial, lock liberado e sem sinais
manuais. GUI **4108311**, starttime **5992098**, compacto (2958,549;116,584),
280×275, central oculta; posição do usuário preservada. Recibo privado
`.scratch/design-prompt/replacement.json`; revalidar identidade/boot. QA e
auxiliar encerrados. Sem release/merge; próximo passo: usuário selecionar o
novo título e colar o prompt no agente desejado.

## Atalhos padrão em Janelas, Edição e Terminal — 02/11/2026

Sobre `dca7f88b5608f83a4eebbe8ac0e55692dee84e26`, mesma raiz/branch/PR #1.
Código, testes e provas em `dc5ba8a6116bb2e988c780c6a20075207af4fad6`.
Pedido atual implementado: dez atalhos sugeridos, em três submenus de Prompts,
antes de Custom (continua o último). Janelas: Alt+Tab, Meta+W, Meta+Left/Right.
Edição: Ctrl+Z, Ctrl+Shift+Z, Ctrl+S, Ctrl+F. Terminal: Ctrl+Shift+C/V.
Catálogo Qt-free com IDs estáveis, exibe combinações sem registrar atalhos
globais; escolha solicita uma combinação pelo worker/backend existente.
Custom não é migrado nem regravado: padrões disponíveis também em instalação
existente, sem recriar exemplos removidos ou bloquear por arquivo inválido.
Editor da central informa onde encontrar os novos grupos.

Focados **44 passed**, 2,87 s. `./dev check`: **1162 passed, 2 skipped** headless
(28,75 s), **1441 passed, 2 skipped** Qt (57,80 s). Python 3.14.7, sequencial,
HOME/XDG/TMP/Pulse privados, limites do wrapper mantidos. KDE/Wayland: quatro
cenários de navegação mais seis macros por clique nativo. Desfazer/refazer
alteraram campo próprio; demais combinações chegaram a bindings Qt próprios,
com retorno do foco, sem arquivo/clipboard físico. As quatro associações globais
de Janelas foram conferidas somente por leitura. [Provas e limites](handoff/validation/default-shortcuts-2026-11-02/README.md).

Fôlego substituído pela bandeja e launcher oficial, sem sinais manuais. GUI
**4071137**, starttime **5940425**, widget (2958,549;116,584), 280×275, central
oculta; posição do usuário preservada. Recibo `.scratch/default-shortcuts/replacement.json`.
Revalidar identidade/boot antes de qualquer ação. QA e auxiliar encerrados.
Sem release/merge neste lote; próximo passo é o usuário validar os atalhos nos
aplicativos usados. Outros aplicativos podem remapear combinações.

## Presente verde para tickets de redefinição — 02/11/2026

Incremento sobre `0c1ca41f9c2eb9f75d146b8e0e9cadec8ea510fe`, mesma raiz/branch/PR #1.
Código, testes e provas em `a475b005fb7e0aff1795b4351d99a2eefc773a73`.
Pedido atual: pequeno presente verde piscando com quantidade ao lado das entregas.
Implementado na linha existente de 14 px, mantendo largura de 280 px. Soma
somente tickets confirmados das contas daquele provedor; 9+ no badge e número
exato/contas no tooltip. O clique escolhe uma conta com tickets, preferindo a
padrão. Hover comum continua na padrão; sem resgate ou alteração de cota.

Um timer de 800 ms alterna intensidade sem sumir com o número e para ao ocultar
ou encerrar. Validação única Qt-free, usada por badge/painel/CLI: desconhecido,
futuro, malformado, mais de 15 minutos ou validade conhecida passada não exibem
presente. Corrigido parser que descartava expiração passada de ticket disponível,
perdendo o limite de validade. Suporte visual comum aos quatro indicadores;
atualmente a fonte confirmada de tickets é Codex. Não criar ofertas por inferência.

Focados **43 passed** (2,02 s). `./dev check`: **1151 passed, 2 skipped** headless
(28,95 s), **1429 passed, 2 skipped** Qt (49,21 s). Python 3.14.7, sequencial,
HOME/XDG/TMP/Pulse privados. KDE/Wayland: cinco cenários com dados próprios,
timer real, clique nativo em presente, conta secundária e invalidação, sem
credenciais/resgate ou efeitos em outros clientes. Prova inicial detectou o
min-height do tema cortando o botão; corrigido e coberto. Evidência final aguarda
escala/DeferredDelete antes de fotografar o painel. [Provas e limites](handoff/validation/reset-gifts-2026-11-02/README.md).

GUI real substituída pela bandeja e `./dev gui`, sem sinais manuais: PID **3445610**,
starttime **5247515**, compacto (2804,553;185,362), 280×275, central oculta e
posição do usuário preservada. Recibo `.scratch/reset-gifts/replacement.json`;
revalidar identidade/boot antes de ações futuras. QA e seu auxiliar encerrados.
Sem merge/release; b2 publicado continua imutável. Próximo passo: usuário conferir
o presente nas contas cujas fontes confirmem tickets; demais fontes permanecem
sem aviso em vez de receber contagem inventada.

## Voltar e cabeçalhos sem controles de janela — 01/11/2026

Sobre `c2b67d5c013ecd712fc06f54b67fc6cb54b36399`, mesma raiz/branch/PR #1.
Código, testes e provas em `8494fd57945401dcbbbc8aeeb26e123d9dac3795`.
Pedido implementado nas duas interfaces, conforme hipótese comunicada durante
o lote (pergunta opcional de escopo não recebeu resposta). Central sem barra
nativa de minimizar/maximizar/fechar, com **Voltar** no cabeçalho. Mostra o widget
e oculta a central sem perder a aba/draft nem parar monitoramento. O widget usa
**Central** e **Controles**, com Ocultar widget e Sair do Fôlego. Encerramento
explícito pelo menu ou bandeja; fallback sem bandeja preserva rota de retorno.
Nenhum grant, operação de recursos ou regra persistente do KWin novo.

Verificação: `./dev check` com **1148 passed, 2 skipped** headless (22,62 s).
Qt final `./dev test`: **1424 passed, 2 skipped** (40,24 s); ajuste só visual
do ícone Central seguido de **51 passed** focados (4,50 s). Python 3.14.7,
sequencial, HOME/XDG/TMP/Pulse privados. Guarda de 20 workspaces respeitada;
sessões concluídas revisadas e preservadas em
`.scratch/dev-tests-reviewed/20261101-navigation`, sem remoção ou ampliação.

KDE/Wayland real: quatro casos aprovados, central sem moldura (frame=client no
compositor), Voltar sem bandeja, retorno à mesma aba com worker ativo e saída
por clique nativo em Controles. Menu sem foco usa popup após soltar o botão;
InstantPopup não manteve o menu aberto neste compositor. O primeiro oráculo
`noBorder` era inadequado ao KWin 6.7.4: representa política, não moldura
efetivamente desenhada. Ensaios incompletos preservados, sem virarem aprovação.
[Provas e screenshots](handoff/validation/navigation-2026-11-01/README.md).

Instância real substituída por Sair na bandeja e launcher oficial, sem sinais
manuais ou encerramento de clientes de IA. Nova GUI **1543441**, starttime
**2203999**, compacto (2946,635;121,240), 280×275; posição do usuário preservada,
central oculta. Acessibilidade nativa confirmou Voltar, Central e Controles na
instância nova. Recibo `.scratch/navigation-host/replacement.json`; identidade e
boot precisam ser revalidados antes de qualquer ação futura. Auxiliares de QA
encerrados. Versão não avançada, sem novo release/merge. Próximo passo: validação
do usuário; arraste físico e outro compositor não foram certificados neste lote.

## Apagar em Chromium, opção de captura e sons — 01/11/2026

Sobre `cc2f3bf993d0e49726da399ae16bc6c24c2f39d5`, mesma raiz/branch/PR #1.
Edição corrigida em `6396a527c03e1ed7e44a74a7ce5e8f2e942241ee`.
Captura, sons e gates finais em `c59670d8fcaa9ea65784a1a4cccb89ca1d10a018`.
Chrome próprio reproduziu a falta de EditableText apesar de Text/entry editável.
Agora seleciona o campo exato por AT-SPI, aguarda a seleção inteira, revalida
foco/identidade/tamanho e envia um Backspace. Sem Ctrl+A global, clipboard ou
conteúdo em logs; confirmação trata o terminador de campo vazio. Quatro casos
DOM passaram: contenteditable com estado controlado/textarea, com/sem seleção.

Opções, com rolagem e controles legíveis: **Incluir widget flutuante no print**
marcado por padrão. Desmarcado oculta widget/teclado antes do Spectacle próprio
e os restaura ao fechar/cancelar, inclusive posição confirmada no KWin. Somente
Print do Fôlego; não afeta atalhos/capturas externas. Falha de abertura restaura.

Sons ligados por padrão: quatro melodias de conclusão e três de franquia (20%,
zero, reposição confirmada), preview e opt-out na GUI. Monitor único compartilhado
com central/widget, ativo enquanto o app estiver aberto. Todas as contas;
desconhecido/vencido não cria transição, histórico antigo não toca ao iniciar e
primeira conclusão nativa posterior à abertura ainda avisa mesmo se o provedor
antes era indisponível. IDs deduplicados e fila limitada a sete identidades.

Volume temporário de pelo menos 85%, desmute e restauração por canal/mudo,
preservando ajuste concorrente do usuário. Usa saída já padrão, sem mudar perfil,
serviço ou grants. Intenção privada antes do efeito, servidor/saída/boot revalidados,
registro pendente reconciliado na abertura; desconhecido bloqueia restauração
cega. Registro em `~/.local/state/folego/audio-volume.json`. Código Qt só na UI;
núcleo/CLI continuam independentes. O wrapper de testes agora isola também Pulse.

`./dev check` final: **1148 passed, 2 skipped** headless (29,23 s), **1422 passed,
2 skipped** Qt (52,45 s), Python 3.14.7 gerenciado, sequencial, HOME/XDG/TMP
privados. KDE/Wayland: **11 casos** com captura incluída/oculta, fechamento do
filho Spectacle sem salvar região e retorno do widget/teclado/posição. Áudio:
sete sons reais em PipeWire/Pulse/WirePlumber próprios, saída nula, namespaces,
runtime físico e dispositivos ocultos; canais/mudo originais restaurados.
Leitura somente consulta de recibo na instância real também confirmou restauração
e igualdade com os valores anteriores. Não foi disparado preview físico pelo QA.
[Provas, screenshots, falhas e limites](handoff/validation/editing-capture-audio-2026-11-01/README.md).

GUI substituída por saída normal da bandeja, lock liberado e launcher oficial.
Instância final **1211686**, starttime **1722544**, compacto em (19;132,185),
280×274,815, central oculta; posição escolhida pelo usuário preservada. Histórico
de substituição em `.scratch/capture-sounds/final/replacement.json`; nunca usar
PID deste registro sem nova identidade/boot. Nenhum cliente de IA, agente ou
serviço de áudio/entrada físico foi encerrado. Auxiliares de QA encerrados.

Versão continua posterior à tag v0.2.0b2, sem novo release/merge. Próximo passo:
usuário validar o campo específico do Codex e audibilidade/identidades com
**opções → Testar som**. Provas não certificam todos os clientes, saída física,
imagem final salva ou capturas externas. Limites do motor de recursos permanecem.

## Custom: textos e macros pessoais — 01/11/2026

Incremento sobre `eeba357f287da7a4f18c879d6a8665e810d02954`, na mesma raiz,
branch e PR #1. Código/QA em `2f80a594f27b6d93725c152f0c2e6e12fea02d39`.
Pedido atual implementado: último item **Custom** em Prompts,
submenu de textos/macros e editor na aba **prompts** da janela principal, com
**+ Texto**, **+ Macro**, Salvar, Remover e Atualizar. O exemplo inicial é
literalmente **123**, sem espaços, tanto no título quanto no clipboard.
Macro inicial **Mostrar área de trabalho**; outras macros aceitam um atalho
de teclado. A pergunta opcional sobre comandos de terminal não foi respondida;
adotado o modelo de atalho, conforme o exemplo do usuário. Não há shell.

Configuração própria privada e limitada, defaults só quando ausente, vazio
persistido respeitado, revisão contra gravação concorrente/menu antigo e
arquivo desconhecido preservado. Leitura/gravação/desktop fora do loop Qt.
No ensaio nativo, qdbus transitório desfazia Mostrar área de trabalho ao sair;
corrigido com QtDBus persistente fornecido pela GUI, mantendo core/CLI sem Qt.
Já visível não alterna, efeito enviado uma vez e estado confirmado.

Gates finais: headless **1133 passed, 2 skipped**, 39,93 s; Qt **1402 passed,
2 skipped**, 52,08 s. Python 3.14.7 gerenciado, sequencial, HOME/XDG/TMP privados.
Tentativas anteriores preservadas: deadline variável no teste Hypothesis de
backup (repetição focada passou sem mudar limite) e expectativa antiga das abas,
atualizada para incluir prompts. Workspaces completos revisados/preservados
em `.scratch/dev-tests-reviewed/20261101-custom`, sem excluir fixtures.

KDE/Wayland real: nove casos aprovados, widget 280×275, edição/salvamento em
HOME próprio, contas e teclado com cliques/AT-SPI em campos descartáveis.
Clipboard Xvfb confirmou cópia/colagem exata de 123. Macro desktop e Ctrl+A
acionadas pelo submenu no KWin/Xvfb/D-Bus em namespaces privados, runtime
físico oculto: desktop confirmado, repetição não alterna, seleção do alvo
próprio confirmada. Não minimizou janelas físicas nem reiniciou serviços.
[Provas, screenshots e limites](handoff/validation/custom-prompts-2026-11-01/README.md).

A instância anterior 710222 já estava ausente, sem lock GUI, antes da tentativa
de substituição; nenhum efeito de encerramento foi enviado. `./dev gui` lançado
uma vez, instância **935427** com starttime **1403407**, lock e bandeja confirmados.
Compacto aberto e central oculta; posição atual do compositor apenas limitada à
área útil (604;318,185; 280×274,815), sem alterar regra do KWin. AT-SPI confirmou
o botão Prompts e a nova aba na instância real. Metadados locais e log em
`.scratch/custom-prompts`. Não encerrar PID só por este registro histórico.

Este incremento ainda não integra a tag imutável v0.2.0b2 publicada abaixo;
versão não avançada e sem novo release/merge. Próximo passo: validar Custom
nas aplicações usuais do usuário; publicar outro marco somente com versão,
artefatos e gates de distribuição correspondentes. Demais limites continuam.

## Release 0.2.0b2 publicada e instância substituída — 01/11/2026

[Release v0.2.0b2](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b2),
prévia publicada em **01/11/2026 22:14:25 UTC**, tag/commit exato
`4802b79217390e4b6eb6f350ed0c0ab37a5ae005`. Autorização explícita do usuário
para substituir a versão atual, testar e distribuir. Sem merge. PR #1 existente
atualizado; permanece draft pelas pendências gerais fora deste marco de UI.

Fonte completa (11.505.841 bytes, com dev/uv.lock), wheel (356.243), sdist
(511.498) e SHA256SUMS (281) enviados. Digests GitHub iguais aos locais; os
quatro downloads públicos foram baixados sem autenticação e conferidos por
SHA-256/tamanho; manifesto aprovado e tag remota no SHA esperado.
[Recibo dos assets](handoff/validation/ai-accounts-keyboard-prompts-2026-11-01/release-b2.json),
[downloads](handoff/validation/ai-accounts-keyboard-prompts-2026-11-01/public-downloads-b2.json)
e [CI do tag](handoff/validation/ai-accounts-keyboard-prompts-2026-11-01/ci-b2.json).
Seis checks de código aprovados; CodeRabbit/Sourcery skipped. v0.2.0b1 preservada.

`./dev check` b2: **1113 passed, 2 skipped** headless (25,78 s),
**1378 passed, 2 skipped** Qt (40,00 s), Python 3.14.7 gerenciado, sequencial e
isolado. Wheel: 129 módulos idênticos ao checkout, nenhum arquivo privado;
CLI instalada sem Qt e remoção GUI preservando todos os hashes do HOME de teste.
Qt reaproveitado offline por requisitos com hashes do lock. Wheel final instalado
sem editable/PYTHONPATH passou nos oito casos KDE/Wayland. Contadores por conta,
clipboard isolado e abertura/deduplicação de Print também verificados. Fonte de
runtime `eda22c9` é byte a byte igual ao tag; commits posteriores são QA/docs.

AT-SPI restaurado após autorização e intenção/owner revalidados. GUI anterior
saiu pela bandeja sem sinal manual e liberou o lock. A b2 oficial está aberta no
compacto, na posição anterior (25,39; 280×275 lógicos), com central oculta.
Acessibilidade nativa confirmou sete botões e quatro indicadores visíveis na
instância nova. Nenhum agente, terminal ou sessão de trabalho encerrado;
preferências/grants do produto preservados. Auxiliares de QA encerrados.

Limites: Web/Grok sem fonte de percentual/reset/tickets; Claude sem percentual
atual na observação real anterior. Datas estimadas/pessoais não confirmam cobrança.
O teste de Print cobre abertura e deduplicação, sem salvar região. Não certifica
todos os clientes de destino, arraste físico, login X11, hardware ou outra
distribuição. Motor de recursos, matriz física e pendências gerais permanecem
no escopo anterior; não declarar o produto estável ou o executor automático ativo.
Próximo passo: validação do usuário nas aplicações que utiliza; continuar as
pendências gerais sem alterar a tag publicada. Registros abaixo preservam a
preparação e tentativas históricas; a pendência AT-SPI foi resolvida.

## Recuperação autorizada e preparação 0.2.0b2 — 01/11/2026

Pedido posterior autoriza substituir a instância, validar e publicar nova release.
O AT-SPI foi restaurado por um único reinício da unit registrada, após conferir
owner/PID/starttime e gravar intenção. Endpoint e owner D-Bus voltaram a responder;
nenhum agente/cliente de IA foi encerrado. A pendência abaixo está resolvida.

QA completo KDE/Wayland: hover por ponteiro real, troca de conta, teclado embaixo/
topo/embaixo, cliques A/B em campo próprio, selecionar/apagar via AT-SPI e
C/Shift+D/apagar em editor de outro processo descartável. Contadores 3/5/1,
abertura da padrão preserva 1 entrega da segunda conta e abertura desta conclui
só os avisos Codex, com recibo durável. Lookup de cliente substituído por janela
própria; não certifica todas as aplicações reais. Print abriu Spectacle próprio,
não duplicou pedido e foi encerrado sem salvar região; não prova arraste/salvar.
Clipboard: produção copiou e colou prompt integral em Xvfb próprio sem D-Bus físico.

Versão e lock avançam a **0.2.0b2**. `./dev check`: **1113 passed, 2 skipped**
headless (25,78 s), **1378 passed, 2 skipped** Qt (40,00 s), sequencial e isolado.
Instalação offline inicial sem metadata Qt no cache falhou; com requisitos com
hashes exportados do lock em ambientes novos passou, CLI sem Qt e remoção GUI
preservando todos os hashes do HOME de teste. Python gerenciado, sem downloads
novos. Nove workspaces anteriores foram preservados em revisão; os finais
são `run-fqx12mll` e `run-1i0zasue`.

[Provas e limites](handoff/validation/ai-accounts-keyboard-prompts-2026-11-01/README.md).
O wheel final tem 129 módulos idênticos ao checkout, sem arquivos privados.
Instalado sem editable/PYTHONPATH, passou nos oito casos KDE/Wayland. O harness
agora sincroniza geometria/movimento e confere a superfície própria antes de
clicar; falhas intermediárias de hover foram preservadas. A GUI antiga saiu pela
bandeja, liberou o lock; b2 oficial foi aberta e deixada no compacto na posição
anterior (25,39; 280×275 lógicos), sem sinal manual e sem encerrar clientes de IA.
SHA do tag, checks remotos e URL do release serão registrados após publicar. Sem merge; o executor automático de
recursos e a matriz física geral continuam nos limites anteriores.

## Contas, teclado por clique e biblioteca de prompts — 01/11/2026

Código: `3aae6c9692b2b5b312561e7a90cd8b4e01778f5b`, sobre `b5e400330495d1ca42985f519b4c5044ab07de2e`,
mesma branch e PR #1. Pedido atual: contas padrão/adicionais, painel legível,
teclado que digita nos campos e prompts robustos para copiar. Inventário nativo
compartilhado por cotas/entregas/abertura; registro opcional PhaseZero somente
leitura para labels e raízes, sem importar/executar o outro projeto. Inclui
perfis inativos, preserva Web local coexistente e exclui arquivados automáticos.
Referência mensal e recibos passam a respeitar a conta selecionada; abertura
sem vínculo comprovado não cai no perfil de outra conta. Neste host: três
Codex e três Web; as três Codex retornaram cotas/tickets. Web/Grok continuam
sem percentual verificável; Claude não retornou cota atual nesta observação.

Hover abre painel interativo com padrão primeiro, seletor à esquerda, consumo
em destaque, tickets/assinatura próximos ao topo e resets por janela. Widget
mantém 280 px. **Prompts**, junto de selecionar/apagar, oferece 11 textos de
boas práticas genéricos; escolher copia, sem colar/enviar automaticamente.

Clique real reproduziu o teclado tomando foco (texto vazio), lacuna do teste
anterior que apenas chamava o envio da tecla. Regra própria KWin restrita a
app-id/título do teclado, preparada em worker, impede foco. Confirmação nativa
inclui posição em pixels físicos e recusa de foco; sem ela, teclas não são
enviadas. QA real passou com A/B em campo próprio e C, Shift+D e apagar em
editor de outro processo descartável, sem o teclado ficar ativo, inclusive no
topo. Nenhuma permissão/serviço de entrada novo. Prompts também foram copiados
e colados integralmente em Xvfb próprio; clipboard físico não foi fixture.

`./dev check` final: **1113 passed, 2 skipped** headless (18,19 s),
**1378 passed, 2 skipped** Qt (33,00 s), Python 3.14.7 gerenciado, sequencial,
HOME/XDG/TMP privados. Sete workspaces concluídos foram revisados e preservados
integralmente em `.scratch/dev-tests-reviewed/20261101-ai-ui`, sem descarte nem
ampliação dos limites. [Evidências/manifesto](handoff/validation/ai-accounts-keyboard-prompts-2026-11-01/README.md).

**Pendência de reparo do ambiente causada pelo QA:** ensaios exploratórios de
Xvfb/D-Bus privados iniciaram o daemon antes de isolar seu ambiente de ativação.
Um subserviço adotou o pathname físico `/run/user/1000/at-spi/bus_0`; o owner
original `at-spi-dbus-bus.service` permaneceu vivo, mas novas conexões ficaram
recusadas. A tentativa Wayland posterior confirmou hover por ponteiro real e
teclas, depois recusou selecionar/apagar por indisponibilidade AT-SPI. Não é
aprovação integral nem se soma a tentativas anteriores. Autorização específica
foi pedida via pergunta assíncrona para `systemctl --user restart
at-spi-dbus-bus.service`; **aguardar resposta antes do reinício**. Não executar
novamente os ensaios exploratórios. O verificador dedicado de clipboard usa
D-Bus desconectado e Xvfb próprio; passou sem acessar esses canais físicos.

Instância real anterior do Fôlego preservada enquanto o reparo aguarda resposta;
não declarar reabertura da versão nova. Próximo passo: com autorização, conferir
owner/identidade, restaurar somente a unit registrada, validar seu endpoint,
repetir o fluxo Wayland em campos próprios e só então sair/reabrir Fôlego pela
bandeja nativa. Não reiniciar sessão, clientes de IA, agentes, drivers ou outros
serviços. Sem novo release/merge; v0.2.0b1 continua no código anterior.

## Comparação com PhaseZero e contexto Claude — 01/11/2026

Código: `ae87aaad7e751c9151cbbd601fd8b4e2032d9c4c`, sobre
`64313445e25f9fff4d932b2dc702889e0f7a77b6`, mesma branch/PR #1. O usuário
indicou `/home/misael/Projects/PhaseZero/` como referência da solicitação de IAs.
Comparados quota_meter.py/tray e handoff na revisão PhaseZero `53d62e2d`:
Web conta mensagens locais de 3/24 h; Grok usa dia mensal informado. Não há ali
fonte adicional de percentual de franquia desses serviços. Alterações existentes
do outro projeto foram preservadas; Fôlego não depende dele em execução.

Adaptada a identidade do cache Claude aos metadados nativos `oauthAccount`:
conta/organização em `~/.claude.json`, além da credencial/diretório. Baseline
reproduziu 90% de A herdados por B (esperado 40%) com o mesmo token. Contexto
alterado agora descarta uso/perfil anteriores e respostas durante a troca;
metadata ilegível bloqueia reutilização. Retry-After continua válido para o
mesmo token, inclusive A → B → A, sem compartilhar a cota entre organizações.

`./dev check` final: **1099 passed, 2 skipped** headless (18,25 s),
**1360 passed, 2 skipped** Qt (32,86 s). Suítes sequenciais, Python 3.14.7,
HOME/XDG/TMP privados; conta/organização reais não foram trocadas para QA.
Quatro novas regressões e reprodução da base com fonte imutável do Git.
[Evidências e limites](handoff/validation/ai-details-editing-2026-11-01/README.md).

A inspeção do plugin AT-SPI não respondeu e foi cancelada antes de qualquer ação.
Reabertura pela bandeja nativa/DBusMenu com owner/PID conferidos: **Sair** encerrou
GUI e seu próprio auxiliar de entrada normalmente, com liberação do flock e sem
sinais. Nova GUI oficial deixada no modo compacto, posição dentro da tela.
Nenhum agente/serviço alheio encerrado; regras KWin e grants preservados.
Web/Grok e validação física por aplicação continuam nos limites abaixo.
Sem novo release/merge; a prévia v0.2.0b1 continua no código anterior.

## Hover das IAs, edição de campo e saída real — 01/11/2026

Código: `079d39e08a2b8261649a36152cf3a50959ffc33b`, sobre
`cb7857479c71c89dc4aa70ebdfce2d26a93708cd`, na branch/PR #1 existentes.
Pedido do usuário: corrigir dados do hover, manter contadores/abertura das IAs,
acrescentar Selecionar tudo/Apagar tudo e reabrir para validação. O trecho final
da transcrição foi considerado conversa incidental.

Widget sem foco habilita agora dicas em janela inativa. Codex consulta GETs
de uso/tickets do próprio provedor, com credencial existente válida, sem refresh
ou resgate; fallback local continua limitado. Descobre/deduplica diretórios
nativos ativos no HOME selecionado. Hover separa uso e reposição com contagem
regressiva, tickets/validade, créditos extras e referência mensal. Botão direito:
atualizar, detalhes com rolagem, referência mensal pessoal persistente e site.
Dias 29–31 respeitam meses curtos; referência não confirma cobrança.

Claude inclui uso extra/perfil quando disponíveis. Mensalidade pelo início da
assinatura ativa é estimativa identificada. Cache em memória com chave de
credencial/diretório, uso por 5 min e perfil por 6 h; HTTP 429 respeita
Retry-After, sem encurtar espera superior a uma hora. Revalida conta, validade
e reset inclusive na CLI. Nenhum token/conversa é persistido nesse cache.
**Limite remanescente:** Web/Grok continuam sem percentual/reposição/tickets
verificáveis nas fontes desta integração; campo desconhecido e link para
consultar o provedor. Não declarar completas todas as funções dos quatro serviços.
No host, Codex retornou janelas/tickets em três raízes; Claude respondeu HTTP 429
na consulta de uso posterior à leitura do perfil. Sem contornar ou ignorar o limite.

Dois botões finos, largura preservada em 280 px. AT-SPI de produção altera
somente o campo editável em foco, com proprietário/identidade/estado/tamanho
revalidados. Não lê conteúdo, toca clipboard ou substitui a edição por atalhos
globais de terminal. Aplicação sem interface editável informa indisponibilidade.
Também corrigida a saída: central oculta + widget Tool não encerravam o loop Qt;
o shutdown normal agora solicita `QGuiApplication.quit()` explicitamente.

`./dev check` final: **1095 passed, 2 skipped** sem Qt (20,83 s),
**1356 passed, 2 skipped** Qt (39,30 s), Python 3.14.7 gerenciado, sequencial,
HOME/XDG/TMP privados. Skips seguem exigindo Edge real. KDE/Wayland próprio:
evento de ajuda Qt mostra os campos, teclado embaixo/topo/embaixo e edição de
texto em campo próprio sem perder foco. Teste de saída reproduziu a falha antes
e saiu sem watchdog após a correção. Wrapper de QA remove agora as três
variáveis de caminho nativas dos provedores; HOME privado não adota HOME físico.
Falhas intermediárias e workspaces revisados preservados integralmente, sem
remover regressões ou afrouxar limites. [Evidências](handoff/validation/ai-details-editing-2026-11-01/README.md).

A instância antiga fechou o widget, mas manteve o processo/lock pelo defeito
reproduzido. SIGTERM único por pidfd após conferir argv/starttime; flock liberado.
Nova GUI oficial aberta, modo widget acionado por AT-SPI, botões e novos campos
confirmados visíveis, posição ajustada à área disponível sem mudar regras KWin.
Fôlego deixado aberto para validação. Nenhum agente/terminal encerrado, grant ou
opção de início alterado. Sem novo release/merge; v0.2.0b1 permanece anterior.
Próximo passo: validação física do usuário no hover e nos campos das aplicações
que usa; não presumir cobertura de todos os clientes nem do compositor X11.

## Avisos de entregas e Fôlego reaberto — 01/11/2026

Implementação: `91125ecb4417293f8fdf4f9773b9ea0c7009f3c5`, sobre
`c9d1af66b0466ed751f718cbbde231d444b67d33`, na mesma branch/PR #1. Pedido
posterior do usuário autoriza os contadores e o encerramento/reabertura somente
do Fôlego para validação. Nenhuma aplicação de agente ou terminal foi encerrada.

O widget conserva 280 px de largura e acrescenta 14 px acima das franquias:
contagem por sessões principais concluídas, desde a primeira ativação do novo
monitor, deduplicada e persistente. Fontes nativas Codex/Web, Claude e Grok,
worker separado a cada 5 s; ferramentas/subagentes não contam. Ausência de
evidência aparece como `?`; mínimo positivo parcial como `2+`. O próximo pedido
retira o aviso antigo; nova conclusão gera novo aviso. Recibos em hash próprios,
sem conversas/credenciais. Estado desconhecido não é substituído.

Clique abre a aplicação desktop ou seu terminal ancestral identificado, com
revalidação de PID/starttime e confirmação de foco antes de marcar somente os
avisos exibidos como vistos. Falha preserva a contagem; conclusão posterior ao
clique permanece. Nenhum comando é enviado aos agentes. Um atalho nativo pode
ser aberto uma vez quando não há janela identificada. Não seleciona conversa
ou aba interna. Dependências e orçamentos no [guia](COMPACTO.md).

`./dev check` no código final: **1079 passed, 2 skipped** headless (20,57 s) e
**1339 passed, 2 skipped** Qt (37,21 s), sequenciais, Python 3.14.7 gerenciado,
HOME/XDG/TMP privados. Skips ainda exigem Edge real. KDE/Wayland real: sessões
sintéticas 2/5/1, clique do widget → foco de janela própria → recibo persistente,
sem apagar avisos dos demais provedores. A busca de produção somente leitura
encontrou janelas locais dos quatro provedores; o foco real de cada um fica para
validação do usuário. Tentativa inicial sem isolamento de `CODEX_HOME` preservada
e roteiro corrigido. [Evidências e limites](handoff/validation/agent-deliveries-2026-11-01/README.md).

A instância antiga, oculta e sem SNI registrado, não respondeu à saída AT-SPI.
Após conferir identidade/argv, SIGTERM único por pidfd e liberação de flock
confirmada; `./dev gui` lançou a atual uma vez. Modo widget acionado pela GUI;
AT-SPI confirmou os quatro indicadores novos visíveis. Fôlego deixado aberto
no HOME real para o usuário validar, sem mudar grants ou opções de início.

Este incremento pertence ao código/PR; **v0.2.0b1 continua apontando ao código
anterior**. Sem novo release ou merge nesta rodada. Limites gerais e próximos
contratos pendentes abaixo permanecem. Os workspaces de QA próprios concluídos
foram preservados integralmente quando revisados para retenção, sem afrouxar
orçamentos. Próximo passo: validação do usuário no widget deixado aberto.

## Widget compacto, monitor de IAs e prévia publicada — 01/11/2026

Implementação: `5ce16b1c05001ad3552c3cd26cd30ccdbfc73f63`, na branch
`codex/portable-handoff-20261024`. O usuário aprovou os mockups e autorizou
implementação, commit, push, PR e release nesta rodada. Essa autorização permite
esta prévia de distribuição, sem merge ou ampliação de grants/automação.

Entregue: widget de **280 × 216 px** no estado normal, controles de janela no
cabeçalho, recursos em duas linhas, faixa de IAs com detalhes por hover e abas
coloridas Copiar/Colar/Print/Teclado. A aba abre sempre embaixo; só a seta abre
no topo. Teclado próprio sem foco, posição confirmada pelo KWin e auxiliar de
entrada transitório próprio quando o host já permite uinput. Copiar usa
Ctrl+Insert, evitando Ctrl+C que interromperia tarefas de terminal. Captura abre
seleção de região do Spectacle e preserva a instância em andamento.

IAs têm coleta própria, independente do PhaseZero, também disponível em
`folego ai status --json`: Codex local e Claude por endpoint de uso de primeira
parte. Orçamentos de leitura, descarte por troca de conta, falha e vencimento;
reset passado não significa cota cheia. Web/Grok sem percentual confirmado
ficam desconhecidos. Token presente não prova renovação válida; não há refresh
ou cópia/gravação de credenciais. Consulte [configuração e dependências](COMPACTO.md).

Validação neste host: `./dev check` **1061 passed, 2 skipped** headless (18,47 s)
e **1320 passed, 2 skipped** Qt (34,04 s). Após tipografia final, nova suíte Qt:
**1320 passed, 2 skipped** (32,88 s); foco de 63 casos aprovado. Skips exigem
Edge real. Corrigido o isolamento do teste antigo de tuning que ligava o
argumento padrão antes do monkeypatch; produção não perdeu nenhuma proteção.

KDE/Wayland real: embaixo → topo → embaixo, geometria fracionária e digitação
em campo próprio. X11 privado: entrada, copiar/colar e Spectacle. Bootstrap
oficial: central → widget → central → saída, exit 0, HOME/XDG próprios e
systemctl simulado. Wheel instalado sem modo editable, CLI sem Qt e GUI com
runtime Qt 6.12.0 já gerenciado. Consulta real Codex/Claude aprovada somente
leitura; nenhum metadado de conta publicado. Tentativas falhas foram preservadas,
com correções de IPC curto, pixels fracionários e encerramento explícito de Qt.

[Release **v0.2.0b1**](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b1)
publicada como **prévia** em 01/11/2026 14:04 UTC, tag/SHA remoto conferidos:
`5ce16b1c05001ad3552c3cd26cd30ccdbfc73f63`. Assets: fonte completo, wheel,
sdist e SHA256SUMS; tamanhos e digests SHA-256 remotos comparados aos locais.
O fonte completo de 11.072.417 bytes foi revisado como artefato de distribuição,
sem cache, estado ou credenciais; não virou blob novo do Git. A CLI/GUI do wheel
foram verificadas fora do checkout; dependências grandes não foram baixadas.

CI desse SHA: **seis jobs de código success**, CodeRabbit/Sourcery skipped.
PR de continuidade [#1](https://github.com/Misael-art/Folego/pull/1) reutilizado,
ainda draft, sem merge. Este registro posterior conserva o mesmo código da tag.
[Logs, capturas, comparação visual, recibos e limites](handoff/validation/compact-ui-2026-11-01/README.md).

Limites: esta prévia não resolve os quatro defeitos de contrato da avaliação
abaixo, nem certifica hardware/login/transições, todas as aplicações de destino
ou soak desta revisão. O executor automático de recursos permanece desligado.
A sessão de trabalho e os serviços reais não foram reiniciados para QA; reabrir
o Fôlego carrega a interface nova. Workspaces de QA concluídos revisados foram
preservados integralmente em `.scratch/dev-tests-reviewed`, sem apagar fixtures
ou aumentar limites. Próximo incremento recomendado continua sendo o P1 da cauda
do diário e os demais contratos abaixo, com regressões e aceite próprios.

## Avaliação de filosofia, contratos e oportunidades — 01/11/2026

Base examinada: `6732c4e140d714d2e06a7f95a2a44a0747823fbe`, conferida na
branch remota `codex/portable-handoff-20261024`; working tree inicialmente limpo.
Pedido de entendimento e avaliação, sem correção de código de produção nesta
rodada. As correções de 29/10 e o soak controlado de 30/10 foram considerados;
os achados históricos já corrigidos não foram reapresentados como bugs atuais.
PR #1 conferido aberto/draft, sem merge, com a mesma branch/SHA. Checks da base:
seis jobs de código `success`; CodeRabbit e Sourcery `skipped`. Esse estado remoto
não substitui a suíte local impedida pelo orçamento de QA descrito abaixo.

Propósito observado: tornar a pressão de recursos compreensível e permitir
intervenções revisadas que preservem trabalho e recuperação. A supervisão de
entrada amplia esse propósito para a continuidade do desktop, com owner e
autorização próprios. A arquitetura separa coleta/decisão de Qt, usa o
coordenador comum e conserva a distinção entre recusa, efeito parcial e resultado
desconhecido. O executor automático de recursos continua desligado.

Achados atuais, reproduzidos em memória com I/O e efeitos externos simulados:

1. **P1 — diário aceita cauda JSON sem terminador e autoriza novo executor.**
   `orchestration/journal.py:Journal.load` usa `splitlines()` sem recusar a última
   linha sem `\n`, ao contrário de `HistoryReader`. Uma escrita interrompida após
   o JSON e antes do terminador é aceita sem problemas; o próximo append cola
   dois objetos na mesma linha. Prova pelo `Coordinator.run`: diário inicial
   com um registro aceito, executor chamado, resultado `desconhecido` e diário
   final com JSON ilegível. Caminhos diretos pelo coordenador podem atingir o
   efeito sem uma intenção novamente interpretável. Recusar a cauda antes de
   qualquer append/efeito; cobrir a fronteira com regressão no coordenador.
2. **P2 — swap ilegível ou malformada é apresentada como ausente e válida.**
   `core/procfs.py:read_swaps` retorna lista vazia em falha e ignora linhas
   inválidas; `core/collector.py` marca a fonte `ok` apenas porque o arquivo
   existe. Nas duas provas: total/uso zero, qualidade `ok`, saúde `green` com as
   demais métricas normais. O card de swap apresenta “sem swap/zram”. Diferenciar
   inventário vazio comprovado de erro/parcialidade até a apresentação.
3. **P2 — corrida pode contrariar a preferência de início do monitor.**
   `startup.py:configure` solta a trava após salvar preferência/autostart e antes
   de instalar/desabilitar a unit. Prova com duas threads e serviço simulado:
   habilitação pausa antes de instalar; desabilitação termina; habilitação
   antiga retoma. Resultado: preferência false, `Hidden=true`, monitor habilitado
   e ambas as chamadas com `sucesso`. Serializar/revalidar também a etapa da unit
   para que uma escolha anterior não se sobreponha à preferência mais recente.
4. **P2 — reconciliação não arquiva revisão cujo resultado já está no diário.**
   Se o executor cai após gravar o resultado e antes de `_close`,
   `orchestration/review.py:reconcile` retorna o resultado conhecido sem encerrar
   o bundle `started`. Prova: sucesso devolvido e `_close` não chamado. A revisão
   deixa de aparecer em `pending()`, mas continua ocupando a pasta limitada a
   256 entradas em `prepare`. Finalizar o recibo de modo idempotente, preservando
   evidência e conflitos; consultar/reexecutar o mesmo ID não deve vazar slots.

Lacunas/oportunidades de produto e operação:

- “Resolver agora: memória” apenas solicita `memoria`, mapeada para a própria
  central; falta uma investigação útil como próximo passo. Concluir “Dar fôlego”
  preservando análise → mesmo plano/ID → confirmação → verificação → recuperação.
- O motor de saúde usa sobretudo RAM/PSI de memória e tmpfs; CPU e PSI de I/O
  já são coletados, mas não compõem o veredito. Tornar explícito o alcance do
  indicador e desenvolver diagnósticos desses recursos com evidência.
- Algumas sugestões prometem alívio ao fechar Edge/limpar `/tmp` apenas a partir
  de PSI alto. Vincular a orientação ao consumidor medido e distinguir hipótese
  de efeito verificado, sem ampliar grants ou habilitar automação de recursos.
- Retenção própria já existe, mas a passagem registra zero movimentos no ensaio
  com consumidores reais por observação incompleta. Fechar esse aceite e a
  recuperação de capacidade sem ignorar consumidores, adotar fixtures ou apagar
  estados desconhecidos. O diário autoritativo ainda é relido integralmente em
  consultas/appends; o leitor incremental de apresentação não resolve esse custo.
- A passagem conserva uma tabela histórica de “próximos incrementos” com itens
  posteriormente atendidos. Distinguir um resumo vigente do histórico para
  reduzir retrabalho; matriz física de entrada/desktop continua pendente.

Validação desta avaliação: quatro categorias de prova (duas variantes para
swap), usando `.dev/venv-headless/bin/python` 3.14.7, mocks e estado em memória;
nenhum efeito real de arquivo de usuário, systemd, processo alheio ou compositor.
`./dev test-headless tests/test_orchestration_journal.py
tests/test_snapshot_quality.py tests/test_session_resilience.py` foi recusado
**antes de coletar testes**, pelo teto preexistente de **20 workspaces de QA**.
Não se elevou limite, removeu evidência nem substituiu essa suíte por pytest fora
do wrapper. Espaço observado antes: 187 GiB livres, 4,1 GiB de RAM disponível;
nenhuma operação pesada foi iniciada. As provas em memória não certificam efeitos
reais nem uma correção. Revisão documental e `git diff --check` são os gates deste
incremento. Próximo lote recomendado: corrigir o P1 do diário e os três P2 com
regressões focadas, após revisão apropriada da capacidade de QA existente.

## Teclado virtual e tela de toque (30/10, tarde)

Contrato confirmado pelo operador: **só o toque na tela abre o teclado**; clique
pelo trackpad continua funcionando como ponteiro e não abre o painel. Tentativa
de modo 2 (abrir ao clicar) foi revertida em PhaseZero `a32add23`; KWin observado
em `mode=1`, kwinrc=1. Card do Fôlego indica quando, sem touchscreen, o clique não
abre (`degraded`, sugere Abrir teclado).

Causa da ausência do toque: `FTS3528:00` existe no ACPI/I²C, mas sem driver;
`i2c_hid_acpi` carregado e `AMDI0010:01` repete `controller timed out` desde o
boot (IRQ 11 com 4 interrupções; `AMDI0010:00` registra `lost arbitration`). Visto
também nos boots de 30/10 09:06 e 12:15. `intremap=off` existe no GRUB desde
julho; sem prova de relação, boot não foi alterado. O ID incerto
`58176bdf86c94e759e43f661630c5ce8` continua bloqueando repetição de reset I²C.
Próximo passo: desligamento completo pelo operador (não reinício), conferir
`FTS3528` em `/proc/bus/input/devices`; se persistir, comparar com boot SteamOS
para separar hardware de kernel. Gates: `./dev check` 1038/1292 passed.

## Retomada prioritária: incidente de entrada e autenticação sem dock

Base Fôlego `acbe99ee182d6a8bb00f98d5489fe194c1272672`. Cards agora são botões,
com habilitação manual por capacidade, resultado vinculado ao ID, verde só por
configuração verificada e amarelo em conflito/falha. Habilitar tudo, verificação
com horário/resumo e registro persistente ficam fora da rolagem. CLI/GUI usam o
coordenador existente, recibo de etapas, revalidação e consulta sem reaplicar.

Integração opcional PhaseZero: `reconcile-input` evita restaurar áudio ao clicar
em uma entrada; recuperação FTS delegada somente ao helper dedicado. Orçamento
manual de hardware usa os mesmos 60 s/três por hora. Abertura explícita de teclado
é permitida como escape durante pendência anterior, sem liberar seu ID. O pedido
de senha sem teclado relatado pelo operador motivou `recover-touch`/`persist-touch`:
confirmam teclado visível, mantêm modo temporário na troca de foco e restauram
após a autenticação; watcher cede pela trava comum. PhaseZero publicado em
`9ebb6487f036d052ddfa7837bc4200d2bfbfa63a`, PR #129, sem merge/release.

Host: teclado virtual visível confirmado pelo KWin, inclusive com ID de reparo
incerto; retorno ao modo 1. FTS continua ausente após reset dedicado e novo
timeout I²C. Tentativa posterior do operador sem dock perdeu autenticação e
terminou desconhecida (`58176bdf86c94e759e43f661630c5ce8`): preservar ID, não
repetir hardware nem declarar que nada ocorreu. Campo de teste não grava texto.
Cinco identidades habilitadas foram salvas; autostart continua true. GUI oficial
reaberta por saída semântica; monitor próprio e owner atualizados, Steam/RetroFE
preservados. Digitação no polkit sem dock ainda precisa de aceite do operador.

Gate final `./dev check`: **1037 passed, 2 skipped** headless (29,94 s),
**1291 passed, 2 skipped** Qt offscreen (50,21 s). PhaseZero focal **22 passed**
(6,37 s), runtime compatível gerenciado; wrapper core indisponível. Uma tentativa
intermediária falhou por deadline flutuante de backup; falha preservada, sem
relaxar limite. QA Wayland própria com efeitos simulados: cards/Tab/Espaço,
800×600/1280×800, estados e resumo; não homologa toque/login/auth física.
[Relatório, capturas e alcance](handoff/validation/accessibility-incident-2026-10-30/README.md).

Próximo aceite: operador confirmar teclado e digitação sem dock; investigar FTS
sem reiniciar a sessão de trabalho para QA, mantendo pendência desconhecida até
prova de término/revisão apropriada. O soak histórico abaixo não aprova esta nova
implementação. Limites do executor automático de recursos continuam inalterados.

Checkpoint de produto publicado: `617c2ad3b6ab3982094a261a1f0a8f2bdcd05bbd`,
SHA remoto conferido na branch padrão; PR #1 atualizado e ainda draft. CI desse
SHA: seis jobs de código success; CodeRabbit/Sourcery skipped. Repositório público
e MIT conferidos. PhaseZero `9ebb6487` remoto conferido, PR #129 atualizado;
CI ainda em andamento no último marco (a base tinha falha ShellCheck 0.9).
Esta nota posterior muda somente documentação/metadados de validação. Nenhuma
pendência física ou incerta foi liberada para obter esse checkpoint.

## Registro histórico: resiliência e início com a sessão

Base deste incremento: `26b1567db77648c7a8a0fdbc4c41bd0884cbb2ac`. O usuário
autorizou todas as recomendações da revisão posterior de entrada e pediu uma
opção de início com a sessão **ligada por padrão**. O estado abaixo substitui
as pendências históricas equivalentes, sem promover aceites físicos antigos.

- **Opções:** sétima aba, preferência durável e autostart XDG gerenciado;
  sincronização da unit própria de observação no login. Desligar persiste após
  reabrir; a implementação atual para a unit própria imediatamente, sem encerrar
  a central aberta. Entradas/units pessoais são
  preservadas. Nenhum grant de reparo/recursos é ampliado pelo início automático.
- **Leases:** limite de 32 considera participantes ativos; liberações validadas
  saem para recibos fechados. `accessibility lease-run` registra filhos antes
  de abrir o gate do comando; conclusão incerta preserva a propriedade, inclusive
  se o launcher morrer. PhaseZero continua opcional.
- **Temporários próprios:** manifesto ligado à raiz/diretório e processo/sessão;
  somente encerrados certificados, com ausência de consumidores/referências comprovada,
  podem ir por rename a `.retained`. Payloads não são apagados, legado/ambíguo
  permanece protegido. Cap 256, inventário limitado e orçamento de 1 GiB
  permanecem; esgotamento exige revisão. Não é retenção integral de dados do host.
- **Revisão e recuperação:** ajustes, tmpfs release/restore/expire/recover e
  disco restore/purge usam o mesmo plano durável confirmado e ID no pai, com
  evidência dos alvos/conteúdo e validação no coordenador existente. A aba
  opções consulta IDs, reapresenta revisões após reabrir e cancela somente as
  não iniciadas. Timeout não permite retry cego; o recibo encerra só o ID correto.
- **Monitor:** índice incremental limitado das pendências, sem apagar o diário;
  corrupção/parcialidade bloqueia. Alertas locais para serviço ausente,
  disjuntor e espera prolongada; anel de 32 transições. Frescor usa CLOCK_BOOTTIME
  para incluir suspensão. Esses registros não certificam movimento/toque físico.

### Validação desta rodada

Python 3.14.7 e Qt 6.12.0 gerenciados por `./dev`, HOME/XDG privados, suítes
sequenciais. Gate `./dev check`: **1014 passed, 2 skipped em 27,07 s** sem Qt;
**1263 passed, 2 skipped em 44,15 s** Qt offscreen. Foco final de 34 casos
passou em 6,07 s. Dois skips por perfil exigem Edge real, ausente nas fixtures.
Após corrigir o corte do rótulo em foco, repetição Qt: **1263 passed, 2 skipped
em 42,34 s**. Logs e resumo portátil em
`handoff/validation/session-resilience-2026-10-30/`.

Após o soak, incluída regressão do ciclo real do QProcess com boot observado:
somente o teste e a documentação mudaram; produto/harness permaneceram no SHA
congelado. Suíte Qt final **1264 passed, 2 skipped em 42,15 s**
(`run-nv7a7fry`), incluindo registro, sessão e certificação do término do filho
próprio com `/proc` real. O log GUI publicado corresponde a essa última suíte.
Consulta de retenção na raiz desse filho descartável, com inventário real de
consumidores/referências: **zero movidos**, pois a propriedade de consumidores
não pôde ser comprovada neste host. Preservação correta, sem ampliar permissões
ou ignorar processos; recibo em `retention-real-proc.json`. Isso não homologa
arquivamento efetivo com todos os consumidores reais presentes.

QA KDE/Wayland própria: 800×600 e 1280×800, navegação por Tab, início ligado,
desligamento persistido após reabrir, aplicação/restauração real de arquivo
descartável pelo protocolo de revisão, ID apresentado e revisão reapresentada/
cancelada sem efeito. Launcher oficial vivo por 5 s em HOME privado; encerrado
somente o processo próprio. `systemctl` da QA foi simulado para não tocar units
do host. Evidência local final em `run-review-20261029/session-resilience-native-6/`.

Falhas corrigidas e preservadas: primeira rodada focada 176 pass/6 fail;
confirmação Qt com botão padrão incorreto no gate intermediário
(`run-oix0iopc`, 1261 pass/1 fail/2 skip); QA nativa 1 com alvo de harness
incorreto e 3 com callback Qt após destruição do widget. Repetições finais
passaram após correções, sem relaxar orçamentos nem somar tentativas.
Logs/run.json das suítes passadas regeneráveis foram preservados antes de
retirar apenas seus diretórios temporários; teto de 20 sessões inalterado.

### Ativação e próximos aceites

Executado `./dev run startup enable --confirmar --json` neste host: preferência
true, desktop entry gerenciada `Hidden=false`, serviço `enabled`/`active`,
FragmentPath próprio. Reiniciada somente a unit do Fôlego para carregar a versão
validada. Política de entrada preexistente preservada, baseline vazio, ciclo
waiting pelo PhaseZero ativo; nenhum reparo físico provocado. O executor de
recursos continua desligado. O comando `startup status --json` confere a escolha.

**Soak aprovado:** 7200,057 s contínuos, fonte congelada, mesmo orçamento
preexistente, 120/120 workers, 20/20 cancelamentos, 80 intenções/resultados
válidos, arquivo restaurado e nenhum filho restante. CPU UI+filhos 1,65% de
um núcleo, pico de RSS +0,49 MiB, FD +5, widgets +8, heartbeat p99 ≤5 ms e
máximo 197 ms, leitura 138,20 MiB/h e escrita 33,83 MiB/h, dentro dos limites.
Não se somaram tentativas. [Relatório, amostras e alcance](handoff/validation/session-resilience-2026-10-30/soak/README.md).

A matriz física (boot/SDDM, logout/login, suspend/resume, dock,
Steam, leitor de tela e toque) permanece pendente: não suspender/desconectar
o host de trabalho para produzir prova. Integração de writers interessados
usa o protocolo opcional; não se altera aplicações de terceiros automaticamente.

Limite do harness de soak: o `/proc` sintético contém montagens mas não boot ID.
Os manifests de jobs ficam conservadoramente não certificados nesse ambiente;
o ensaio mede GUI/workers/cancelamentos e não homologa retenção contínua.
Um teste separado de identidade/término usa filho próprio e `/proc` real.
Na metade do ensaio havia 24.316 KiB de VmSwap: queda de RSS pode envolver
paginação e não comprova liberação de heap nem ausência de vazamento.

Demais pendências de produto: concluir “Dar fôlego”, política integral de
retenção/expiração revisada, limites restantes de coleta/cancelamento e
compactação autoritativa do diário. A leitura incremental do monitor não é
compactação nem substitui revalidação na execução. Sem merge/release neste lote.

Checkpoint publicado: `a65b5f7f822ea55c520ad8e6b8598a00df741c5e`, SHA remoto
conferido na branch padrão `codex/portable-handoff-20261024`. PR #1 atualizado,
repositório público e MIT confirmados. CI desse SHA: seis jobs de código success
(push + PR); CodeRabbit/Sourcery skipped. O soak está identificado por
`run-review-20261029/soak-resilience-7200/launch.json`, com boot/starttime e hashes
de fonte/política. `tools/watch_soak.py` observou apenas esse processo, sem sinais
ou retry, e encerrou com análise aprovada. Fonte do produto congelada nesse
SHA durante todo o ensaio; alterações documentais/testes posteriores não a modificam.

## Ponto de retomada

Projeto Linux/KDE, Python 3.14.7 + PySide6. CLI independente de Qt. O objetivo é
manter uma máquina com agentes e aplicações responsiva sem perder trabalho,
inventando o mínimo possível sobre recursos ausentes e preservando recuperação.

Base histórica: `61179f55123b44a996aa6087d124474eb5e84b1e`. A entrega posterior
estava quase toda no working tree; esta migração preserva esse material em Git,
sem reset, limpeza ou redução de escopo para fazer os testes passarem.

Leia `AGENTS.md`, `docs/DIAGNOSTICO-2026-10-24.md` e `docs/NOVO-HOST.md`.
Depois execute `./dev check`. Não depender do antigo `/home/misael`, venv,
serviços, arquivos de anexos ou da disponibilidade deste host.

## O que está integrado

- Coordenação de mutações de disco/tmpfs/ajustes/processos, intenção antes do
  efeito, IDs, planos v2 imutáveis com prazo e consulta por operação.
- Proteção fresca de sessões/exclusões/ancestrais, boot/PID/starttime e
  acompanhamento de SIGTERM. A GUI de produção pede sinais por QProcess.
- Frescor/qualidade de saúde, histórico em worker com leitura limitada e
  feedback de parcial/desconhecido sem converter isso em recusa sem efeito.
- Inventário protegido de fixtures pytest, runtime por UID e temporários
  privados de filhos em destino verificado. Não há arquivamento automático.
- Central e compacto parciais: fallback decorado Wayland, botões acessíveis,
  ciclo de vida sem bandeja corrigido, pausa antes da primeira leitura e
  bandeja mostrada na abertura. Launcher absoluto testado via GIO.
- Bootstrap portátil com versões fixadas, ambientes GUI/headless próprios e
  testes com HOME/TMPDIR isolados. É suporte de desenvolvimento, não autostart.

F0/F1 preservados; F2/F3 avançados, F4/F5 parciais, F6 desligado, F7 protegido/
somente leitura, F8 parcial. Não promover essa classificação a “produto concluído”.

## Próximos incrementos, em ordem

| Prioridade | Trabalho | Aceite concreto |
|---|---|---|
| 1 | Validar bootstrap no novo Linux e registrar versões/recursos | Ambientes sem system-site-packages, CLI sem Qt, duas suítes sequenciais; distinguir skip por Edge ausente |
| 2 | Política de temporários administrados e retenção | Hoje 256 diretórios acumulados recusam novos filhos. Definir lease/identidade, orçamento e revisão/expiração segura; não remover diretórios ambíguos nem adotar fixtures legadas |
| 3 | Repetir soak controlado com raiz exclusiva | 7200 segundos reais, perfil fixo, todos os resultados e filhos contabilizados, fixture restaurada e orçamento aprovado; nunca somar tentativas |
| 4 | Vincular revisão/ID no pai para todas as mutações | Ajustes/tmpfs/restore/purge devem preservar o plano confirmado e ID mesmo em timeout; reconciliação de domínio pelo mesmo ID, sem reaplicar desconhecidos |
| 5 | Prazo total/cancelamento e histórico durável | Limitar coleta e operações, acompanhar filhos, reduzir I/O restante na apresentação; indexação/compactação preservando intenções pendentes e corrupção |
| 6 | Concluir fluxo Dar fôlego | Analisar → revisar o mesmo plano → confirmar → executar → verificar → recuperar; um clique repetido gera no máximo uma operação e arraste gera zero |
| 7 | Fechar matriz real de desktop | Leitor de tela, arraste físico Wayland, retorno do launcher para instância já aberta, outra distribuição limpa e login físico X11 |
| 8 | Assistido antes de Automático | Controlador sem Qt com evidência real, cooldown/orçamentos/disjuntor persistidos e grants de frequência; simulação verificável antes de qualquer executor opt-in |

As tarefas 2/4/5 precisam de desenho e testes de falhas; não são autorização para
limpar o host. O limite de 256 protegeu corretamente antes do efeito. A correção
de isolamento do harness não resolveu a gestão de retenção do produto.

## Provas e limites

Matriz de desktop: `docs/reviews/2026-10-18/desktop-validation/README.md`.
O topo atualizado explica que os ensaios foram arquivados sem aceite de duas horas.
Há capturas reais de cliente e compositor, logs de suíte e falhas preservadas.

Contratos de produção e lacunas: `docs/reviews/2026-10-18/continuacao/`.
Referências detalhadas: `avaliacao-entrega.md`, avaliação de runtime e planos de
17/10 em `docs/reviews`. As instruções originais recebidas estão preservadas em
`docs/handoff/inputs`; não são uma segunda implementação nem aceites já cumpridos.

O novo host deve iniciar com configuração própria e automação desligada.
Planos, grants, PIDs, boot IDs e caminhos antigos não devem ser reativados ou
reescritos para parecerem locais. Backups/diário exportados servem à inspeção e
recuperação explícita; não restaurar sobre dados existentes automaticamente.

## Rotina de qualidade

Um incremento por contrato, teste focado que reproduza a falha, mudança ligada
ao produto, suíte pertinente e registro de evidência. Usar `uv.lock`; atualizar
dependências deliberadamente. Registrar limitações ao lado do resultado.
Evitar novos frameworks, executores paralelos e módulos sem integração.

Antes de encerrar cada rodada: `git diff --check`, revisar o diff, atualizar
esta passagem e apontar a próxima ação objetiva. Commits/PRs devem explicar
problema, comportamento final e validação; não fazer merge sem pedido.

## Recuperação organizada — 2026-10-26

Raiz única neste host: `/home/misael/Projects/Folego`. Checkout existente realocado sem duplicação, base `815cf002248e80e51010191ace556dbaaa2319ce`. Ambientes recriados por `./dev`; núcleo: 916 pass/2 skip; Qt offscreen: 1133 pass/2 skip. Isso não aprova compositor físico nem soak de duas horas. Próxima tarefa continua sendo retenção segura dos temporários administrados; automação permanece desligada.

## Runtime /run/user cheio — 2026-10-28

Caso real: `/run/user/1000` a 100% por `forge-sessions/1bf5a050/audio.raw` (1,5 GB) de uma
sessão BlastEm do SGDKForge cuja árvore foi adotada pelo `systemd --user`. O plano tmpfs
protegia tudo corretamente, mas não dizia por quê nem qual o caminho seguro.

- `folego tmpfs diagnose [--json]` (somente leitura): maiores itens do volume mais cheio,
  maiores arquivos, holders com raiz da árvore e marca de árvore órfã, dono conhecido e
  comando oficial de encerramento (`actions/tmpfs/diagnosis.py`, `OWNER_HINTS`). Não sinaliza.
- `folego tmpfs runtime-size [--vezes N --confirmar]` e controle na aba tmpfs: 1×–4× do tamanho
  atual com teto de 65% da RAM (`core/runtime_size.py`). Aplicar é um único `pkexec` com
  argumentos posicionais: drop-in `/etc/systemd/logind.conf.d/60-folego-runtime-size.conf`
  (`RuntimeDirectorySize`) + remount imediato preservando conteúdo. Fila própria de 180 s para
  a senha; bloqueado enquanto houver resultado desconhecido.
- Validação: `./dev check` 928 + 1149 pass (2 skips cada); CLI real no host mostrou o
  `audio.raw`, o PID 1915399 como árvore órfã e opções 1482/2964/4446/5928 MiB; aba renderizada
  offscreen com dados reais. Não validado: compositor KDE real. O encerramento da sessão SGDKForge pelo `session_coordinator.py stop` não foi
  executado pelo agente (permissão negada); continua pendente com o usuário.
- Aplicação real em 28/10 pelo usuário: `./dev run tmpfs runtime-size --vezes 2 --confirmar`
  levou `/run/user/1000` de 1.554.046.976 para 3.107.979.264 bytes (`df`: 2,9 GB, 1% usado), drop-in
  `/etc/systemd/logind.conf.d/60-folego-runtime-size.conf` com `RuntimeDirectorySize=2964M`;
  os 36 itens do runtime permaneceram. A sessão SGDKForge que enchia o volume foi encerrada pelo
  `stop` oficial; o `audio.raw` dela não existia mais no momento da cópia (corrigido no SGDKForge,
  commit local `e80538de`, push bloqueado pelo registro de recuperação daquele projeto).

## Atalhos de inicialização — 2026-10-28

`src/folego/shortcuts.py`: a cada abertura da GUI (e por `folego shortcuts`) cria o atalho no menu e na
Área de trabalho se faltar, apontando para `run.sh` do checkout (ou o entrypoint instalado); atualiza
somente arquivos com `X-Folego-Managed=true`; preserva atalhos do usuário e symlinks; nunca autostart.
Validação: 8 testes; `./dev check` 936 + 1157 pass (2 skips cada); no host criou
`~/.local/share/applications/folego.desktop` e `~/Área de trabalho/folego.desktop` (válidos no
`desktop-file-validate`), segunda execução `present`, e `gio launch` do atalho da Área de trabalho abriu a
janela real no KDE (instância própria encerrada com SIGTERM).

## Visão padrão redesenhada — 2026-10-28

Padrão comum de painéis de manutenção (o artigo de referência do Medium não pôde ser lido; o usuário
aprovou seguir o padrão): navegação lateral (`SidebarTabBar`, abas West com rótulos horizontais), topo
com medidor de folga (`HealthGauge`: menor fração livre entre memória, swap e tmpfs; veredito e cor do
mesmo relatório de saúde do título) e uma ação principal que só leva à recomendação mais urgente,
cartões por recurso (memória, CPU, swap/zram, temporários; nível em palavra e cor, limiares oficiais),
recomendações com estado vazio e atividade recente com os detalhes da amostra. Nenhum comportamento
de ação mudou; nada novo executa efeito.
Validação: 4 testes novos; `./dev check` 936 + 1161 pass (2 skips cada); janela real no KDE capturada
quatro vezes durante os ajustes (rótulos rotacionados, abas altas e detalhes cortados corrigidos).
Para rodar o gate foi preciso remover 17 workspaces de QA desta sessão (o wrapper recusa com 20
retidos); os 3 anteriores a 28/10 foram preservados.

## Modo widget — 2026-10-28

Botão "⧉ Modo widget" na visão central: abre o controle compacto como widget flutuante (cartão sem
borda, mini medidor, RAM/CPU/Swap/Temp, botão "⤢ Abrir Fôlego" que volta à UI padrão e recolhe o
widget) e recolhe a janela para a bandeja (`hide_window` mantém a garantia de caminho de volta).
O widget nunca recebe foco, fica fora da barra de tarefas e no Wayland usa `startSystemMove`.
Keep-above no Plasma/Wayland não é possível pelo app: `ui/kwin_rule.py` cria, com confirmação, uma
regra do KWin só para o widget (app id `folego`, título exato; acima, sem borda, fora de barra/Alt+Tab,
sem foco, posição inicial no canto inferior direito) via kwriteconfig6 + reconfigure; preserva outras
regras; `folego widget-rule [--remover]`. Recusa fica gravada para não perguntar de novo.
Validação: 10 testes novos/ajustados; `./dev check` 940 + 1170 pass (2 skips cada); execução real no
KDE/Wayland: janela recolhida, bandeja presente, widget visível com dados reais (sem criar a regra).
Pendente: aplicar a regra do KWin no host real (decisão do usuário) e validar keep-above/posição.

## Avaliação do projeto — 2026-10-29

Revisão da base `5575ea06f15103dd28e071b04b6df3ef37c0db81`, igual ao SHA remoto
da branch de continuidade e do PR #1. Pedido de avaliação: nenhum código de
produção corrigido nesta rodada. Arquitetura CLI/core sem Qt, coordenador e
proteções têm cobertura ampla; isso não fecha os contratos dos caminhos novos.

Achados reproduzidos, em ordem de prioridade:

1. **P1 — configuração persistente alterada apresentada como recusa.**
   `core/runtime_size.py:apply_command` substitui o drop-in antes de chamar
   `mount`; uma falha de remount deixa o arquivo novo. Já
   `cli.py:_cmd_tmpfs_runtime_size` converte qualquer retorno não zero em
   `recusa`, sem ID/intenção no coordenador. Prova: corpo do shell executado
   sem pkexec, com todos os destinos em árvore descartável e `mount` simulado
   retornando 32; o drop-in novo permaneceu. CLI simulada retornou `recusa`.
   Correção: integrar no coordenador, preservar estado anterior, registrar as
   etapas e reconciliar configuração persistente e montagem; falha após efeito
   precisa de resultado parcial/desconhecido e recuperação explícita.
2. **P1 — resultado desconhecido permite repetir o resize na GUI.**
   `ui/tmpfs_tab.py:show_runtime_result` ignora `outcome=desconhecido`, mostra
   “runtime não alterado” e solicita opções; a resposta reabilita o botão sem
   preencher `_uncertain_text`. Prova com payload de timeout e atualização
   simulada. Correção: usar o bloqueio de incerteza também neste fluxo, com ID
   estável e reconciliação antes de permitir outra mutação.
3. **P1 — falha ao ler regras do KWin pode desativar regras alheias.**
   `ui/kwin_rule.py:_rules` ignora o código de saída de `kreadconfig6` e usa
   stdout vazio como lista vazia. `install` então grava somente a regra própria
   em `General/rules`; `remove` pode gravar lista vazia. Prova com ferramentas
   simuladas: lista inicial `existing-user-rule` substituída por `folego-widget`
   após erro de leitura. Correção: recusar antes de qualquer escrita quando a
   leitura não for comprovada e preservar a configuração anterior.
4. **P2 — corrida no registro de filhos curtos.** `cli.py:_session_run` inicia
   o comando antes de registrar a sessão; se ele já saiu, `register` recusa o
   zumbi e um comando `exit 0` vira erro 1. A CI do PR #1 já falhou assim
   ([run 40795479345](https://github.com/Misael-art/Folego/actions/runs/40795479345),
   939 pass / 1 fail / 2 skip). Reproduzido localmente atrasando apenas o registro
   de um filho descartável. Correção: coordenar lançamento/registro e término,
   preservando o código real e a proteção dos filhos ainda vivos.
5. **P2 — painel confunde ausência de recomendações com saúde.**
   `core/suggestions.py:suggest` não cobre tmpfs; `DashboardTab._sync_rows`
   apresenta “Tudo dentro do orçamento” sempre que não há sugestões. Provas:
   runtime 100% cheio com medidor “Crítico”, e meminfo ausente com medidor
   “Desconhecido”, ambos com texto de recursos dentro do orçamento. Correção:
   cobrir tmpfs/inodes e derivar o estado vazio do relatório de saúde/frescor,
   com navegação para a aba de temporários.

Verificação no host atual, Python 3.14.7, ambientes existentes do `./dev`,
HOME/XDG privados, temporários em disco e suítes sequenciais:

- `./dev check`: **939 passed, 1 failed, 2 skipped** no perfil headless;
  parou antes de Qt. `test_backup.py::test_roundtrip_property` gerou
  `FlakyFailure`: uma execução levou 328,57 ms (deadline 200 ms) e a repetição
  interna 11,44 ms. Não se alterou deadline/limite nem se aprovou o gate.
- `./dev test`: **1170 passed, 2 skipped**, 30,27 s, Qt offscreen.
- Seis provas isoladas + repetição focada do teste de backup: **7 passed**;
  prova adicional do KWin: **1 passed**. As provas afirmam os comportamentos
  defeituosos observados; não são testes de aceite de uma correção. Backup
  passou na repetição focada; a falha anterior continua registrada.
- Evidência local, descartável e fora do Git: `.scratch/dev-tests/run-_rab54lb`,
  `run-29la1x1v`, `run-4poe65yr`, `run-t9dqu524` (logs/run.json), e
  `run-review-20261029/test_assessment_probes.py` (sete provas). O relato acima
  preserva os resultados no Git. Dois skips de Edge ausente permanecem.
- Revisão documental e `git diff --check`; não se aplicou regra do KWin,
  redimensionamento privilegiado, limpeza ou efeito em processo alheio.
  Compositor físico e soak não foram exercitados nesta avaliação.

Lacunas conhecidas permanecem: retenção dos 256 temporários sem lease/término
comprovado (`safely/jobtemp.py`), plano/ID confirmado no pai para todas as
mutações, prazo total e cancelamento, histórico sem compactação, soak real de
7200 segundos e matriz física de desktop. Próximo incremento recomendado:
fechar os três P1 acima com regressões nos fluxos oficiais, depois a corrida
de sessão/CI e a retenção segura; automação continua desligada.


## Correções da avaliação e apresentação pública — 2026-10-29

Implementação em `fac2d2b377fa6395885b059cdb50f74d60d68bf7`, sobre a avaliação `2fff195`.
Os cinco achados receberam correção integrada e testes de regressão:

- Resize usa `actions/tmpfs/runtime_size.py`, o coordenador comum e intenção
  durável. A consulta entrega o plano v2 com tamanho exato/ID; a GUI preserva
  esse plano. O filho revalida volume, UID, identidade e capacidade antes do
  efeito, preserva a configuração anterior quando existe e deixa recibo de
  término. Falha após gravar configuração é parcial; falta de prova é desconhecida.
- Timeout conserva o ID no pai, bloqueia repetição e reapresenta operações
  pendentes após reabrir a aba. O botão “Verificar operação pendente” e
  `tmpfs runtime-size --reconciliar ID --json` verificam recibo e estado atual
  sob trava; não executam o resize novamente. Sem recibo comprovado, permanece
  desconhecido. Backups/recibos ficam ao lado do drop-in com sufixos por ID e
  não são removidos automaticamente.
- KWin recusa erro de leitura antes de qualquer escrita e preserva regras
  alheias. A GUI apresenta indisponibilidade em vez de propagar a exceção.
- Sessões registram filhos próprios ainda não coletados mesmo se já encerrados;
  registro avulso de zumbi continua recusado e o código real do comando é preservado.
- Painel recomenda a aba de temporários por ocupação/inodes e diferencia
  ausência de recomendação de ausência de evidência. Pausa/frescor invalidam
  também medidor, cartões e mensagem vazia.

Validação final com Python 3.14.7 e Qt 6.12.0:

- Focados: **135 passed**. Após a revisão final, `./dev check`: **952 passed,
  2 skipped** headless (18,34 s) e **1187 passed, 2 skipped** Qt offscreen
  (29,03 s), sequencialmente. Os skips continuam sendo Edge ausente.
- O teste de backup antes instável passou sem mudança de prazo ou remoção de
  verificação; isso não é uma afirmação de que toda variabilidade de I/O foi eliminada.
- Janela própria no KDE/Wayland real, HOME/XDG privados e dados sintéticos:
  exposição da janela, navegação pelo alerta tmpfs, bloqueio de timeout e
  invalidação de frescor passaram. `./dev gui` abriu em HOME próprio e permaneceu
  por 5 s; somente essa instância foi encerrada com SIGTERM. Nenhum efeito
  privilegiado, regra do KWin ou sinal a processo de trabalho foi aplicado.
- Shell privilegiado testado sem pkexec em árvore descartável, com ferramentas
  simuladas; a aplicação real do novo resize via polkit/remount não foi repetida.
- Logs finais locais: `.scratch/dev-tests/run-g0z90paq` e `run-wd7tp0ii`.
  Evidências adicionais em `run-review-20261029/native-demo` e `official-smoke`.
  Logs/manifestos da primeira rodada e do foco inicial foram preservados nessa
  raiz de revisão antes de remover somente os próprios workspaces regeneráveis
  já concluídos. O limite de revisão de QA permanece 20; revisar retenção antes
  de abrir novas rodadas, sem elevar o teto ou limpar evidência alheia.

Apresentação preparada: README com banner SVG próprio, captura real com dados
sintéticos, instruções, recursos, CLI e limites; licença MIT, metadados SPDX,
avisos de terceiros, guia de contribuição e modelos de issue/PR. Links locais,
SVG e `License-Expression: MIT` do pacote instalado foram verificados. A captura
`docs/assets/dashboard.png` não expõe dados do host.

A publicação pública foi solicitada explicitamente pelo usuário. Revisão local
prévia: 785 blobs históricos (22.418.992 bytes) sem correspondência aos padrões
procurados de chaves privadas, tokens GitHub/OpenAI/AWS e credenciais em URL;
109 capturas rastreadas revisadas por folhas de contato, com inspeção adicional
individual. Isso não é garantia universal de ausência de informação sensível.
A publicação usa a branch de continuidade como padrão para apresentar esta
versão, preservando `main` e o PR #1. Não há merge ou release de produto neste lote.

Continuam pendentes retenção segura dos temporários, demais planos/IDs no pai,
prazo total/histórico e matriz física/soak de duas horas. Automação permanece
desligada. Próximo incremento técnico: retenção com identidade/lease e orçamento,
sem adotar ou apagar diretórios ambíguos.

### Publicação confirmada

Repositório **público** em https://github.com/Misael-art/Folego, licença **MIT**
reconhecida pelo GitHub e branch padrão `codex/portable-handoff-20261024`.
Apresentação e código publicados em `3f770b19dbff7e1b12a1620b4684a4673b3508b8`;
README e as duas imagens conferidos por leitura anônima e igualdade com os
arquivos locais. Descrição e dez tópicos aplicados; PR #1 atualizado e aberto.
CI desse SHA: núcleo sem Qt, Qt offscreen e contratos CLI **success**, tanto
no push quanto no PR; CodeRabbit skipped. Nenhum merge ou release foi criado.
Recibo local: `run-review-20261029/anonymous-publication-verification.json`.

## Avaliação: supervisão da acessibilidade do desktop — 2026-10-29

Pedido novo: Fôlego acompanhar entrada/acessibilidade, espelhar estado por
dispositivo e solicitar reparo manual ou automático, aguardando intervenções
dos outros projetos. Esta rodada avalia viabilidade, dependências e aceite;
não implementa nem ativa um executor novo. A solicitação de automação para
acessibilidade não amplia autorização para limpar dados, sinalizar trabalhos,
parar containers ou habilitar o executor genérico de recursos do Fôlego.

### Estado verificado e fontes oficiais existentes

- Fôlego em `e86d7d2`: há coleta de recursos, adapters somente leitura,
  coordenador, diário e workers; não há monitor ou executor de acessibilidade.
- PhaseZero, código verificado em `83c50a60`: o backend oficial é
  `linux/steamdeck/desktop_session.py`, registrado por
  `~/.config/phasezero/desktop-session.json`; CLI `pz steamdeck input status`.
  Guardião de entrada e watcher do teclado estavam ativos/habilitados na
  consulta. Supervisor `phasezero-controller-desktop.service` não instalado.
- RetroFE mantém propriedade do perfil Steam e atalhos em
  `Tools/launchers/retrofe/steam_desktop_session.py`; seu
  `desktop_environment.py` já delega a política local ao backend registrado
  do PhaseZero. Guardião de recuperação também estava ativo/habilitado.
- Consulta oficial de status retornou processo com exit 0, mas `ok=false`,
  `desktopReady=false`, `ownershipRecovered=true` e `touchscreen=missing`.
  USB observado, dispositivos enumerados pelo KWin habilitados, teclado virtual
  disponível em modo 1 e áudio enumerado sem mute. Enumeração não comprova
  movimento, clique, caractere digitado, toque físico, audição ou fala.

### Lacunas que precedem a automação coordenada

1. **Não existe exclusão mútua comum de reparos.** `guardian.lock` do PhaseZero
   protege instâncias de `watch`; `reconcile`/`capture` não adquirem essa mesma
   trava de operação. RetroFE tem locks próprios de perfil/atalhos, e o
   coordenador do Fôlego protege somente seus participantes. Ler “active” no
   systemd ou conferir lease antes do efeito não elimina a corrida posterior.
2. **Contrato de saúde/propriedade ainda precisa de qualidade explícita.** O
   status do PhaseZero não pode ser interpretado só pelo exit code; leituras
   vazias/indisponíveis e erros ao verificar identidade precisam continuar
   desconhecidos. A leitura booleana `process_alive` existente exige revisão
   de falhas de observação antes de servir como autorização ao Fôlego.
3. **Containers não estão cobertos como donos de dispositivos.** O adapter
   atual do Fôlego lista containers/imagens/volumes, não acesso a `/dev/input`.
   Dispositivo passado ao container continua sendo recurso do host. Identificar
   descritor aberto não prova captura exclusiva; processos/projetos precisam
   cooperar com o mesmo contrato de propriedade.
4. **FTS e login são outro nível.** Touchscreen continua ausente. O reparo FTS
   restrito está no PhaseZero; fallback físico e persistência não homologados.
   Units de usuário em `graphical-session.target` não certificam entrada no
   greeter SDDM. Fôlego aberto depois do login não resolve sozinho bloqueio
   ocorrido antes dele. Usar [systemd.special](https://freedesktop.org/software/systemd/man/latest/systemd.special.html#graphical-session.target)
   e [documentação Docker](https://docs.docker.com/engine/containers/run/#runtime-privilege-and-linux-capabilities)
   como referência desses limites.

### Incrementos e aceite propostos

| Ordem | Integração | Dependência e aceite |
| --- | --- | --- |
| 1 | Monitor somente leitura, CLI e painel Entrada/Acessibilidade | Usar registro do backend, validar schema/owner e orçamento total; representar saudável/degradado/desconhecido/ausente conforme capacidades do host. Pode avançar sem esperar reparo FTS. |
| 2 | Protocolo comum e reparo manual | Estender o backend oficial, sem copiar sua política para Fôlego. Todos os caminhos envolvidos publicam/adquirem lease/trava por domínio/dispositivo. Testar concorrência, falha, filhos vivos, reboot/PID reutilizado e falta de evidência em fixtures. |
| 3 | Supervisão automática limitada, independente da janela | Após o contrato comum: aguardar dono, reler estado, solicitar operação com ID, verificar resultado; cooldown, orçamento, disjuntor e intenção durável. Reconciliar timeout sem retry cego. Serviços existentes não significam que suas GUIs precisem ficar abertas. |
| 4 | Garantia operacional antes do login e transições físicas | PhaseZero é owner do reparo FTS/boot. Validar driver e toque real, SDDM, cold boot, logout/login, suspend/resume, dock/USB, Steam/Big Picture e frontend com emulador filho vivo. Falha física não pode ser aprovada por fixture. |

Fluxo requerido: observar → outro dono reparando/usando → aguardar sem efeito →
adquirir exclusividade e revalidar → intenção → pedir reparo ao owner → testar →
confirmar resultado ou manter parcial/desconhecido. Heartbeat vencido sozinho
não prova abandono. Trava ausente só é autoridade quando todos os writers usam
o protocolo. Nenhum restart global de KWin/Steam/USB nem reset de barramento
compartilhado deve ser usado como fallback automático.

Na interface: cards com ícone **e texto** para Deck/trackpads, toque, teclado
físico/virtual, mouse/controles externos, áudio/microfone; mostrar dono, última
verificação, motivo e estado “aguardando PhaseZero/RetroFE”. Botões “Verificar”
e “Solicitar reparo” usam o mesmo controlador e as mesmas portas de automação,
sem caminho manual que ignore propriedade. Tab/Enter, nomes acessíveis e
feedback sem depender só de cor fazem parte do aceite. Não gravar teclas ou
áudio para manter o monitoramento.

A política observada é teclado automático somente por toque na tela (modo 1),
com atalhos explícitos preservados. O termo “touchpad” no pedido pode significar
trackpad ou touchscreen; esclarecer antes de alterar esse comportamento. O
pedido termina por solicitar avaliação; implementação e ativação não foram
inferidas desta avaliação enquanto essa escolha de escopo estiver pendente.

Verificação desta rodada: leitura do anexo e dos fontes responsáveis,
`systemctl --user show` das quatro units, enumeração do kernel/KWin e CLI
oficial de status, sem gravação de configurações, coleta de teclas, restart,
sinal ou reparo no host. Alteração apenas documental: revisar diff/referências;
não há nova contagem de testes de produto. Próximo passo concreto: incremento
1 e contrato comum do incremento 2, preservando os executores oficiais.

## Implementação: supervisão de entrada independente — 2026-10-29

O usuário aprovou avançar e corrigiu a premissa conjuntural: **PhaseZero pode
não existir no host**. A avaliação acima é histórica; esperar esse projeto
não é pré-requisito de implementação ou operação. Owner: Fôlego para observação,
política e reabilitação restrita de entrada no KWin; os responsáveis externos
continuam donos de seus perfis, drivers e recuperações específicas.

### Incremento integrado

- Nova CLI `accessibility` e sexta aba, cartões com ícone/texto para oito
  capacidades e estado espelhado na central. Coleta por worker, comandos por
  QProcess e dados antigos/incompletos sem aprovação implícita. A central ganhou
  rolagem após a QA Wayland reproduzir altura excessiva com fontes/mensagens
  reais; navegação e controles continuam acessíveis em 800×600.
- Backend nativo Linux/KWin, sem Qt em core/actions/CLI e sem executar caminhos
  do registro de terceiros. Outros desktops e dependências ausentes preservam
  observações possíveis e informam o reparo não suportado. Identidade inclui
  boot, dono único D-Bus/UID, event e chave física; duplicidade protege.
- Único efeito: `enabled=true` de entrada identificada, seguido de leitura.
  Política própria captura somente estados habilitados, preserva desconectados
  e incorpora hotplug saudável. Não altera drivers, Steam, atalhos, perfis,
  áudio, USB, login do sistema, containers ou processos de trabalho.
- Coordenador/diário existentes, intenção durável, ID estável, reconciliação
  sem reaplicar, cooldown 60 s, até três tentativas/h e disjuntor persistente.
  Resultado incerto continua pendente; rearmar exige revisão explícita e
  configuração habilitada comprovada, sem operações pendentes.
- Leases genéricos para aplicações cooperantes, com boot/PID/starttime, filhos,
  slots estáveis e trava comum. Filho vivo/desconhecido e reparador morto
  preservam propriedade/incerteza. Schemas desconhecidos não liberam recursos.
  Docker/Podman presentes são consultados com campos restritos de dispositivos;
  exposição/consulta desconhecida bloqueia. Integrações legadas ativas ou
  desconhecidas aguardam sem serem interrompidas.
- Unit de usuário `folego-accessibility.service`, independente da janela,
  vinculada à sessão gráfica e opcional em instalações novas. A autorização
  específica de monitoramento/ativação foi registrada no AGENTS; não habilita
  o executor genérico de recursos nem arquivamento de fixtures.

Operação, matriz por host, pausa, desinstalação e protocolo estão em
[ACESSIBILIDADE.md](ACESSIBILIDADE.md). O README público distingue claramente
a política de entrada do executor automático de recursos ainda desligado.

### Evidências e limites

- Gate final `./dev check`, Python 3.14.7 gerenciado, HOME/XDG privados,
  suítes sequenciais: **994 passed, 2 skipped em 17,69 s** sem Qt e
  **1236 passed, 2 skipped em 28,37 s** com Qt 6.12.0 offscreen; diff check aprovado.
  Logs/run.json: `run-a1i86z0r` e `run-pooobcvm`. Os dois skips em cada perfil
  exigem Edge real ausente. Regressão final de consultas: 42 testes headless
  focados aprovados em 1,30 s antes desse gate completo.
- Primeira ampliação focada: 79 passed/3 failed. Corrigidos o seam do teste
  da consulta do diário e o piso da janela, sem afrouxar o aceite. A repetição
  passou com 82 testes. A QA nativa posterior encontrou 800×652 com mensagens
  reais: as duas tentativas falhas foram preservadas; rolagem corrigiu a causa.
- QA KDE/Wayland real em HOME próprio: janela exposta em 800×600 e 1280×800,
  navegação da central à aba, foco por Tab, cancelamento sem despacho e
  operação desconhecida impedindo retry. Consulta nativa do host somente
  leitura: KWin, entradas habilitadas e PhaseZero ativo. Launcher oficial
  `./dev gui` sobreviveu cinco segundos em HOME próprio; só seu processo
  foi encerrado. Capturas são do cliente em compositor real, não certificam
  arraste, toque físico ou leitor de tela.
- A regressão de prazo/saída usa exclusivamente consultas e descendentes
  descartáveis. Inclui líder encerrado com filho mantendo pipes: o grupo
  próprio é encerrado antes de reaproveitar/recolher sua identidade.
- Fontes, unidades, diário, orçamento, perda de resposta, PID reutilizado,
  boot anterior, filhos vivos/desconhecidos, containers, host sem PhaseZero,
  backend ausente e hotplug têm testes. Nenhuma entrada física foi desabilitada
  como fixture; nenhuma unit de terceiro foi reiniciada.

Evidência local privada em `.scratch/dev-tests/run-review-20261029/`:
`accessibility-native-3/{report.json,launcher-report.json,activation.json}` e
capturas; tentativas 1/2 e logs/run.json anteriores permanecem identificados.
Só gerados próprios concluídos e revisados foram removidos após preservar logs,
para respeitar o teto de vinte workspaces; guardas não foram ampliadas.

### Ativação autorizada neste host

Executados `./dev run accessibility enable --confirmar --json` e
`./dev run accessibility install --confirmar --json`. A unit do Fôlego foi
verificada `enabled`, `active/running`, status 0, com heartbeat recente e zero
reinícios observados. Política habilitada, baseline vazio e nenhuma operação
pendente: ciclo **waiting**, aguardando o PhaseZero ativo. Isso confirma a espera,
não comprova reparo físico ou transição após reboot. Não foram parados os
guardiões existentes, e o executor automático de recursos continua desligado.

A exclusividade só existe entre participantes do protocolo. Aplicações
não cooperantes podem intervir após a leitura; inventário não cobre todos os
descritores, capturas exclusivas ou daemons remotos. Não declarar garantia
universal de acessibilidade. FTS ausente, boot/SDDM, login/logout, suspensão,
dock, atalhos Steam, leitor de tela e soak contínuo de duas horas continuam
pendentes. Próximo passo: integrar writers interessados ao protocolo e validar
essas transições no alvo físico, sem desligar entradas de trabalho para testes.

### Fechamento e publicação

Implementação, testes e documentação publicados no commit
`02db56c8d7399ddb3e8ba546f66358ec01f9f73f`, na branch padrão de continuidade
`codex/portable-handoff-20261024`; SHA remoto conferido. Repositório público e
licença MIT novamente confirmados. [PR #1](https://github.com/Misael-art/Folego/pull/1)
reutilizado, aberto e atualizado com o comportamento final e seus limites.
CI desse SHA: núcleo sem Qt, Qt offscreen e contratos CLI **success** no push
e no PR; CodeRabbit/Sourcery **skipped**. Nenhum merge ou release.

Após atualizar o código de consultas, somente a unit do Fôlego foi reiniciada
para carregar a versão validada. Consulta final: `enabled`, `active/running`,
`ExecMainStatus=0`, `NRestarts=0` (reinícios por falha), heartbeat recente,
política habilitada, ciclo `waiting` pelo PhaseZero e nenhuma operação pendente.
Diário do host: **zero intenções de reparo de acessibilidade**. O fechamento
subsequente altera apenas este registro, sem mudar o código testado.

### Correção de teste temporal descoberta na CI de fechamento

A CI de `a65a0027c5f76b30f80c50509c84663c5f8fa3e9` aprovou todos os jobs do PR,
mas o Qt do push falhou no teste **preexistente**
`test_file_changed_mid_read_is_not_certified`: 1235 passed, 2 skipped e uma
falha. [Job preservado](https://github.com/Misael-art/Folego/actions/runs/40978896214/job/123813676422).
O leitor retornou corretamente “em andamento” quando seu passo excedeu 10 ms;
o teste assumia que o diagnóstico final ocorreria na primeira chamada. Isso
não demonstra uma falha do novo reparador nem autoriza aumentar o orçamento.

A fixture agora injeta o relógio já suportado pelo leitor, isolando a mudança
de arquivo da latência do runner. Outra regressão expira explicitamente o
mesmo orçamento de 10 ms durante a mudança e exige estado não certificado,
seguido de revalidação que lê o conteúdo novo. Nenhum limite ou código de
produção foi alterado. Focados: `./dev test-headless tests/test_history_reader.py`,
**12 passed em 0,44 s**. Resposta/log da CI preservados em
`accessibility-native-3/failed-ci-job.json`; não se apagou a falha nem se
reexecutou o job para obter verde sem uma correção.

Gate após corrigir a fixture: `./dev check`, mesmas ferramentas, perfis privados
e execução sequencial, **995 passed, 2 skipped em 19,66 s** sem Qt e
**1237 passed, 2 skipped em 32,50 s** com Qt. Diff check aprovado; logs/run.json
em `run-2usf6g4u` e `run-3ay4598a`. O código de produto segue o SHA `02db56c`;
este incremento altera apenas o teste e o presente registro de continuidade.
