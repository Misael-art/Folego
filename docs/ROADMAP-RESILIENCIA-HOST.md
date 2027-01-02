# Roadmap de resiliência do host

Atualizado em 30/12/2026. O Fôlego observa, explica e protege sua coleta e as
capacidades com recuperação autorizada. PhaseZero, SteamZero, RetroFE,
KDE/BigLinux e serviços do sistema mantêm seus responsáveis. As intervenções
seguem contratos específicos de identidade, coordenação e confirmação.
O diagnóstico de reinício abrupto permanece **indeterminado**.

## Limitação persistente no Jupiter em 30/12

Após o registro de 400 MHz às 03h33, a limitação voltou a aparecer desde as
primeiras leituras do boot seguinte. Houve amostras com as oito CPUs perto de
400 MHz, GPU a 200 MHz e ACPI entre 66 e 74 °C. O indicador de limitação
zerado no quadro da APU não permite apontar nem excluir uma causa física.
Às 05h30min36s, uma única CPU chegou a 1,70 GHz e as outras sete continuaram
perto de 400 MHz. Às 05h30min51s as oito voltaram a esse piso. O teste de
regressão preserva essa distribuição para evitar uma falsa recuperação.
O kernel observado não expôs RPM do Deck. O ruído relatado pelo usuário
não fornece uma medição de rotação.

A [b27](RELEASE-0.2.0b27.md) detecta o piso sem referência anterior, adia novas
cargas participantes, observa a APU e identifica a disponibilidade do tacômetro.
Adiciona margens progressivas, uma janela compartilhada de recuperação e
histórico rotativo sob saturação. Em uso normal, verificar a primeira recuperação
espontânea com registros de frequência, temperatura, alimentação e potência
antes e depois. Preservar o teste de estabilidade para uma janela com margem
comprovada. Não induzir aquecimento nem descarregar a bateria para reproduzir.

## Diagnóstico após o travamento de 28/12

A [prévia b26](RELEASE-0.2.0b26.md) identifica a saturação efetiva da cota e
preserva uma janela por incidente, mesmo após a rotação da contingência. A coleta
agora correlaciona os relógios, vídeo, resposta do desktop, paginação e atividade
por sessão. O launcher participante verifica a margem ao longo do trabalho e
o wrapper usa um ponto de espera entre os perfis de teste.

Próxima validação em uso normal com monitor externo. Comparar a evolução das
saídas de vídeo, o pulso da interface e os consumidores de CPU antes de um
eventual incidente. Preservar as lacunas como desconhecidas. Medir também o
atraso máximo da interface nas duas horas contínuas do ensaio original.

## Reinício de 13/12 e desempenho do Jupiter

Horários de São Paulo. A consulta em modo de leitura dos dois segmentos de
auditoria até 20h06 reuniu 23.431 amostras em 37 boots desde 23/11. A cobertura
varia conforme a versão e a sessão. Desde 09/12 houve 796 consultas de
admissão, 534 liberadas e 262 adiadas. Os motivos se sobrepõem. Houve atividade
de swap em 212 adiamentos, pouca margem de memória em 73, concorrência em 45,
pressão em 3 e espaço em 1. Consultas repetidas podem corresponder ao mesmo
trabalho. A última admissão no boot investigado foi às 18h41.

| Horário de 13/12 | Evidência |
| --- | --- |
| 16h17 | No boot anterior ao investigado houve erro de Wayland e falha no bloqueador de tela após retomada. O boot seguinte começou às 16h18. |
| 19h15min36s a 19h16min39s | CPU do host passou de 39,6% a 96,9%. A leitura dos processos passou de 56 ms a 2.156 ms. A temperatura registrada caiu de 81 °C a 60 °C. |
| 19h17min44s | Leitura dos processos em 2.405 ms, cerca de 46 vezes a mediana de 52 ms do boot. O tempo decorrido também inclui esperas do coletor. |
| 19h21min53s | Última amostra com 7,59 GiB disponíveis, 53 °C, alimentação externa e bateria a 8,531 V. A leitura dos processos ocupou 1.708 dos 1.790 ms da coleta. |
| 19h22min19s a 19h25min28s | O journal parou cerca de 26 s depois da última amostra. O boot seguinte recuperou o log do Btrfs e indicou fechamento incompleto do journal. Não há sequência normal de desligamento registrada. |

Das 4.395 leituras com duração disponível desde 09/12, seis levaram pelo menos
um segundo. Quatro ocorreram nesses minutos. Nos seis últimos pontos a CPU
variou de 68,8% a 96,9%, com pouca espera por memória e disco. O próprio
Fôlego passou de 2,8% de uma CPU lógica às 19h13 para 38,9% a 47,9% ao fim.
O atraso amostrado do timer da GUI ficou entre 0 e 14 ms, sem medir a
resposta do compositor ou das outras aplicações.

Às 19h16, o processo de microfone do BigLinux liderou com 92,4% de uma CPU
lógica. O journal mostra partidas repetidas dos filtros perto da mudança.
Nas cinco amostras seguintes, processos ChatGPT lideraram. As árvores do
Codex consumiram o equivalente a 2,5 a 3,9 CPUs lógicas, com cobertura parcial
em quatro pontos. Já havia duas raízes antes da degradação. Esses valores
podem se sobrepor. Falta uma série por serviço e frequência de CPU
para explicar a perda de desempenho. Não há base para atribuir o corte a um
agente, aos filtros ou ao calor. O pico de 90 °C ocorreu às 17h13.

Não apareceu registro conclusivo de OOM, panic, erro de hardware, reset da GPU
ou desligamento térmico no fim do boot. Contadores de erro Btrfs e bootstatus
dos watchdogs consultados estavam zerados. Não foi encontrado pstore arquivado
e a leitura direta estava restrita. Um defeito nos segundos sem coleta continua
possível. A linha do tempo detalhada atingiu 32 MiB em 10/12. A auditoria
SQLite continuou em outro segmento e permitiu reconstruir parte do episódio.

### Próximas verificações em uso normal

A prévia 0.2.0b21 implementa os primeiros passos dessa investigação.
A frequência mediana é comparada com uma referência recente sob alta
ocupação, no mesmo boot e na mesma condição de alimentação. A queda precisa
persistir por 15 s. A linha do tempo prioriza uma amostra quando há queda
sustentada ou inventário de mais de 1 s com CPU acima de 85%, com uma
antecipação por minuto. Os limites e a janela de contingência continuam válidos.

O coletor recorrente espaça inventários de processos e tmpfs depois de duas
leituras caras, sem reutilizar dados antigos como atuais. Energia, temperatura
e PSI continuam na cadência normal. A auditoria registra o pior atraso do
timer da interface do Fôlego em 60 s e uma consulta de leitura ao KWin em KDE
Wayland. A consulta mede resposta D-Bus. Outras aplicações continuam cobertas
por métricas de carga e pelo marcador manual de lentidão.

O diagnóstico correlaciona partidas repetidas das duas units de filtro do
BigLinux no journal da sessão. O alívio cooperativo também pode usar a queda
sustentada de frequência. Depois do recibo de entrega, a GUI exige duas
amostras comparáveis das mesmas árvores para relatar redução de CPU.
Trocas de processos, leituras parciais e falta de recibo deixam a redução
sem confirmação. A diferença observada não atribui a redução ao aviso.

1. **P0** Conferir no próximo boot natural a continuidade das seis amostras
   de contingência e o intervalo até o último evento. Validar com o responsável
   do sistema a preservação de pstore e o início da coleta antes da GUI.
2. **P1** Cruzar frequência por CPU, atraso da interface, PSI e custo do
   inventário. Se a leitura completa ficar cara por várias amostras, espaçar
   apenas as consultas opcionais, preservar energia e temperatura e bloquear
   decisões que exijam inventário fresco. Comparar p95 e lacunas em uso real.
3. **P1** Em nova lentidão, marcar o episódio, adiar a próxima carga e reduzir
   a concorrência da tarefa participante em ponto seguro. Medir a recuperação
   em dois intervalos antes de retomar. Correlacionar reinícios dos filtros
   com custo por serviço. Preservar áudio, agentes e sessão.
4. **P2** Medir se o agente de fato reduziu o trabalho após o aviso. Ampliar
   confirmação cooperativa por integração suportada. A detecção de processos
   adicionais permite observação e proteção, sem controle desses clientes.

## Continuidade entre desenvolvimento e prévia — 12/12

- A prévia integrada inclui a opção de evidência de cortes e os controles de
  auditoria, temperatura e admissão da b19. Conferir o conteúdo do wheel com o
  SHA do CI e validar leitura e apresentação no host a cada atualização.
- O inventário de QA identifica a lotação de raízes e as evidências que
  precisam ser preservadas. Uma operação de realocação de QA continua pendente
  de identidade verificável, destino persistente, recibo, restauração e
  validação com uma árvore descartável.

## Continuidade da auditoria e custo de monitoramento — 09/12

Em 19.036 amostras de 30 boots, a auditoria atingiu o limite ativo
e parou em 08/12 às 17h59. A linha do tempo ficou a 516 bytes de seu teto
de 32 MiB. O p95 do coletor nos sete dias observados foi 1,24 s.

| Prioridade | Entrega | Critério de aceite |
| --- | --- | --- |
| P0 | Segmentos SQLite limitados e publicação da última amostra | Abrir novo segmento no limiar, manter os bytes antigos, preservar paginação, marcadores e inventário de referência |
| P0 | Janela térmica curta e independente da linha do tempo detalhada | Detectar pico no mesmo boot e sensor mesmo quando a linha do tempo está cheia, mostrar cobertura ausente ou antiga |
| P1 | Medir fases de coleta e economizar apresentação oculta | Separar duração da varredura de processos e tmpfs, evitar reconstruir tabelas de processos com a janela oculta ou minimizada |
| P1 | Instrumentar a admissão | Registrar decisão, motivos categorizados, páginas de swap e duração da medição. Avaliar limiares com dados de jornadas reais antes de qualquer mudança na margem |
| P1 | Acompanhar capacidade dos temporários | Preservar a migração das quatro raízes saturadas. Medir a recorrência do teto do cadastro de 16 raízes e dos tetos de histórico |

A validação de performance exige jornadas comparáveis com Codex e Claude Code.
As metas incluem reduzir o p95 do coletor e a latência de admissão e manter a
cobertura térmica. O ganho e a causa física dos cortes dependem de observação.

## Pedidos de encerramento e falhas de consulta — 11/11

O dossiê agora reconhece o reinício normal registrado pelo logind, além de
desligamento, parada, kexec e reinício do espaço de usuário. Os campos `end_kind`
e `end_source` preservam o tipo e a origem no JSON. CLI e cartão Disco apresentam
o tipo conhecido com a ressalva de conclusão não comprovada. Um pedido de
encerramento não certifica desmontagem nem exclui uma falha posterior.

A consulta mantém uma entrada por boot, escopo de unit, limites de tempo e
orçamento global existentes. A saída precisa corresponder à mensagem completa;
frases embutidas em outro texto continuam desconhecidas. Quando todas as consultas
falham, o resumo informa a lacuna sem afirmar desligamento registrado. O registro
real das 05:41 foi consultado somente para leitura; nenhum reboot foi provocado.
Mensagens conferidas na
[implementação do logind](https://github.com/systemd/systemd/blob/main/src/login/logind-action.c).

## Revisão dos caminhos de autorrecuperação de 11/11

| Lacuna reproduzida | Correção e contrato exercitado |
| --- | --- |
| Perfil interno ausente virava desconhecido genérico | Diagnóstico específico para enumeração incompleta do Deck, com captura ALSA e preferência persistida comprovadas. Recuperação WirePlumber manual e automática opt-in pelo coordenador |
| Pendência de toque bloqueava microfone e saída de áudio | Escopo de efeitos compartilhado pelo diário, executor e GUI. Delegação de entrada protege todas as entradas do protocolo. Escopo legado incompleto protege todas as capacidades |
| Fonte virtual habilitada podia produzir sucesso sem captura física | Conferência do perfil, fonte física e das duas ligações de captura AEC/BigLinux antes de concluir o reparo |
| Falha KWin/lease de entrada bloqueava perfil de áudio independente | Revalidação por responsável e capacidade. A guarda de áudio depende de seu owner e preferências |
| Amostra repetida ou após lacuna podia completar a confirmação | Duas amostras distintas, recentes, do mesmo boot. Lacuna acima de 30 s reinicia a contagem |
| Timestamp futuro podia sumir do orçamento de perfis | Regressão do relógio bloqueia a solicitação e mantém tentativas e motivo visíveis |
| GUI não encaminhava consulta de perfil nem oferecia rearme específico | Roteamento pelo ID, seletor de operações e rearme por perfil. Perfil saudável com disjuntor aberto continua mostrando a suspensão |
| Resposta de configuração podia ser confundida com o reparo antigo pendente | Atualização da política preserva o ID do reparo e apresenta seu próprio resultado |
| Orçamento de energia se perdia ao reiniciar o processo | Histórico horário durável, incluindo devolução do perfil. Trava compartilhada entre instâncias do guarda |
| Devolução do perfil não gravava intenção própria | Novo ID ligado ao recibo anterior, intenção e orçamento antes do efeito, confirmação posterior e consulta após interrupção |
| Intenção interrompida de energia podia desaparecer sem confirmação | Estado desconhecido preservado quando o perfil observado não confirma o efeito. Boot divergente exige revisão |

A revisão percorreu os fluxos de diagnóstico, diário, política, monitor residente,
solicitação manual, GUI/CLI, perfil de energia e seus testes de falha. Os demais
efeitos continuam nos contratos existentes de seus owners. Permanecem os aceites
físicos de cold boot, suspend/resume, toque e voz após uma falha natural, além dos
itens de retenção e cobertura antes da GUI descritos abaixo. As tentativas horárias
anteriores à migração da energia eram voláteis e não podem ser reconstruídas.

## Evidência e limites que orientam o trabalho

- Os boots de 06/11 mostraram situações diferentes: perto de 23:42 havia ACPI
  em 97 °C e um `rustc` consumindo um núcleo; o boot de 23:50 durou cerca de
  14 segundos e teve abortos de `kscreen-doctor` antes da GUI; perto de 23:54
  havia ACPI em 83 °C, pressão de CPU elevada e 99 eventos Bluetooth HCI
  malformados. A troca de alimentação entre boots foi voluntária. Nenhum desses
  fatos prova a causa elétrica, térmica, de software ou de hardware do reset.
- O SD NTFS problemático não estava presente nos episódios posteriores. O
  contador Btrfs de corrupção acumulada era 6741, sem aumento observado; os
  demais contadores e o NVMe SMART não indicavam erro novo. `unsafe_shutdowns`
  é acumulado, não traz data de cada episódio.
- Em 07/11 às 09:11 houve novo corte. Build RetroDevStudio e QA Fôlego se
  sobrepuseram; `acpitz` marcou 100 °C com PSI memória/I/O alto durante essa
  janela. Na última amostra, ~3 minutos depois, ACPI 98 °C, bateria 68% em
  descarga, RAM disponível e PSI memória/I/O baixo. Nove objetos Git locais
  ficaram vazios, recuperados do SHA remoto; Btrfs sem delta novo. Isso torna
  a concorrência de cargas um risco observado, sem provar a causa física do
  reset. [Cronologia e recuperação](handoff/validation/reset-2026-11-07-0911.md).
- O histórico de 15 segundos só existe com a GUI monitorando. Um boot que
  termina antes de ela abrir não pode ser coberto por esse mecanismo. O journal
  perdeu o final de alguns boots; pstore está sem backend e os detectores de
  lockup estão desativados por flags de boot. Mudar flags/backend requer outra
  manutenção e teste específico, fora deste roadmap automático.
- A temperatura `acpitz` é da zona do sistema, não prova a temperatura da CPU.
  RPM só é mostrado quando existe sensor identificável. PSI de CPU mede tempo
  de espera por CPU, não percentual de uso. O pedido cooperativo aos agentes
  hoje é entregue localmente, sem confirmação de redução de carga.

## Ordem de entrega

| Prioridade | Melhoria | Estado e aceite |
| --- | --- | --- |
| P0 | Qualidade da energia e do histórico | **Entregue no código desta branch.** Bateria do Deck e AC separados; tensão/corrente/potência diretas quando disponíveis, com unidades explícitas e `null` na ausência. Schema 2 registra horário, monotônico por boot, qualidade e duração da fase de leitura; histórico schema 1 permanece legível sem qualidade presumida. Ignorar baterias de periféricos (`scope=Device`). Falha de escrita/capacidade continuam visíveis. Ativação da GUI depende da próxima inicialização normal. |
| P0 | Continuidade com retenção segura | **Parcial no código.** Aviso a 85%. Aos 4 MiB por boot, 32 MiB totais ou limite de boots, preservar os arquivos e manter seis amostras para cada um dos dois últimos boots afetados em janela privada de até 64 KiB. A consulta indica cobertura parcial. Falta validar a continuidade após um boot natural e definir preservação de incidentes antes de retirar qualquer arquivo do histórico principal. |
| P0 | Dossiê de cada reinício | **Parcial no código.** A consulta lenta já correlaciona até três boots encerrados com o último evento retido no journal e as últimas 80 amostras válidas em no máximo 64 KiB por boot. Expõe boot sem amostra, qualidade, fonte antiga sem proveniência, intervalo real por monotônico quando disponível, lacuna entre amostra e journal, além de energia, calor, PSI e custo da coleta no último ponto. CLI e cartão Disco mostram o resumo; Copiar dados leva o relatório privado. Ainda faltam a cobertura de boot antes da GUI, retenção segura e evidência contemporânea de pstore/SMART/GPU; PhaseZero e SteamZero detêm esses owners. Não adicionar polling Bluetooth/DRM ou SMART sem cursor, orçamento e fonte autorizada. |
| P1 | Alertas de risco sustentado | **Implementado no código; validação física pendente.** Calor usa limite do sensor, pico recente e repetição limitada; bateria crítica em descarga tem aviso sonoro. PSI em 60 s exige amostras frescas e 15 s de confirmação, sem lacuna >20 s, e limita repetição na bandeja a 5 min por fonte. A Central mostra o risco sustentado mesmo sem bandeja; leitura perdida após alerta aparece como desconhecida até haver nova avaliação. As médias PSI de 60 s entram no histórico privado. Ainda falta validar entrega de aviso na sessão física; não deduzir falha térmica de CPU a 100%. |
| P1 | Estado de serviços externos | **Implementado no código, com escopo restrito.** Uma consulta `systemctl --user show` de até 2 s observa até oito units nomeadas; padrão: duas Fôlego, duas PhaseZero e uma SteamZero legada. O observador aceita outra lista explícita de unit/owner. Cada linha traz owner, fonte, habilitação e qualidade; unit desabilitada/inativa não vira falha. A varredura já existente de até 16 units em falha/reinício continua com owner quando conhecido. O estado da sessão gráfica segue dependente do observador de tela existente; sem restart nem dependência entre projetos. |
| P1 | Autodiagnóstico da coleta Fôlego | **Parcial.** Schema 2 registra duração da fase de leitura e relógio monotônico; o dossiê mostra intervalos reais recentes e a consulta informa sua própria duração. A sessão real mostrou p95 de 1,79 s em 227 pontos com intervalo anterior de 2 s; a GUI passa a ler a cada 5 s, preservando o histórico de 15 s. Falta medir o novo custo após reinício normal da GUI, tendência em uso prolongado e política de retenção. Recuperar somente erro reversível da própria coleta/configuração com intenção, revalidação e disjuntor; resultado incerto bloqueia repetição. Nenhum reset externo. |
| P2 | Alívio cooperativo verificável | **Parcial.** Pedido local opt-in preserva ID por até 90 s e o hook Codex registra uma única confirmação de recebimento por pedido. A interface distingue publicado, recebido e redução não comprovada. A verificação de redução efetiva e suporte a outros agentes continuam pendentes: PSI posterior não atribui causalmente a melhora a um agente. Sem canal suportado, não afirmar entrega; não suspender nem matar processos de trabalho. |
| P2 | Economia de energia com evidência física | **Pendente.** Medir em uso real o apagamento apenas do painel do Deck, despertar por entrada/alerta e pausa em fullscreen/dock. Registrar inibidores e estado desconhecido; manter a opção do usuário e reversão existentes. Brilho, perfis de energia e suspensão exigem decisão separada. |
| P2 | Recuperação de discos guiada | **Pendente.** Melhorar pré-checagem de cópia de resgate e documentação Linux para NTFS/Btrfs, com identidade, destino independente, espaço, desmontagem e verificação. Nenhum `fsck`, `ntfsfix`, `btrfs check --repair` ou scrub automático em volume ativo. |

## Apresentação ao usuário

A Central mostra uma frase curta de estado (“sem novos avisos”, “evidência
incompleta” ou “revisar”), fonte e idade. A aba Disco concentra a cronologia e
o motivo de cada qualidade; **Copiar dados** entrega os campos brutos. O
relatório de incidente separa **observado**, **possível** e **não determinado**.
Não usar número acumulado de Btrfs, último processo da CPU, falha de serviço ou
evento Bluetooth como diagnóstico de causa sem cadeia temporal suficiente.
Avisos repetidos têm histerese e limite para não gerar ruído nem carga.

## Guardas de implementação e validação

Coletas são somente leitura, limitadas em tempo, bytes e frequência, executadas
fora do loop gráfico. O armazenamento próprio permanece privado e limitado; se
estiver cheio/ilegível, o Fôlego relata a lacuna e preserva o material. Testes
de efeitos usam apenas arquivos e filhos descartáveis. Executar testes focados,
`./dev check` sequencial quando pertinente e observar a sessão KDE/Wayland real
sem provocar falha térmica, reset ou pressão artificial. Registros offscreen
validam contratos, não substituem o teste físico.
