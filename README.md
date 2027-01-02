<div align="center">

![Fôlego — espaço para o que importa](docs/assets/folego-banner.svg)

**Entenda a pressão do seu Linux. Revise uma ação. Preserve seu trabalho.**

[![CI](https://github.com/Misael-art/Folego/actions/workflows/ci.yml/badge.svg)](https://github.com/Misael-art/Folego/actions/workflows/ci.yml)
[![MIT](https://img.shields.io/badge/licença-MIT-4cc9ac)](LICENSE)
![Python 3.14](https://img.shields.io/badge/Python-3.14-3776ab?logo=python&logoColor=white)
![Linux · KDE](https://img.shields.io/badge/Linux-KDE%20Plasma-1d99f3?logo=kde&logoColor=white)
![Status](https://img.shields.io/badge/status-em%20desenvolvimento-e8b66b)

[Começar](#começar) · [Recursos](#o-que-você-pode-fazer) · [Segurança](#seu-trabalho-vem-primeiro) · [Contribuir](CONTRIBUTING.md)

</div>

Fôlego é um assistente de recursos para Linux com interface Qt, integração com
KDE Plasma e uma CLI que funciona sem ambiente gráfico. Ele reúne memória,
CPU, swap e temporários em uma visão clara e ajuda a investigar o que está
pressionando a máquina — inclusive quando há agentes de IA, builds e várias
aplicações trabalhando ao mesmo tempo.

O [port nativo para Windows](docs/WINDOWS.md) está em prévia: monitoramento,
diagnóstico e energia reversível, com início na sessão e sem depender de WSL.
O guia distingue as capacidades Windows das integrações exclusivas do Linux.

As ações de recursos são manuais e passam por confirmação e verificações de
proteção. **O executor automático de recursos permanece desligado.** A supervisão
de entrada tem uma política própria, opcional, para reabilitar dispositivos
identificados no KWin e restaurar perfis conhecidos de trackpad/microfone no
Steam Deck. O projeto está em desenvolvimento; os limites de validação
estão descritos abaixo.

<div align="center">

![Central do Fôlego com medidor de folga, cartões de recursos e recomendações](docs/assets/dashboard.png)

<sub>Interface real da aplicação, com dados de demonstração. Nenhum processo ou arquivo do usuário foi usado como fixture.</sub>

</div>

## O que você pode fazer

[Histórico e decisões de design](docs/DESIGN.md) reúne os mockups, revisões,
regras de adaptação e evidências de cada superfície.

| Recurso | Para que serve |
|---|---|
| **Visão geral** | Acompanhar RAM, CPU, swap/zram, tmpfs e bateria, com alertas de pressão e indicação de dados ausentes ou antigos. |
| **Diagnóstico de temporários** | Identificar os maiores consumidores, processos que mantêm arquivos abertos e caminhos oficiais de encerramento quando conhecidos. |
| **Saúde do host** | Acompanhar calor, pressão de CPU/I/O, avisos NTFS, contadores Btrfs, units de usuário instáveis e boots registrados; orientar proteção e reparo manual sem executar fsck nem desligar serviços alheios. |
| **Quarentena e recuperação** | Revisar ações de disco e tmpfs, com cópia verificada e recuperação nos fluxos suportados. |
| **Proteção de sessões** | Registrar trabalhos que devem continuar ativos e revisar candidatos sem tratar nome, idade ou CPU baixa como autorização. |
| **Ajustes reversíveis** | Revisar ajustes suportados, como opções de segundo plano do navegador, com preservação do estado anterior. |
| **Widget e bandeja** | Acompanhar ACPI, frequência da CPU, RAM e bateria em ícones independentes, com cores e alarmes opcionais. A regra de janela do KWin continua opcional. |
| **CLI independente de Qt** | Investigar o ambiente e consultar operações diretamente pelo terminal. |
| **Entrada e acessibilidade** | Observar teclado, ponteiro, trackpads, toque, controles e áudio; solicitar reparo de entrada ou manter um monitor residente opcional. No Deck, distingue dispositivo presente de perfil Steam/áudio errado e restaura apenas o perfil previamente confirmado, sem depender do PhaseZero. |
| **Modo Auditor** | Acompanhar mudanças de pacotes, serviços e discos junto de métricas e incidentes do host, com teclado, atalhos e controle do Steam Deck disponíveis. |
| **Opções e continuidade** | Iniciar com a sessão por padrão, desativar quando quiser, consultar operações pelo código e acompanhar temporários próprios preservados. |
| **Economia da tela e agentes** | Ativar um temporizador reversível da tela interna, preservar jogos/dock e pedir alívio cooperativo aos agentes participantes. [Contrato e limites](docs/ENERGIA-E-AGENTES.md). |

### Modo Auditor

Ative em **Opções → Modo Auditor**. A escolha fica salva para as próximas
aberturas. Na aba **Auditoria**, filtre a linha do tempo por fonte e selecione
um evento para ver a evidência. Use **Recursos** para cruzar uma mudança
observada com CPU, RAM, swap, pressão, temperatura, tensão da bateria e espaço
em disco. O histórico existente do Fôlego continua com sua cadência e seus limites.

No terminal, use `folego` no aplicativo instalado ou `./dev run` no repositório.

```bash
folego audit enable
folego audit status
folego audit history --changes
folego audit history --source metrics --since 2026-11-22T08:00 --limit 120 --json
folego audit disable
```

Com a janela fechada, `folego audit watch` coleta em primeiro plano. Encerre
com Ctrl+C para liberar a abertura da interface. Se usar a interface, o comando
`audit enable` também muda o perfil da janela que já estiver aberta.

O modo começa desligado. Enquanto estiver ativo, o Fôlego suspende suas rotinas
de desempenho, de energia, de áudio, de recuperação Web e de manutenção. Mantém
o suporte de entrada conforme as permissões e opções já verificadas. Configurações
já gravadas no Plasma ou no sistema continuam sob controle de seus responsáveis.

As métricas de auditoria são amostradas a cada minuto. Serviços systemd,
montagens, dispositivos de bloco e o journal disponível ao usuário têm consultas
no mesmo intervalo. Pacotes e bibliotecas via pacman, dpkg, RPM e Flatpak são
consultados a cada cinco minutos. A primeira leitura estabelece a referência.
Para cada alteração posterior, o histórico guarda o valor anterior, o atual e
a janela de observação. Mudanças revertidas entre leituras podem passar despercebidas.
Incidentes do journal mantêm horário, boot e metadados disponíveis, sem guardar
mensagens brutas, argumentos de processos ou conteúdo pessoal.
[Campos e filtros do journal](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html).

O filtro **Tempo de boot**, também disponível por `folego audit history --source boot`,
guarda uma medição por inicialização observada. Mostra a duração do kernel até
o término da inicialização pelo systemd, o total desde o firmware e as fases
comprovadas pelo sistema. Quando disponível, mostra também o tempo até o alvo
gráfico. O total fica indisponível quando falta o horário de início do
firmware. A medição usa os marcos do boot atual, inclusive quando a coleta
começa mais tarde, e o histórico preserva os boots já medidos.
[Marcos de inicialização do systemd](https://www.freedesktop.org/software/systemd/man/latest/org.freedesktop.systemd1.html).

O banco fica em `${XDG_STATE_HOME:-~/.local/state}/folego/host-audit.sqlite3`.
Quando o limite de 64 MiB é atingido, a gravação avisa e preserva o histórico.
Use `--boot`, `--since`, `--until` e `--before-id` para consultar períodos
anteriores e `--json` para exportar os resultados. A linha do tempo ajuda a
correlacionar eventos. A presença de uma mudança na mesma janela de uma falha
é evidência para investigar sua causa.

### Lentidão durante o trabalho de agentes

Com o histórico contínuo ou o Modo Auditor ativo, clique em **Auditoria → Ficou
lento agora**. A aba abre os cinco minutos de cada lado do marcador no mesmo boot.
Mantenha a coleta durante o trabalho para preencher o período posterior. Para
reabrir o episódio, selecione o marcador e clique em **Ver cinco minutos antes e
depois**. As amostras mostram espera por CPU, memória e disco, custo do coletor,
RSS e processos do Codex, Claude, OpenCode, Gemini CLI, Cursor Agent, Copilot
e Qoder CLI reconhecidos pelo executável ou pacote. A auditoria consulta até
32 processos principais e 12 grupos distintos dos agentes por amostra.
Ela identifica grupos com cobertura parcial e mostra a frequência informada
pelo kernel quando todas as CPUs lógicas têm leitura. A cobertura de I/O indica
quantos processos tinham duas leituras comparáveis. O consumo do cgroup inclui
todos os membros do grupo. RSS somada pode contar páginas compartilhadas mais
de uma vez, e o atraso do timer da GUI mede despacho de eventos.

```bash
folego audit mark
folego audit episode 17                    # substitua 17 pelo ID recebido
folego audit summary --hours 8 --json
```

O resumo por hora é calculado sob demanda no banco da auditoria, agrupado por
boot e acompanhado da quantidade de amostras. Para o histórico detalhado, a
previsão de duração até o teto do arquivo usa o crescimento recente daquele
boot. Arquivos antigos continuam consultáveis com campos sem medição.

### Compartilhar a máquina entre trabalhos locais

No Linux, os agentes que usam o mesmo estado de usuário podem reservar a vez de
um comando pesado em primeiro plano. Na instalação de desenvolvimento, use
`./dev run` no lugar de `folego`. Estime a RAM **adicional de pico** e o total
de saída, staging e temporários. Os números abaixo são apenas um exemplo.

```bash
folego session capacity --ram-mib 2048 --disk-mib 512 --destination . --json
folego session run --ram-mib 2048 --disk-mib 512 --destination . -- ./dev check
```

A consulta informa `ready`, `wait` ou `unknown`. O lançamento revalida a
decisão sob trava e registra a sessão protegida antes de liberar o comando.
O launcher verifica as fontes locais, a carga concorrente reconhecida, a
atividade de swap, a folga após o pico e o espaço no destino e nos temporários.
O Deck preserva ao menos 4 GiB ou 25% da RAM, o maior valor, e 10 GiB de disco
além da estimativa. Fonte térmica sem limite passivo ou inventário incompleto
suspende a admissão. A orientação opcional para agentes inclui a mesma CLI
para o Codex e o Claude Code. Em ambientes remotos ou isolados, a decisão
pertence ao host que realmente executa o comando.

No **Steam Deck Jupiter**, o painel avisa quando ao menos sete das oito CPUs lógicas ficam
em até 450 MHz sob carga por pelo menos 15 s em três ou mais leituras.
Ele reconhece o quadro mesmo se a primeira coleta do boot já vier limitada.
Uma leitura isolada em repouso indica apenas a faixa mínima. Por precaução,
o launcher adia uma carga estimada se encontrar essa faixa antes ou depois
da medição. Ele confere frequência e temperatura novamente ao liberar o comando.

| Leitura do Jupiter | Orientação para o próximo lote |
| --- | --- |
| A partir de 80 °C | Reduza o lote e use um único job. |
| A partir de 85 °C | Aguarde a recuperação antes de iniciar trabalho pesado. |
| A partir de 90 °C ou a 10 °C do limite passivo, o que vier primeiro | Respeite também a janela de quatro minutos após o pico. |

Após um bloqueio por temperatura ou frequência, a retomada exige pelo menos
três medições em 40 s ou mais, com temperatura abaixo de 80 °C e ao menos
duas CPUs a 1 GHz ou mais em cada medição completa. Intervalos acima de 35 s
reiniciam a contagem. As demais verificações continuam obrigatórias.
A GUI e as consultas participantes compartilham a sequência em um registro
privado por boot. Sem GUI, use `--rechecks 2` para obter mais duas medições
com intervalo de 20 s. O JSON detalha `frequency_guard`, `thermal_guard`
e `recovery_guard`. O Fôlego não altera TDP, frequência ou rotação da ventoinha.

Se o único impedimento for uma leitura de até 1 MiB de swap, a CLI mede
tudo novamente uma vez, por mais dois segundos. A segunda janela começa
nos contadores finais da primeira e precisa estar sem paginação. Gravação,
leitura maior ou outro impedimento mantêm a recusa. O JSON preserva as duas
leituras em `initial_swap_pages` e `swap_pages` quando há confirmação.
Em caso de espera, confira os PIDs indicados e a diferença entre
`ram_required_mib` (pico mais reserva) e `ram_available_mib`.

Com reserva, o launcher reavalia a margem a cada 20 s e avisa quando convém
adiar o próximo lote. Entre lotes, o próprio trabalho pode executar
`folego session checkpoint --ram-mib 768 --disk-mib 256 --destination .`
com as estimativas adicionais da próxima etapa. O comando exige a mesma
sessão Linux e duas leituras favoráveis separadas por 20 s. Só prossiga
com saída zero. Uma recusa preserva o trabalho anterior. O Fôlego não
envia sinais para controlar a carga. O `./dev check` participante usa
esse ponto de controle antes da etapa Qt.

Por padrão, `session capacity` e `session run` com estimativas aguardam
outra tarefa ou uma disputa pela trava por até 15 pausas de 20 segundos.
Cada pausa libera a trava. A medição seguinte confere todas as condições.
Se a tarefa terminar e o host ainda estiver sob pressão, a CLI usa até três
das pausas restantes, sem reiniciar a contagem. Uma chamada na própria
sessão ocupada recebe a recusa imediatamente. O JSON informa `concurrent_work`
e `rechecks_used`. Use `--rechecks 0` para consultar ou lançar sem essas
pausas. Um valor explícito de 1 a 6 permite aguardar também outros
impedimentos transitórios. Uma fonte incerta ou um limite de temporários
que exige revisão encerra a espera. O comando é liberado no máximo uma vez.

Com o cadastro de raízes cheio, um `TMPDIR` novo por tarefa pode reutilizar
a raiz padrão do mesmo perfil se já estiver cadastrada, privada e migrada.
Consulte `temporary_root` e `temporary_root_reused` no JSON. Uma raiz
explícita em `FOLEGO_JOB_ROOT` ou um diretório `folego-jobs` já existente
mantém seu próprio limite. Para consultar os recibos da raiz efetiva, use
`folego jobs status --root CAMINHO --json`.

O JSON de `capacity` inclui a última reserva e os membros observados com o
mesmo ID de sessão do Linux. Filhos que permanecem nessa sessão mantêm a
reserva ocupada. A identidade inclui boot e namespace. Processos que criam
outra sessão e aplicativos que iniciam trabalho por conta própria ficam fora
da garantia de exclusividade. Use esse launcher para comandos de primeiro
plano. Cada tarefa concluída também fica consultável em `session list --json`.

Quando o sensor informa limites térmicos, a área Disco distingue aviso a 5 °C
do limite passivo, urgência ao atingi-lo e limite crítico do equipamento. Com a
bandeja disponível, o Fôlego avisa sem repetir a cada leitura. O alerta não
reduz a carga nem suspende agentes por conta própria.

Clique com o botão direito no ícone do Fôlego para acessar os atalhos.
**Copiar** e **Colar** usam o aplicativo em foco. **Teclado** abre o teclado
virtual e **Reparo** abre Acessibilidade para revisão. Em **Prompts**, escolha
um modelo para copiar. **Custom** reúne textos e macros, com opções para
editar e atualizar a lista. Selecionar uma macro executa o atalho salvo.

O Fôlego abre na **Bandeja do sistema** por padrão. Clique no ícone para
abrir a Central. Para recolher a Central e o widget sem pausar a coleta, use
o botão **Bandeja do sistema** abaixo de **Barra de tarefas** ou escolha
essa opção no menu. O Plasma pode agrupar o ícone na área de itens ocultos.

Em **Opções → Sessão → Modo de abertura**, escolha a visualização para as
próximas aberturas. A atualização respeita escolhas já salvas. Se a bandeja
estiver indisponível ao tentar usá-la, o Fôlego exibe a Central.

Em **Opções → Aparência → Indicadores da bandeja**, marque **Mostrar** em cada
linha desejada. A escolha fica salva e vale imediatamente. Os quatro
indicadores do host começam desligados. Também é possível chegar ali com o botão direito
no ícone do Fôlego e **Configurar indicadores…**. Clique em um número do host
para abrir a Central ou passe o ponteiro para conferir a unidade e o estado.

![Painel de indicadores com as quatro leituras visíveis e alarme para ACPI e CPU](docs/assets/indicadores-bandeja.png)

<sub>Exemplo com dados de demonstração. O ponto de exclamação reforça o alerta vermelho.</sub>

| Ícone | Leitura | Quando fica vermelho |
|---|---|---|
| °C | Temperatura ACPI do sistema | Margem térmica insuficiente. No Jupiter com limite passivo de 100 °C, a partir de 90 °C. |
| GHz ou MHz | Frequência da CPU, em MHz abaixo de 1 GHz | Queda sustentada detectada sob carga. No Jupiter, a segunda maior frequência evita que um pico isolado esconda a queda. |
| RAM | Porcentagem em uso, calculada com a memória disponível | Menos de 10% disponíveis na configuração padrão. |
| BAT | Porcentagem de carga | Em descarga com até 10% de carga ou com tensão crítica, mesmo que o percentual ainda esteja alto. |

Verde indica condição normal, âmbar pede atenção e cinza indica que faltam
dados para classificar a leitura. Um traço substitui o número quando falta
o valor, a coleta pausa ou a amostra vence. Os indicadores usam a coleta da
Central, inclusive com a janela oculta. O ícone original continua mostrando
a folga geral.

Para ouvir um alarme, habilite os **avisos sonoros** em Aparência e marque
**Alarme** na linha desejada. **Testar alarme** permite conferir o som.
O Fôlego respeita o volume e o mudo da saída. Duas leituras vermelhas
consecutivas disparam um único aviso por episódio, com intervalo mínimo de
um minuto entre avisos. Duas leituras válidas fora do vermelho liberam um
novo episódio. Desmarcar **Mostrar** desarma aquela linha. O Modo Auditor
mantém os alarmes em silêncio.

Na mesma página, em **Limites de IA**, escolha como preencher a bandeja.

- **Somente ativos** é o padrão para quem ainda não escolheu indicadores de IA.
  Mostra clientes abertos neste computador, os prazos disponíveis e a Dot
  quando o ChatGPT sinaliza a tela aberta ou a sessão local.
- **Escolha manual** mantém os itens marcados, mesmo com o cliente fechado.
  Perfis que já configuraram a bandeja de IA continuam neste modo.
  Alterar uma caixa de IA ativa a escolha manual. Alternar o seletor preserva
  as marcações e os alarmes.

Marque **Prazo** para ver um relógio separado. Passe o ponteiro para conferir a conta,
o horário local e a janela. Clique para abrir os detalhes daquela conta.
O menu principal da bandeja também oferece **Contas e cotas de IA**.

![Escolha manual com saldo, prazo e alarme do Codex e presença da Dot](docs/assets/ia-exibicao.png)

<sub>Dados de demonstração. A opção Prazo pode ser usada sozinha.</sub>

| Ícone | O que acompanha |
|---|---|
| CDX, CLD, GRK | Percentual restante na janela mais restrita de Codex, Claude e Grok. |
| CX+ | Limites adicionais do Codex, como revisão de código. Quando só há disponibilidade por modelo, mostra **OK** ou **!**. |
| TKT | Tickets de reset do Codex da conta indicada. Usa a quantidade aplicável quando informada. |
| WEB | Cliente local do Codex Web aberto (**OK**) ou lembrete de limite em vigor (**!**). |
| DOT | **ON** quando o ChatGPT sinaliza a tela da Dot aberta ou uma sessão local ativa neste computador. |

Com **Mostrar**, a cota avisa ao cair para 20% ou menos, ao esgotar e ao
recuperar saldo confirmado. Para ouvir também, marque **Alarme** nessa linha.
Um traço indica falta de confirmação recente. O fim da contagem regressiva
exige nova leitura para confirmar o saldo. [Como são verificados os prazos,
os modelos e a presença da Dot](docs/COMPACTO.md#limites-de-ia-na-bandeja).

Para acompanhar o host sem uma janela flutuante, selecione **Barra de tarefas**
na Central, no widget ou na bandeja. A Central fica minimizada e o título mostra
RAM em uso, CPU, temperatura e bateria conforme as leituras disponíveis.
O Plasma pode exibir só o ícone. Nesse caso, passe o ponteiro sobre a tarefa
ou consulte a bandeja. O número no ícone da bandeja indica a menor folga
entre RAM, swap e temporários. Uma leitura incompleta pode ocultar o número.
Clique para voltar à Central ou abra **Ir para** no menu da bandeja para
revisar um alerta. A pausa, uma falha ou uma leitura vencida retiram os
valores atuais até a próxima coleta válida. Em **Opções**, escolha também
a visualização de abertura.

O **mini horizontal** reúne estado, CPU, temperatura com fonte, RAM, bateria e
cotas de IA em células de uma linha. A largura acompanha os dados disponíveis;
entregas, resets resgatáveis e reposição confirmada de cinco horas têm lembretes
discretos. Uma conta sem cota disponível aparece pelo motivo que a mantém na
faixa, como **Entregas** ou **Resgate**. A alça pontilhada move a faixa; **Expandir** abre
o compacto, a grade abre a Central e a seta lista todos os formatos e o submenu
**Tema de cores**. O **modo compacto** tem 268 px lógicos de largura. O ícone de
grade abre a **Central**; a seta ao lado reúne os cinco formatos,
**Contas e cotas de IA**, **Monitoramento**, **Ocultar widget** e **Sair do Fôlego**.
Em **Monitoramento**, a ação alterna entre pausar e retomar. **Modo widget**, na Central, retorna ao
flutuante mantendo o monitoramento. A saída também fica na bandeja. As duas
interfaces dispensam botões de minimizar, maximizar e fechar.
O menu **Visualizações**, na Central, e o seletor do widget permitem escolher
diretamente mini, compacto, lateral esquerda, lateral direita ou barra superior.
Passe o mouse pela borda esquerda, direita ou superior do widget para revelar a
faixa de encaixe. A seta leva, respectivamente, à barra lateral direita,
lateral esquerda ou horizontal superior. A seta na borda da barra retorna ao
compacto. As barras ocupam a área útil informada pelo desktop, respeitando
painéis conhecidos; o conteúdo lateral tem rolagem quando necessário.
No compacto e nas barras, a faixa ordena as cotas positivas e confirmadas
pelo percentual disponível. Contas sem cota ou sem confirmação
continuam acessíveis em **Contas e cotas de IA**; passe o mouse sobre um medidor
visível para abrir o painel da conta exibida. Consumo, resets, tickets e
referência da assinatura ficam separados. Os medidores seguem o padrão circular do PhaseZero:
disco do provedor, percentual disponível no centro e anel verde/amarelo/vermelho.
Uma cota desconhecida não é tratada como zero. O anel faz uma transição suave
ao receber um novo percentual; uma cota que volta aparece com uma transição curta
e a reposição confirmada usa o aviso sonoro existente. Entregas para revisitar
fazem a borda interna pulsar.

No mini, clique em **Codex** ou **Web** e depois em **Consumo por agente**.
Também disponível em **Contas e cotas de IA**. Escolha uma conta por origem.
**Última chamada** mostra o registro mais recente de cada conversa.
**Ao vivo** compara os contadores a cada 10 s enquanto o painel está aberto.
Use **Reiniciar medição** antes de uma tarefa. Trocar a conta reinicia apenas
a medição daquela origem. A parcela indica quanto cada linha representa no
total estimado visível daquela tabela. Fica oculta se houver faixas ou modelos
sem tarifa. **Total da conversa** simula o histórico pelo último modelo.

A entrada nova exclui o cache. O cálculo multiplica entrada nova, cache e
saída pelas respectivas [tarifas Standard Plus/Pro](https://learn.chatgpt.com/docs/pricing?codex-pricing-plans=individual)
de 14/12/2026, por milhão de tokens. Raciocínio já integra a saída.
Os créditos são estimativas para comparação local. Plano, velocidade e ferramentas
podem alterar o débito real. No Web os tokens são aproximados e o túnel pode
omitir o cache. Nesse caso, **—** significa desconhecido e a faixa simula
toda a entrada em cache ou toda nova. O painel não atribui a queda da cota
da conta a um agente nem presume cotas independentes.

A leitura local usa até 32 conversas recentes não arquivadas com consumo por
origem e os últimos 512 KiB de cada arquivo de sessão. Dados incompletos,
contadores incompatíveis e trocas de modelo observadas no intervalo ficam
fora da soma. Modelos sem o prefixo `chatgpt-web/` no perfil Web, ou com esse
prefixo no instalado, ficam como **sem rota confirmada**. Passe o mouse sobre
qualquer linha para ver o modelo registrado. Os nomes vêm dos apelidos e nomes das conversas. Use
**Ocultar nomes** para substituí-los por identificadores curtos.

Quando a resposta final de um agente Codex Web relata
`McpServerError: Session terminated`, o Fôlego marca a entrega com `!` vermelho,
mostra aviso na janela e na bandeja disponível e acende a tela se a economia
de energia estiver ativa. É um relato da sessão MCP, não prova de defeito no
serviço local. Reconecte o Codex Native2 no ChatGPT e confira o resultado da
operação anterior antes de repetir. A recuperação automática do serviço local
continua com o responsável configurado no host; o Fôlego não reinicia o
cliente, o túnel ou agentes por esse texto.
Quando um turno Web falha com `Selected model is at capacity. Please try a
different model.`, o monitor solicita automaticamente um ciclo de recuperação
ao responsável já habilitado e verificado daquela conta. O pedido usa o diário
de operações e não reenvia a tarefa. O painel **Contas e cotas de IA** e
`./dev run ai status` mostram o diagnóstico recente do responsável, inclusive
quando é necessário renovar o login no ChatGPT dentro do launcher. A mensagem
de capacidade também pode encobrir uma falha local do campo de mensagem;
trocar o modelo não corrige essa situação. Sem responsável compatível, o
Fôlego avisa e preserva o estado. [Escopo e limites](docs/COMPACTO.md#recuperação-do-codex-web).
Se o Codex Desktop fica sem janela com `GPU access not allowed` após
`--disable-gpu`, a opção **Opções → Abertura do Codex Desktop → Usar
renderização por software** configura ANGLE/SwiftShader no arquivo do launcher
comunitário Linux, para as próximas aberturas. A combinação consta da
[documentação do Chromium](https://chromium.googlesource.com/chromium/src/+/main/docs/gpu/swiftshader.md),
e o [Electron registra falha compatível na consulta de GPU](https://github.com/electron/electron/issues/49530).
O aceite de abertura neste host precisa de validação própria; isso não comprova
a causa dos cortes. O launcher Web separado do PhaseZero, navegadores e perfis
isolados têm configuração própria e não são alterados. A opção não reinicia
tarefas nem resolve indisponibilidade do provedor. Pode aumentar o uso de CPU.

Na CLI, `./dev run ai render-status --json` consulta; `./dev run ai
render-software --confirmar` aplica e `./dev run ai render-restore --confirmar`
restaura o arquivo anterior, se ninguém o alterou. A intenção e a cópia original
são duráveis antes da escrita. Mudança externa ou recibo inválido bloqueia o
efeito; não há escalada automática de sinais. Se uma instância anterior ficou
presa, seu encerramento continua separado e precisa de confirmação própria.

Se o Codex Desktop para na abertura com `attempt to write a readonly database`,
um desligamento não limpo deixou uma transação SQLite interrompida (*hot
journal*) num banco da `~/.codex`. O Fôlego verifica a cada 30 s os bancos em
modo rollback da raiz e de `sqlite/`. Se um deles tem journal pendente e nenhum
processo o usa, a intenção é registrada no diário e o par banco + journal é
copiado e conferido por SHA-256 em `~/.local/share/folego/recovery/codex-sqlite/<ID>/`.
O estado é revalidado antes do efeito, e o próprio SQLite reverte a transação
numa abertura com escrita. O Fôlego confere `quick_check` e a abertura somente
leitura e avisa na bandeja. Bancos em WAL, em uso, destino em RAM, falta de
espaço com 10 GiB de margem ou o Modo Auditor bloqueiam o efeito. No máximo 3
reparos por hora, e um reparo incerto bloqueia o mesmo banco. Nenhum processo é
sinalizado: reabra o Codex Desktop se ele ficou sem janela. Na CLI,
`./dev run ai state-status --json` consulta e `./dev run ai state-recover
--confirmar` executa o mesmo fluxo.

Ao lado das entregas, um **presente verde piscando** mostra as redefinições
disponíveis confirmadas das contas do provedor. Clique para consultar a conta;
o resgate continua no cliente de IA.

No compacto, a gaveta aparece ao passar o mouse pelo widget e se recolhe ao
sair. **Copiar, Colar e Print** ficam abaixo de **Selecionar, Apagar tudo e Prompts**.
À direita, o botão **D** mostra a área de trabalho pelo KWin e mantém as
aplicações abertas. O ícone de teclado no cabeçalho abre
na parte inferior; somente sua seta abre no topo. CPU e Tmp ficam alinhados,
com a temperatura do host em °C e a rotação do cooler em RPM lado a lado na
terceira linha (sensor indisponível: **— °C** ou **— RPM**). Quando só existe a
zona térmica do sistema, a leitura mostra **ACPI** para não sugerir que mede
diretamente a CPU.
**Tmp** indica a ocupação dos temporários em memória. A altura
pode crescer para preservar alertas e mensagens. [Uso, configuração de contas,
dependências e limites](docs/COMPACTO.md).

Quando o Linux fornece uma bateria válida, o widget mostra o percentual em
verde, amarelo, laranja ou vermelho conforme a faixa. Ao descarregar, avisa
com sons nas passagens de 75%, 50% e 25%. Em 10% ou menos, repete o aviso a
cada minuto. Se o alarme de bateria da bandeja estiver ativo, o aviso crítico
passa a seguir a regra de um som por episódio, evitando duplicação.
A estimativa restante aparece quando o sistema informa tempo ou
energia e consumo compatíveis. Ela varia conforme o uso. Os avisos seguem a
preferência de sons em **opções**.

A Central e **Disco › Saúde do host › Alimentação e proteção** mostram energia
externa, percentual, tensão e corrente da bateria, junto do estado da proteção
de perfil. A bandeja avisa a desconexão observada do carregador, descarga com
energia externa presente em duas leituras consecutivas e proteção indisponível
ou pausada por resultado sem confirmação. Cada tipo de aviso tem intervalo
mínimo de cinco minutos. Leituras ausentes ou com mais de 15 segundos aparecem
como desconhecidas. O serviço de perfis é reconsultado a cada minuto em worker,
preservando a opção persistida quando ele falha. A CLI `./dev run disk health`
oferece a mesma leitura sob demanda, também com `--json`; `disk guide power`
mostra a orientação. Os eventos de alimentação continuam no histórico existente.

A biblioteca oferece 16 prompts de desenvolvimento: escolha um título para copiar e cole no
agente desejado. O teclado virtual preserva o foco do campo de destino no KWin.
O seletor organiza os títulos em seis blocos com faixas laterais coloridas,
cabeçalhos horizontais e ícones de copiar. O painel tem até 480 × 540 px,
com rolagem e rodapé fixo para **Janelas, Edição, Terminal e Custom**.
Os três primeiros modelos seguem diagnóstico, implantação item a item e
continuação do trabalho a partir da passagem existente.
**Design e mockups para aprovação** copia o prompt integral de Product Design
fornecido pelo usuário, para propor e revisar visuais antes da implementação.
O mesmo menu inclui dez atalhos padrão em **Janelas**, **Edição** e **Terminal**:
alternar aplicativo, visão geral, posicionar à esquerda/direita, desfazer/refazer,
salvar, buscar e copiar/colar no terminal. Escolher um item envia seu atalho ao
aplicativo em foco; abrir o menu não executa as ações.
O último item, **Custom**, reúne textos e macros pessoais. Na janela principal,
aba **prompts**, use **+ Texto** ou **+ Macro** para cadastrar. Os exemplos são
o texto exato `123` (sem espaços) e **Mostrar área de trabalho**.
Na aba **opções**, escolha se o widget deve aparecer no print e teste os sons
de conclusão por agente, de 20% restantes, esgotamento e reposição confirmada.
O volume pode subir temporariamente a 85% e retornar aos valores anteriores.
Em **opções → Aparência · consoles clássicos**, escolha **SNES americano,
Super Famicom, Mega Drive / Genesis, Master System III, PC Engine, NES,
TurboGrafx-16 ou PlayStation 2**. A troca é imediata na central, no widget,
nos menus, nos painéis de contas e no teclado, inclusive os já abertos, e fica
salva para a próxima abertura. Sem preferência anterior, o padrão é SNES americano.
As paletas usam os tons de referência com ajustes de contraste para leitura;
os alertas preservam verde/âmbar/vermelho e seus textos.
No mesmo grupo, **Transparência do fundo** vai de **0% (opaco)** a **100% (sem
fundo)**. A prévia acompanha a barra e a escolha é salva ao soltá-la. Textos,
ícones, contornos de teclas e indicadores mantêm a opacidade; os painéis de
contas usam um fundo contínuo, com os elementos internos transparentes.

![Widget compacto com cabeçalho de ícones e cotas disponíveis](docs/handoff/validation/compact-header-quota-2026-11-03/compact.png)

## Começar

O alvo é **Linux**, com KDE Plasma para a integração completa com o desktop.
O wrapper gerencia Python **3.14.7**, uv e dependências fixadas em `uv.lock`.
Não é necessário ativar um ambiente virtual ou instalar pacotes Python globalmente.
A [prévia 0.2.0b39](https://github.com/Misael-art/Folego/releases/tag/v0.2.0b39)
permite [exibir só clientes de IA ativos ou manter uma seleção manual](docs/RELEASE-0.2.0b39.md)
para os [saldos, prazos de reposição e presença da Dot na bandeja](docs/RELEASE-0.2.0b38.md).
Mantém a [abertura na bandeja e os indicadores do host](docs/RELEASE-0.2.0b37.md),
o [diagnóstico de travamentos e a coleta da b35](docs/RELEASE-0.2.0b35.md),
a [leitura da ventoinha no Steam Deck](docs/RELEASE-0.2.0b33.md), a
[proteção térmica no kernel do Deck](docs/RELEASE-0.2.0b32.md), a
[instalação opcional do driver da Valve](docs/RELEASE-0.2.0b31.md), os
[gráficos da APU e a resposta do KDE](docs/RELEASE-0.2.0b30.md).
Os anexos incluem fonte completa, wheel, sdist e SHA256SUMS. A fonte completa
inclui o wrapper e o lockfile. Os pacotes Python exigem Python 3.14 e a
dependência GUI opcional.

```bash
git clone --branch v0.2.0b39 https://github.com/Misael-art/Folego.git
cd Folego
./dev setup
./dev gui
```

Em **Opções → Sessão básica do Plasma**, a opção **Iniciar o Plasma com o básico
funcional e o Fôlego** começa ligada. Ela configura uma sessão vazia do Plasma,
adia autostarts e serviços opcionais reconhecidos e preserva entrada nativa,
rede, áudio, energia, autenticação, portais e o Fôlego. Aplicativos em execução
continuam abertos. Os originais ficam em recibo privado com hashes; desligar
restaura os bytes e links anteriores, sem iniciar aplicativos imediatamente.
Mudanças externas e resultados incertos bloqueiam repetição. Itens desconhecidos
ficam preservados e aparecem no diagnóstico. Serviços opcionais suprimidos não
podem ser iniciados por unit enquanto a opção estiver ligada; os aplicativos
continuam disponíveis para abertura manual. O próximo login físico precisa de
validação própria; a opção não certifica a causa nem a eliminação dos reinícios.

Na CLI: `./dev run startup basic-status --json` consulta;
`./dev run startup basic-enable --confirmar` aplica;
`./dev run startup basic-disable --confirmar` restaura e
`./dev run startup basic-reconcile --json` verifica o recibo sem repetir efeitos.
O início normal da GUI sincroniza a preferência no KDE. A configuração é por
usuário; não altera o boot nem serviços de sistema.

Na primeira abertura, o Fôlego configura o **início automático com a sessão**,
ligado por padrão. A aba **opções** permite desligar e mantém sua escolha nas
próximas aberturas. O controle cobre a central e a habilitação do monitor de
entrada no login; desligar desativa a unit própria de entrada imediatamente,
sem encerrar a janela da central já aberta. Arquivos pessoais
de autostart e units sem a marca do Fôlego são preservados.

Iniciar o aplicativo não concede permissões de limpeza ou reparo. A política
de entrada e os grants de recursos continuam tendo seus próprios controles.

O primeiro setup baixa ferramentas e dependências para `.dev/`. Reserve ao menos
4 GiB livres. Se faltarem bibliotecas nativas, consulte o plano e aplique-o explicitamente:

```bash
./dev system-deps
./dev setup --system-deps
```

O segundo comando pode solicitar privilégios administrativos para instalar
bibliotecas da distribuição. Ele não habilita serviços de limpeza ou autostart.

Em servidor ou terminal sem Qt:

```bash
./dev setup --headless
./dev doctor
./dev run --help
```

O [guia de ambiente](docs/NOVO-HOST.md) detalha requisitos, isolamento e recuperação.
O [guia de empacotamento](packaging/README.md) cobre os fluxos de instalação do pacote.

## Explore pelo terminal

Estas consultas não limpam arquivos nem encerram processos:

```bash
./dev doctor
./dev run tmpfs status
./dev run tmpfs diagnose --json
./dev run session list --json
./dev run automation status --json
./dev run accessibility status --json
./dev run startup status --json
./dev run disk health --json
./dev run disk guide ntfs
./dev run disk recovery /dev/mmcblk0p1 --json
./dev run disk timeline --json
./dev run disk timeline --samples 240 --json
```

**Saúde do host** aparece na Central e no início da aba Disco. A temperatura e
a pressão vêm da coleta de recursos; integridade, units e boots são consultados
separadamente a cada cinco minutos enquanto o Fôlego monitora. A CLI consulta
sob demanda, sem alterar o host. A GUI guarda um pequeno ponto de comparação
dos contadores Btrfs em seu estado XDG; o primeiro valor é histórico de idade
desconhecida, e uma falha nesse estado não é tratada como contador zerado.
Avisos NTFS são buscados em janela limitada do journal, incluindo o número de
índices identificados, sem percorrer o volume. Enquanto a GUI monitora, uma
amostra privada e limitada de RAM, swap, PSI, temperatura e maior CPU é gravada
normalmente a cada 15 segundos para investigar o período anterior a um reinício.
Cada amostra gravada solicita sincronização com o disco antes de informar sucesso,
inclusive quando não há pressão; falhas dessa sincronização ficam visíveis.
A primeira leitura crítica de tensão e as transições confirmadas de alimentação
externa são sincronizadas com o disco assim que observadas, usando a mesma coleta.
Eventos entre leituras podem escapar. A CLI
`disk timeline` lê até 80 amostras recentes, ou de um boot preservado com
`--boot-id`. O histórico possui limites de
4 MiB por boot e 32 MiB no total. Ao atingir um limite, o Fôlego preserva os
arquivos e grava as seis amostras mais recentes de cada um dos dois últimos
boots afetados em uma janela privada de até 64 KiB. A cada seis novas
amostras, uma segunda janela rotativa guarda uma página verificada. O teto
é de 96 páginas de até 64 KiB, ou 6 MiB. A rotação substitui exclusivamente
as próprias páginas válidas. Os JSONL, os arquivos de incidentes e o
arquivamento manual continuam independentes. `disk timeline --samples N`
aceita de 1 a 576 leituras e marca a cobertura parcial. Eventos adicionais,
trocas de boot e lacunas alteram a duração disponível.

Em **Disco → Saúde do host**, a frequência da CPU pode ser comparada à da
GPU, à potência da APU e à temperatura do núcleo mais quente. A idade da
leitura da APU é mostrada separadamente. O RPM depende do sensor interno
exposto pelo sistema. Um sensor ausente aparece como indisponível.
Consulte os [critérios e limites da b27](docs/RELEASE-0.2.0b27.md).

**Gráficos do diagnóstico.** Em **Opções → Diagnóstico**, abra **Gráficos do
host**. Também há um atalho em **Disco → Saúde do host → Ver gráficos**.
Frequência, temperatura, uso da CPU e alimentação compartilham o mesmo eixo
de tempo. Em máquinas com oito CPUs lógicas, usamos a segunda maior frequência
para que um pico isolado não esconda uma queda nas demais. O fundo destacado
na faixa da CPU indica quando a proteção de recuperação do Jupiter registrou
o fim da espera. Outros critérios de admissão de carga continuam valendo.

- **Refrigeração** alinha CPU, temperatura e RPM. No Steam Deck LCD (Jupiter),
  um traço na parte superior da faixa de RPM indica falha da ventoinha. O
  controlador tem um sinal próprio, sem critério documentado, que também fica
  ativo com a ventoinha parada em repouso. O Fôlego mostra o RPM e registra
  esse sinal no histórico. Ele só vira falha após 60 segundos a 60 °C ou mais,
  de imediato a partir de 85 °C, ou sem temperatura ou RPM legível.
  O aviso de calor com 0 RPM exige três ou mais leituras válidas
  em pelo menos dez segundos junto à margem térmica do sensor.
- **USB-C e bateria** alinha CPU, potência negociada e percentual de carga.
  Confira a tensão e a corrente do contrato no ponto selecionado. Os watts
  indicam o acordo com a fonte. Bateria e APU têm medições independentes.
  A ausência do driver do Deck deixa lacunas em RPM e USB-C. A troca de visão
  preserva a leitura selecionada e o gráfico fixado.
- **APU e núcleos** alinha CPU, temperatura do núcleo mais quente e potência
  da APU do Jupiter. A inspeção mostra os quatro clocks e as restrições
  informadas pela AMD quando disponíveis.
- **Resposta do KDE** compara CPU, entrega estimada pelo CPPC em relação
  ao nominal e resposta do KWin. Os pontos dependem dos contadores do kernel
  e da observação do desktop. Atrasos da interface aparecem no detalhe.
- **Sistema, KWin e GPU** separa o tempo das leituras básicas do Linux, da
  consulta ao compositor e da leitura dos sensores gráficos. Confira os
  intervalos sem resposta. Uma consulta demorada pode ter mais de uma causa.
- **Ao vivo** usa as leituras da Central, normalmente a cada cinco segundos.
  A janela não abre outra coleta nem envia dados pela rede. **Fixar gráfico**
  congela somente a visualização. Clique em um ponto ou use as setas para
  percorrer as leituras. A tecla End volta à última amostra.
- **Registros críticos e marcadores** abre os cinco minutos anteriores e
  posteriores ao evento, na mesma inicialização. A lista inclui frequência
  baixa, margem térmica, mudanças de alimentação e incidentes disponíveis na
  auditoria. Para investigar uma hora mais antiga, selecione uma linha em
  **Auditoria** e clique em **Gráficos**. **Voltar ao vivo** retoma a janela atual.
- **Atualizar** relê o histórico local em segundo plano. A janela consulta até
  576 leituras da linha do tempo e 360 registros da auditoria por consulta.
  Guarda até 1.440 leituras ao vivo em memória. As opções de intervalo mostram
  somente os dados disponíveis. Lacunas, sensores ausentes e leituras antigas
  da APU ficam sem valor. A tela informa se a cobertura é parcial.

No Jupiter, o histórico tenta preservar as amostras vizinhas de uma queda
para a faixa de 400 MHz, de uma falha de refrigeração ou de uma mudança
de alimentação. Os marcadores mostram a distância no tempo até os eventos
observados nos 30 segundos anteriores ou posteriores à queda. A confirmação
de um contrato USB-C exige duas leituras consecutivas do mesmo controlador
e uma única entrada de alimentação do sistema. Veja os
[critérios de validação e os limites](docs/RELEASE-0.2.0b29.md).

**Driver da Valve.** Abra **Opções → Diagnóstico → Steam Deck · driver da
Valve e kernel** ou consulte `folego deck-kernel status`. A consulta
é de leitura. A [manutenção opcional no BigLinux](docs/RELEASE-0.2.0b31.md)
exige revisão, confirmação única e uma autenticação do Polkit. O assistente
instala em paralelo somente o pacote revisado, com SHA-256 fixado e assinatura
conferida pelo Pacman. Não sincroniza índices nem exige a atualização completa
do BigLinux. A revisão mostra o arquivo e o tamanho. A confirmação autoriza
o Fôlego a baixar só esse pacote, mesmo em rede sem exceção. Um arquivo já
salvo na pasta de downloads é reaproveitado. O kernel novo só vira
padrão no GRUB depois de conferidos os módulos da Valve, a entrada do menu e
o driver do disco no initramfs. A entrada anterior é preservada e o reinício
fica a cargo do usuário.
Instalar ou abrir o Fôlego nunca dispara essa operação.
Depois de iniciar, consulte novamente o diagnóstico. A orientação considera
o kernel em uso e a associação do driver. No JSON, `message` descreve a
situação atual e `receipt.message` preserva o texto da operação original.
A seleção registrada é histórica. A consulta simples não relê o GRUB.

Ao observar a entrada na margem térmica, o gravador pode antecipar uma
amostra, no máximo uma vez por minuto, sem ampliar as cotas. No Jupiter,
se a queda para a faixa de 400 MHz coincidir com um sinal da ventoinha
ou uma restrição da APU, ele pode preservar até duas leituras adicionais
dos sensores em dois minutos. O resumo conta amostras, sem estimar a duração
da queda. Use `folego disk timeline --samples 181 --json` e consulte
`cpu_floor` para ver a cobertura da ventoinha, temperaturas e potência.
O gráfico
mostra o que foi medido. Um evento entre coletas pode passar despercebido,
e a coincidência de dois sinais não determina a causa do incidente.

O aviso de saturação aparece na Central, e a
capacidade a partir de 85% do limite aparece na aba Disco e na CLI. A leitura
principal da GUI ocorre a cada 5 segundos; o alerta de pressão usa o PSI já
coletado, exige leituras sustentadas e limita avisos na bandeja a um por tipo
de pressão a cada 5 minutos. O histórico registra também as médias PSI de
60 segundos, em porcentagem, para explicar avisos após um reinício. O alerta
recomenda reduzir tarefas pelo aplicativo responsável e não altera processos.
O plano para
continuidade e dossiês está no [roadmap de resiliência](docs/ROADMAP-RESILIENCIA-HOST.md).
A base funcional para economia estável, os serviços por capacidade e o roteiro
de novo diagnóstico estão no [guia do host Jupiter](docs/BASE-DO-HOST.md).
O diagnóstico diferencia pedidos de reinício, desligamento e parada registrados
pelo logind. A solicitação registrada não comprova o fim do boot. Journal ausente
ou ilegível mantém o encerramento desconhecido; ausência de registro não prova
falha elétrica, térmica ou da GPU.
`disk recovery` só verifica identidade da
origem, montagem, acesso bruto, ferramenta e destino independente com espaço
para imagem integral e margem. A checagem não abre o dispositivo nem concede
autorização futura: todos os pontos devem ser revalidados antes de qualquer
cópia ou reparo.
Sem permissão, sensor ou histórico, a interface mostra **desconhecido**. As
orientações não executam `ntfsfix`, `btrfs scrub`, `btrfs check --repair`,
parada de serviços ou reinício do host. Consulte também [os limites e o
mockup](docs/handoff/validation/host-guard-2026-11-05/README.md).

Para NTFS danificado, a [documentação do NTFS-3G](https://github.com/tuxera/ntfs-3g/blob/edge/ntfsprogs/ntfsfix.8.in)
limita `ntfsfix` a algumas inconsistências fundamentais. A cópia de resgate
retomável pode usar [GNU ddrescue](https://www.gnu.org/software/ddrescue/manual/ddrescue_manual.html)
quando houver destino independente suficiente e o volume puder ser desmontado
sem interromper consumidores desconhecidos. A pré-checagem do Fôlego não cria
essa cópia; a fonte original não é reparada automaticamente.

Para acompanhar um comando seu como sessão protegida:

```bash
./dev run session run --project meu-projeto --manter-ativo -- comando argumento
```

Alterações exigem uma escolha explícita. O redimensionamento do runtime apresenta
opções antes de executar e usa autenticação do sistema. Ele altera uma configuração
**global do logind** e remonta somente o runtime do usuário atual. Não o use para
substituir o diagnóstico de um produtor descontrolado.

Uma operação sem resposta permanece desconhecida. Consulte o mesmo ID:

```bash
./dev run operation ID --json
./dev run tmpfs runtime-size --reconciliar ID --json
```

A reconciliação verifica evidência de término e o estado atual; não repete o
redimensionamento. Se a evidência ainda faltar, a operação continua bloqueada.
Em uma falha parcial, o resultado informa separadamente o tamanho montado e a
configuração persistente. A configuração anterior, quando existia, é preservada
no caminho `previous_config` devolvido pela operação para recuperação explícita.

### Evidência de cortes abruptos

Após um travamento, abra **Disco → Saúde do host → Comparar kernels** ou
execute `folego disk kernels --json`. A comparação consulta até oito sessões
anteriores sob demanda. O resultado separa pedidos de encerramento de sessões
sem registro final e aponta lacunas no journal. A sessão atual fica de fora.

Em **Ver gráficos**, selecione o incidente e o período de 15 minutos. Quando
há dados suficientes, o Fôlego preserva uma cópia dos minutos anteriores à
última amostra do boot interrompido, mesmo com o histórico principal cheio.
Use `folego disk timeline --boot-id UUID --samples 181 --json` para consultar
um boot específico. A janela é limitada a 181 leituras e 512 KiB por incidente.
Registros anteriores e a cópia curta permanecem independentes.

O comando `folego disk crash-evidence status` mostra também o estado do
pstore EFI e os sinais legíveis no kernel e no arquivo do systemd. Registros
persistentes podem pertencer a outros boots. A consulta por si só não escreve
na EFI, no journal ou no GRUB.

Ao **ativar** a opção em **Opções → Evidência de cortes** (ou pela CLI), o Fôlego grava dois arquivos
próprios: `/etc/systemd/journald.conf.d/60-folego-crash-evidence.conf`, que define
journal de até 500 MB gravado a cada 15 s, e
`/etc/default/grub.d/90-folego-crash-evidence.cfg`. O segundo inicia o kernel sem
`nomce nowatchdog nosoftlockup tsc=nowatchdog`. A operação pede autenticação,
reinicia o journald e regenera o GRUB. O kernel muda no próximo boot. Desligar
remove os dois arquivos e repete o processo. `/etc/default/grub` e `journald.conf`
não são editados. Conteúdo diferente nesses caminhos bloqueia as duas direções.

```bash
./dev run disk crash-evidence status
./dev run disk crash-evidence enable --confirmar   # ou disable --confirmar
```

Se o recibo de uma alteração estiver pendente ou não puder ser verificado, a
opção bloqueia novas alterações e mostra o estado observado. A consulta de
estado apenas lê a configuração e o recibo do último pedido.

### Revisão dos espaços de QA

No checkout, `./dev qa-status` mostra o inventário retido, os limites e os
resultados superados para revisão. Use `--json` para inspeção por scripts.
A revisão mantém ativas, citadas, interrompidas, desconhecidas e as evidências
mais recentes de cada perfil. Nenhum workspace é limpo pelo comando.

## Supervisão de entrada

A aba **acessibilidade** tem **cards que são botões**: clique em teclado,
trackpads, toque, controles, teclado virtual, saída de áudio ou microfone para
habilitar e verificar aquela capacidade. **Habilitar tudo** tenta cada uma e
apresenta resultados separados. Verde indica configuração verificada no sistema;
amarelo indica falha, conflito ou ausência de confirmação. O teste físico continua
necessário. **Verificar agora** mostra horário e resumo; **Registrar configuração
para preservar** salva as entradas habilitadas e solicita a persistência das
preferências ao responsável compatível. O resumo também aparece na central. As fontes
são locais: kernel, compositor e, quando disponíveis, serviços de áudio e
responsáveis externos. PhaseZero e RetroFE são integrações opcionais.

Em **KDE/Wayland**, o reparo suportado reabilita uma entrada identificada no
KWin. A política automática preserva somente dispositivos antes observados
habilitados; estado incompleto, outro responsável ou uma operação sem resultado
bloqueiam a atuação. Em outros desktops, a observação disponível continua,
com indicação explícita da ausência de backend de reparo.

Para ativar a política e o monitor da sessão do usuário:

```bash
./dev run accessibility enable --confirmar
./dev run accessibility install --confirmar
```

O monitor funciona após fechar a janela e acompanha o login gráfico. Antes de
desabilitar uma entrada intencionalmente, pause os reparos:

```bash
./dev run accessibility disable --confirmar
```

No Steam Deck, **Reenumerar áudio automaticamente após falha conhecida**
permite recuperar o desaparecimento comprovado do perfil interno no WirePlumber.
A opção é persistente e começa desligada. A guarda verifica referência saudável,
responsável, preferência, placas e captura, com orçamento e pausa após resultado
incerto. O cartão do microfone também oferece recuperação manual. Pendências de
entrada preservam os reparos independentes de áudio. O guia detalha os critérios.

Para controlar o início com a sessão pelo terminal:

```bash
./dev run startup enable --confirmar
./dev run startup disable --confirmar
```

Enumeração não comprova movimento, clique, digitação, toque ou áudio físico.
Reparos de driver, atalhos Steam, perfis de jogo e entrada antes do login não
fazem parte do executor **automático**. Na ação manual, um reparador FTS dedicado
e registrado pode recuperar a tela de toque em hardware compatível, com
autenticação do sistema quando necessária. Nenhuma ação fecha o Steam ou
reinicia o desktop. O [guia de acessibilidade](docs/ACESSIBILIDADE.md)
explica limites, recuperação, desinstalação e coordenação com outras aplicações.

## Uma revisão, uma operação

As ações de ajustes, liberação de tmpfs, restauração e expiração preparam uma
revisão durável antes da confirmação. A GUI compara os alvos e tamanhos com a
lista apresentada, exibe o código e a validade e executa o mesmo plano.
Mudanças posteriores em conteúdo, backup ou vítimas recusam o efeito.

Na aba **opções**, consulte pelo código, verifique operações pendentes ou cancele
uma revisão que ainda não iniciou. A confirmação de um resultado libera somente
o bloqueio da operação correspondente. Resultado desconhecido não autoriza retry.
Um exemplo pela CLI, sem executar na primeira etapa:

```bash
./dev run review plan --command '["tune","apply","edge.startup_boost"]' --json
./dev run review pending --json
./dev run review reconcile ID --json
./dev run review cancel ID --confirmar --json
```

Para executar, passe o objeto `review` completo a `review execute --plan JSON
--confirmar --json`. Expiração e purga também exigem `--irreversivel`. Os comandos
diretos dos domínios continuam disponíveis e usam o mesmo coordenador.

## Temporários do próprio Fôlego

Os workers de consulta/mutação registram raiz/diretório, boot, PID/starttime e sessão.
Em raízes registradas migradas no Btrfs, o término certificado libera uma vaga
ativa e o histórico continua acessível no caminho original. O novo recibo
combina o UUID do filesystem com o identificador de subvolume, inode e geração
do kernel. O movimento de um payload para `.retained` exige também ausência
comprovada de consumidores e referências no mesmo filesystem persistente.
**O conteúdo é preservado; não há exclusão automática de payloads.**

O limite de 256 vagas ativas ou incertas permanece. A área de execução migrada
comporta até 1.024 diretórios entre vagas ocupadas e histórico ainda no local.
Quando lota, o Fôlego abre outra área e retira da contagem as áreas sem
vagas ocupadas. A identidade delas continua verificada e os resultados
permanecem acessíveis por ID. Até quatro áreas com pendências podem
coexistir. Uma leitura incompleta de processos impede a exclusão física,
mas o histórico encerrado por si só não esgota as vagas.

Nas raízes migradas, o monitor e o launcher da CLI fazem a manutenção.
A CLI verifica uma área após a conclusão a cada 16 posições ou ao
retirar áreas da contagem. Um lote remove até 16
recibos próprios com término certificado há pelo menos sete dias e apenas
os diretórios vazios correspondentes. Exige identidade, ausência comprovada
de consumidores e referências, diário e revalidação. O Modo Auditor bloqueia
a operação. Arquivos de trabalho, fixtures, legados e estados incertos ficam
protegidos. Consulte `jobs status --json` para ver `closed_store_count` e
`cleanup`. Um diário em `prepared` exige revisão antes de outra limpeza
naquela área. A recuperação por ID de recibos vazios já removidos expira.

O arquivo `.retained` tem orçamento de 1 GiB e inventário limitado.
O comando `jobs migrate` consulta a elegibilidade. Com `--confirmar`, registra
uma área de execução nova na mesma raiz e mantém todos os caminhos antigos.
Se houver interrupção, o mesmo comando retoma a intenção registrada.
`.scratch/dev-tests` tem sua própria política de manutenção.

```bash
./dev run jobs status --json
./dev run jobs migrate --root "$PWD/.dev/runtime/general/folego-jobs" --json
./dev run jobs migrate --root "$PWD/.dev/runtime/general/folego-jobs" --confirmar --json
./dev run jobs retain --confirmar --json
```

`--root CAMINHO` seleciona uma raiz própria explicitamente. A aba **opções**
mostra a raiz dos jobs da GUI e permite solicitar a retenção sem apagar dados.

## Seu trabalho vem primeiro

- **Intenção antes do efeito.** Mutações coordenadas registram o que será feito e o resultado observado.
- **Desconhecido continua desconhecido.** Timeout, leitura incompleta ou falta de evidência não autorizam uma repetição cega.
- **Processos têm identidade.** Proteções consideram boot, PID/starttime, sessões, exclusões e ancestrais; SIGKILL é uma ação manual separada.
- **Dados importantes são protegidos.** Projetos, Git, credenciais, bancos, modelos, volumes e discos virtuais têm restrições próprias.
- **Recuperação é parte do fluxo.** Cópias de tmpfs exigem destino persistente, espaço, staging e verificação.
- **Presets não concedem permissão.** Modos Manual, Assistido e Automático são distintos; o executor automático de recursos está desligado. A política de entrada é separada e precisa de ativação explícita.

## Estado do projeto

Há testes de núcleo, CLI, persistência, falhas, processos próprios e Qt offscreen,
além de evidências de desktop documentadas. Isso não equivale a certificar todos
os ambientes ou considerar o produto concluído.

Um ensaio contínuo de **duas horas reais** foi aprovado no perfil controlado:
GUI Wayland com coletor sintético, workers e cancelamentos próprios, arquivo
restaurado e diário verificado. [Resultados e limites](docs/handoff/validation/session-resilience-2026-10-30/soak/README.md).

O inventário e a recuperação dos temporários administrados e o fluxo “Dar fôlego”
estão integrados à GUI e à CLI. A retenção real neste host ainda depende de
comprovar a ausência de consumidores que hoje não podem ser inspecionados. A
matriz física de acessibilidade e desktop segue parcial. O ensaio anterior vale
somente para a fonte congelada nele. Na [b24](docs/RELEASE-0.2.0b24.md), o
ensaio offscreen de duas horas foi reprovado por um pico de atraso de 602 ms
para um limite de 500 ms.

O estado técnico vigente, os comandos verificados e as próximas tarefas ficam em
[HANDOFF](docs/HANDOFF.md). O [diagnóstico consolidado](docs/DIAGNOSTICO-2026-10-24.md)
preserva o alcance e as limitações das evidências históricas.

## Desenvolvimento

```bash
./dev test-headless   # núcleo e CLI, sem Qt
./dev test            # suíte completa com Qt offscreen
./dev check           # ambas, sequencialmente, e revisão de whitespace
```

Os testes usam HOME/XDG privados e temporários exclusivos em disco. As suítes
completas devem rodar sequencialmente. Logs ficam em `.scratch/dev-tests/`, com
orçamentos de revisão e sem limpeza automática.

```text
src/folego/
├── core/            # coleta, saúde e proteção; sem Qt
├── actions/         # operações por domínio e integração com o coordenador
├── orchestration/   # planos, diário, autorização e resultados
├── safely/          # persistência, verificação e recuperação
└── ui/              # central, widget, bandeja e apresentação do estado
tests/               # contratos e regressões em árvores descartáveis
tools/               # bootstrap e verificadores de desenvolvimento
packaging/           # instalação e launcher
```

Leia [CONTRIBUTING](CONTRIBUTING.md) para preparar uma contribuição e
[AGENTS.md](AGENTS.md) para as regras de trabalho automatizado.
Problemas reproduzíveis e propostas bem delimitadas são bem-vindos em
[Issues](https://github.com/Misael-art/Folego/issues).

## Licença

O código do Fôlego é disponibilizado sob a [licença MIT](LICENSE).
Dependências mantêm suas próprias licenças; veja [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES.md),
incluindo os avisos de Qt/PySide6.

### Downloads dos agentes por rede

Em **Opções → Downloads dos agentes por rede**, escolha um perfil e marque
a caixa para dispensar o download manual acima de 70 MB naquela rede.
Desmarque para restaurar a regra. **Atualizar redes** consulta os perfis já
usados do NetworkManager. A lista distingue nomes iguais pelo início do UUID.
Um perfil Ethernet reutilizado em locais diferentes compartilha a escolha.
O Fôlego salva localmente apenas os UUIDs das exceções.

A regra se aplica a agentes participantes em projetos que aceitam essa
exceção. O limite considera o tamanho total de um pacote dividido. A escolha
atua na decisão de iniciar a transferência. A velocidade em MB/s continua sob
controle do aplicativo de download. Redes novas, rotas ambíguas, VPN ativa
detectada, falhas de leitura e Modo Auditor mantêm o padrão manual.

```bash
folego downloads status
folego downloads exempt UUID --confirmar
folego downloads restrict UUID --confirmar
folego downloads check --json
```

O agente consulta `check` imediatamente antes da transferência e novamente ao
trocar de rede. A exceção exige saída zero, `ok: true` e `exempt: true`. Essa
consulta omite os nomes e identificadores dos perfis.

### Orientação de cuidado nos agentes

Em **Opções → Cuidado do host pelos agentes**, habilite a orientação para que
o Fôlego procure os clientes compatíveis a cada três minutos enquanto estiver
aberto. Ele acrescenta um bloco identificado nas instruções globais; desligar
retira somente esse bloco, preservando as diretrizes pessoais e edições posteriores.
O recurso começa desligado em novas instalações; neste Jupiter foi habilitado.
Não inicia/reinicia agentes nem impõe limites de CPU/RAM pelo sistema.

CLI: `folego ai care-status --json`, `care-enable --confirmar`,
`care-disable --confirmar`, `care-sync` e `care-reconcile`.
Arquivos, limites, migração da aplicação manual e recuperação em
[BASE-DO-HOST.md](docs/BASE-DO-HOST.md).
