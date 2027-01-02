# Instruções portáteis para agentes

Comece por `README.md`, `docs/HANDOFF.md`, `docs/DIAGNOSTICO-2026-10-24.md`,
`docs/NOVO-HOST.md` e `docs/BASE-DO-HOST.md`. Esses arquivos descrevem a situação atual; os registros
de 17/18 de outubro preservam o histórico e não devem ser lidos como aceite total.
Este projeto não depende do HOME, disco, venv, serviços ou skills do host anterior.

<!-- BEGIN HOST RESOURCE CHECK -->
## Cuidados obrigatórios com os recursos do host

- Priorize a estabilidade da sessão. Antes de builds, suítes longas, instalações, extrações, cópias grandes, indexações, modelos locais ou VMs, meça CPU/carga e PSI, MemAvailable, atividade de swap, pressão de I/O, espaço livre no destino e nos temporários e temperatura com os limites do próprio sensor. Inspecione processos concorrentes por RSS e comando completo: prioridade baixa ou CPU momentaneamente baixa não significam ausência de outro build. Estime pico de RAM, saída em disco e paralelismo antes de iniciar.
- Execute uma carga pesada por vez no host, incluindo as de outros IDEs, CLIs e agentes. Comece com um job/worker; use no máximo dois somente com margem medida e se o wrapper do projeto permitir. Serialize suítes completas, builds, VMs e QA. Delegar tarefas não autoriza multiplicar cargas locais. nice/ionice não limitam consumo nem substituem a medição.
- Neste Jupiter com cerca de 14,5 GiB de RAM compartilhada com a GPU, planeje manter ao menos 4 GiB e 25% da RAM disponíveis depois do pico estimado; adote a maior reserva. No disco persistente, preserve ao menos 10 GiB além da saída estimada, com margem extra para staging e verificação de cópias. Confira o filesystem real: /tmp e /run/user podem ser tmpfs e consumir RAM. Use temporários privados no disco e o wrapper/ambiente já gerenciado pelo projeto; limite e registre a retenção das saídas.
- Não inicie outra carga pesada com swap-in/out contínuo, PSI sustentada, pouca margem ou temperatura a menos de 10 °C do trip passivo. No Jupiter, use 90 °C como ponto conservador para adiar a carga; isso é política preventiva, não diagnóstico da causa dos cortes. Se limites ou medições estiverem indisponíveis, obtenha a evidência antes da carga pesada. Swap apenas ocupado não prova pressão atual.
- Reavalie durante operações longas, em intervalos de 15–30 s ou por telemetria equivalente. Com pressão crescente, reduza lote/jobs ou pause apenas o trabalho próprio quando for seguro, antes de esgotar a reserva ou se aproximar do limite térmico. Preserve processos de outras tarefas e continue trabalho leve independente enquanto aguarda margem.
- Não crie folga encerrando agentes, daemons, apps ou a rede inteira, limpando caches compartilhados/dados pessoais ou reiniciando a sessão. Não use stress, enchimento de RAM/disco, descarga ou aquecimento como QA no host físico. Sem instalações globais por conveniência. Encerre somente filhos temporários próprios, identificados e acompanhados; preserve evidência e trabalho útil com recuperação verificável.
- Faça os checks pertinentes em lotes proporcionais ao risco e registre ambiente, limites e resultado; não afrouxe gates para obter verde. Ao criar outro perfil de agente, leve estas diretrizes ao arquivo global realmente carregado e confira sua descoberta. Estas instruções não ampliam grants nem substituem os contratos do projeto.
<!-- END HOST RESOURCE CHECK -->

## Ambiente e verificação

- Linux, Python 3.14.7 e Qt/PySide6. Use `./dev`, que instala ferramentas em
  `.dev/`, usa `uv.lock` e mantém ambientes GUI/headless separados. Não use o
  Python do sistema, `pip --user`, `sudo pip` ou o antigo `.venv` para desenvolver.
- `./dev setup --system-deps` prepara também bibliotecas nativas suportadas;
  `./dev system-deps` apenas mostra o plano. Não executar instalações privilegiadas
  no host atual para repetir uma prova já disponível.
- `./dev test-headless`, `./dev test`, `./dev check`: suítes sequenciais, HOME/XDG
  privados, Qt offscreen e temporários exclusivos em disco. Não usar `/run/user`
  como TMPDIR, compartilhar basetemp ou rodar duas suítes completas em paralelo.
- Se `rtk` existir, prefixe comandos shell com `rtk`/`rtk proxy`; sem ele, use
  os comandos diretamente. Não é necessário instalar RTK para executar o wrapper.
- Não instalar ferramentas ou serviços globais por conveniência. Não alterar
  perfis de shell, limpar diretórios do usuário, habilitar autostart ou automação.
  `.dev` e `.scratch/dev-tests` têm limites de revisão; nada é apagado automaticamente.
- Pedido posterior de 29/10–30/10: **início com a sessão ligado por padrão**, com
  opção persistente na GUI/CLI para desligar. Autoriza o autostart do Fôlego e
  do seu monitor de entrada, preservando arquivos pessoais. Não amplia grants.
  Autoriza também retenção dos temporários gerados pelo próprio Fôlego, somente
  com identidade/encerramento e referências comprovados, em destino persistente
  limitado; preservar payloads, legados e estados incertos. Não adotar fixtures
  pytest, limpar caches compartilhados ou interromper a sessão física para QA.

## Contratos do produto

- `core`, `actions` e CLI não importam Qt. Widgets apresentam estado e pedem
  operações; sinais e I/O pesado saem do loop gráfico por workers.
- Ausente, parcial, ilegível, antigo e schema desconhecido não viram vazio,
  seguro, livre ou abandonado. Falta de evidência protege e bloqueia o efeito.
- Intenção durável antes do efeito, IDs estáveis e consulta/reconciliação.
  Resultado incerto não significa que nada ocorreu e não permite retry cego.
- Boot/starttime/pidfd, sessões `keep_active`, exclusões, ancestrais e propriedade
  precisam ser revalidados no ato. Idade, nome, PPID=1 e CPU baixa não autorizam sinal.
  SIGTERM exige acompanhamento; SIGKILL é manual, separado e confirmado.
- Projetos, Git, credenciais, bancos, modelos, volumes e discos virtuais são
  protegidos. Cópias de tmpfs exigem destino persistentemente comprovado, espaço,
  staging, verificação e recuperação. Preservar origem ou cópia certificada.
- Preset não amplia grant. Manual/Assistido/Automático são modos distintos.
  Executor automático e arquivamento de fixtures continuam desligados.
- Exceção autorizada em 29/10: supervisão automática **de entrada**, com política
  própria e unit `folego-accessibility.service`. Reabilitar somente entradas
  identificadas previamente habilitadas no KWin, por diário/coordenador,
  revalidação, orçamento e disjuntor. PhaseZero não é dependência; owners
  opcionais ativos/desconhecidos protegem o recurso. Não ampliar para drivers,
  Steam, áudio, boot, limpeza ou sinais. Testes de efeito continuam descartáveis.
- Testar efeitos só em árvores descartáveis e filhos criados pelo próprio teste.
  Nunca encher runtime real, sinalizar agentes/daemons de trabalho ou recriar
  serviços UUID para produzir evidência.

### Reparo automático do estado SQLite do Codex solicitado em 26/11

O usuário autorizou o Fôlego a reverter automaticamente uma transação SQLite
interrompida (*hot journal*) nos bancos em modo rollback da raiz do Codex
(`$CODEX_HOME` ou `~/.codex`) e de `sqlite/`, depois que isso travou o Codex
Desktop. O efeito exige diário de intenção, cópia verificada em destino
persistente, revalidação no ato e nenhum processo usando o banco. Ele passa pelo
Modo Auditor e por um disjuntor. Só o SQLite reverte; nada é apagado à mão, WAL
não é tocado e nenhum processo é sinalizado. Escopo em `actions/codex_state_recovery.py`.

### Perfis de controle de desktop solicitados em 25/11

A escolha persistente do usuário no seletor ou na CLI autoriza o mapa alternativo
PhaseZero no desktop KDE do Deck. Steam Input é o padrão. O monitor de entrada
só pode iniciar a unidade transitória própria no desktop verificado, com recibo,
orçamento e conferência das saídas virtuais. O leitor usa HID em modo de leitura
e captura temporariamente os dois canais internos do mesmo Deck. Jogos,
front-ends, leases e outros mapeadores têm prioridade. Ao sair, o kernel libera
os descritores. Preservar controles externos, drivers, sessões e perfis do Steam.
O escopo e o retorno físico estão em `docs/ACESSIBILIDADE.md`.

### Recuperação manual autorizada em 30/10

O incidente de entrada autoriza cards acionáveis e **Habilitar tudo**: solicitação
manual ao owner registrado, habilitação KWin, abertura explícita do teclado,
configuração do endpoint de áudio revisado e reparador FTS dedicado do owner.
Registrar configuração pode preservar entradas habilitadas e preferências no
owner, inclusive a persistência FTS suportada. Usar intenção/ID, revalidação e
resultado por capacidade; desconhecido bloqueia repetição. Não autoriza fechar
Steam, reset USB, alterar perfis às cegas ou reiniciar a sessão como teste.
A supervisão automática continua restrita ao contrato anterior de entrada.

### Download do kernel do Deck autorizado em 30/12

Pedido do usuário: o processo do driver da Valve deve ser automatizado, e o
próprio Fôlego baixa o pacote. A confirmação única da revisão, que mostra
arquivo, tamanho, origem e SHA-256, dispensa a etapa manual acima de 70 MB
somente para esse pacote fixado. Outros downloads seguem a regra por rede.
Instalação e padrão do GRUB continuam sob demanda, sem reinício automático.

### Modo Desempenho autorizado em 03/11

Pedido do usuário: Modo Desempenho opcional que monitora e **fecha
automaticamente** apps fora do desenvolvimento com agentes, conforme
`docs/MODO-DESEMPENHO.md`. Desligado por padrão; somente regras de alvo
explícitas ativadas pelo usuário; fechamento pelo canal do app (bandeja, unit,
janela) com intenção/ID, revalidação no ato, orçamento e disjuntor. Agentes,
projetos e classes protegidas nunca são alvo. SIGKILL continua manual.

### Recuperação de enumeração de áudio autorizada em 11/11

O pedido de revisão da autorrecuperação autoriza reenumerar somente a unit de
usuário `wireplumber.service` no defeito comprovado do Deck em que a placa
interna está em `off` e o perfil interno persistido desapareceu da enumeração,
com ALSA presente. Exige opt-in próprio, referência saudável para automação,
unit de sistema sem drop-ins, executável/boot/PID/starttime/cgroup comprovados,
ausência de outra placa/entrada física ativa, preferência externa compatível,
intenção/ID, revalidação, orçamento e disjuntor. A solicitação manual pode usar
a preferência persistida comprovada quando ainda faltar referência no Fôlego.
Uma enumeração genérica desconhecida continua protegida. O usuário autorizou
instalação no host, commit, PR e prévia deste incremento após os gates.

Pedido de 13/11 amplia a mesma opção para a falha comprovada em que o perfil
interno saudável está ativo e suas rotas físicas faltam após erro de dispositivo
ocupado. Exige preferência salva, captura ALSA, PCMs internos livres e os erros
de captura e reprodução da placa no journal do boot e dos responsáveis atuais.
Mantém opt-in, referência saudável, duas amostras recentes, diário/coordenador,
revalidação no ato, orçamento, disjuntor e confirmação da cadeia física.
O incremento deve ser instalado neste host com a opção habilitada.

### Guarda de perfil de energia autorizado em 09/11

Pedido do usuário após os desligamentos por queda de voltagem: o Fôlego pode
**reduzir automaticamente o perfil de energia** (`powerprofilesctl`) na descarga
— equilibrado em atenção, economia em crítica — e devolver o perfil anterior com
o carregador, se ninguém o trocou. Ligado por padrão, com opção persistente em
Opções. Recibo com intenção/ID antes do efeito, confirmação por leitura,
orçamento por hora e pausa após resultado não confirmado. Não autoriza fechar
ou pausar processos, suspender, alterar brilho/TDP nem elevar o perfil.

## Organização do desenvolvimento

Pedido de 12/11: autoriza a orientação de cuidado como recurso opcional do
Fôlego, com descoberta periódica de IDEs/CLIs compatíveis e gravação somente de
um bloco próprio identificado. Desligar retira esse bloco, preservando demais
diretrizes, edições posteriores e permissões. Neste host deve ficar habilitado;
em outras instalações começa desligado. Migração da aplicação manual exige
manifesto e hashes comprovados. Intenção/ID, revalidação, reconciliação e orçamento
precedem efeitos; resultado incerto não permite replay automático. Não ampliar
grants, reiniciar agentes ou varrer projetos. Autoriza instalação neste host e
publicação da prévia após os gates.

Pedido posterior de 11/11, após os novos cortes: autoriza a opção **Sessão básica
do Plasma**, ligada por padrão, com controle persistente GUI/CLI, aplicação no
host, commit, PR e prévia após os gates. Reduzir autostart de aplicativos e
serviços opcionais identificados e a restauração de aplicativos do Plasma,
preservando originais e restauração verificável. Preservar a base funcional,
Fôlego e seu monitor de entrada. Não parar aplicações/agentes em andamento,
alterar serviços de sistema, reiniciar a sessão física para QA nem ampliar
grants de efeitos. Itens desconhecidos permanecem protegidos e visíveis.

Pedido de 08/11: autoriza, para o erro nativo Web `Selected model is at capacity.
Please try a different model.`, solicitar automaticamente o ciclo do responsável
de recuperação já habilitado e verificado da mesma conta. Usar diário/ID,
revalidação, deduplicação e orçamento; sem replay de tarefa, troca de conta/modelo,
renovação de credenciais ou restart direto de agentes pelo Fôlego. Autoriza
instalação/teste local e publicação de prévia deste incremento após os gates;
não autoriza merge nem certifica recuperação de indisponibilidade do provedor.

1. Escolha uma pendência de `docs/HANDOFF.md`; reproduza o contrato que falha.
2. Entregue um incremento integrado em CLI/GUI quando aplicável; evite módulos
   sem chamada de produção e reescritas amplas antes de estabilizar contratos.
3. Rode o teste focado e a suíte pertinente. Registre comando, ambiente, contagem,
   evidência e limitações. Não ampliar limites para transformar uma falha em verde.
4. Atualize a passagem e faça commits pequenos e descritivos. Não descartar o
   working tree com reset/clean/checkout em massa. Preserve alterações existentes.
5. Offscreen não certifica compositor. Um loop acelerado não prova horas reais.
   Tentativa interrompida não é aprovada; não somar durações de tentativas.

A entrega de migração autorizou commit, push e PR; não autorizou merge,
publicação de release do produto, autostart ou ações automáticas no host.
A solicitação posterior de 29/10 autoriza exclusivamente o monitor de entrada
descrito acima e sua persistência na sessão do usuário; as demais proibições
permanecem.

## Coleção Projects: continuidade e organização

- Política comum: [../AGENTS.md](../AGENTS.md), especialmente autonomia, testes, GitHub e recursos (§§5–10); raiz/branch em [registro central](../.workspace/projects.json). A orientação atual de raiz única substitui recomendações históricas de criar worktrees/clones por tarefa; os contratos técnicos e gates deste projeto permanecem obrigatórios. Em outro host, preserve este mesmo método em um único checkout registrado, sem recriar caminhos antigos.
- Antes de implementar, leia `README.md`, `docs/HANDOFF.md` e `docs/DIAGNOSTICO-2026-10-24.md`, identifique causa, owner, dependências e aceite. Procure a solução oficial existente e integre nela; não introduza soluções concorrentes, aliases ambíguos ou refatorações fora do pedido. Neste host, a única raiz é `/home/misael/Projects/Folego`.
- Execute o lote até implementar, testar, revisar e preservar a continuidade. Resolva decisões reversíveis pelo contexto; não pare em planos nem peça confirmação para editar/testar o que já está autorizado. Comunique descobertas, bloqueios e entrega, sem narrar cada comando ou pequeno avanço.
- Planeje a retenção das saídas. Reutilize ferramentas/ambientes compatíveis, limite jobs e encerre somente processos temporários próprios. Não mate trabalhos alheios, limpe caches compartilhados ou apague evidência para obter um gate verde.
- Ferramentas, Python e ambientes ficam em `.dev/`; QA em `.scratch/dev-tests/`, com limites do wrapper. Reutilize `./dev`; rode `./dev check` sequencialmente quando pertinente. Preserve a distinção GUI/headless.
- Faça os checks pertinentes a toda alteração; para documentos, revise diff, referências e coerência. Para código, cubra comportamento/regressão e execute os gates aplicáveis, sem desativá-los. Para alterações de GUI/launcher, percorra o fluxo no KDE/Wayland real disponível, em sessão própria. Qt offscreen valida contratos, sem aprovar o compositor, arraste físico ou soak de duas horas. Teste efeitos somente em filhos/árvores próprios; automação do produto permanece desligada.
- Reutilize a autenticação válida e os helpers existentes. Nunca peça senha/token no chat, copie sessões ou grave credenciais em código/log. Se faltar acesso indispensável, solicite uma única ação pelo fluxo oficial, preserve o estado e avance no trabalho independente; não repita permissões já concedidas.
- Confira remoto, PRs e checks do SHA antes do lote e ao publicar; reutilize o PR da mesma branch/objetivo. Revise arquivos explícitos, segredos e tamanho, faça commit/push do incremento autorizado e confirme o SHA remoto. Sem stage global de resgates, push forçado, merge de pesquisas ou publicação de dados privados. Não faça polling contínuo de CI.
- Neste host com resets abruptos, nenhum incremento revisável pode depender apenas do disco local: após gates, confirme o commit no GitHub e registre o SHA e o estado dos checks na passagem. Dados que não pertencem ao Git exigem recuperação independente antes de eventual reinstalação.
- PR cabe ao incremento revisável; release somente a marco elegível com versão/artefatos/notas e gates completos, dentro da autorização de publicação vigente. Não gerar release por manutenção destas regras. Preserve limites de merge/deploy e falhas preexistentes; acesso autenticado não amplia autorização.
- Fontes e receitas ficam no Git; bancos, ROMs, assets privados, SDKs, builds, caches e pacotes de resgate seguem owner/destino próprios e recuperação verificável. `.gitignore` não é backup. Novo arquivo acima de 10 MiB exige revisão; downloads acima de 70 MB são manuais, inclusive o pacote dividido, com origem/tamanho/hash/destino preparados.
- Exceção local de 13/12 para o limite de download acima de 70 MB. Neste projeto, o usuário pode dispensar a etapa manual por perfil em Opções. Consulte `./dev run downloads check --json` no host imediatamente antes da transferência e novamente em cada mudança de rede. A exceção exige saída zero, `ok` e `exempt` ambos verdadeiros. Falha ou incerteza mantém o padrão manual. Preserve os requisitos de origem, integridade, destino e autorização da tarefa.
- Ao fechar, mantenha apenas os gerados necessários e atualize o handoff existente com SHA, testes no host, limites de validação, bloqueio e próximo passo. Não declare produto pronto quando faltar evidência do alvo real, nem deixe um único exemplar de trabalho útil sem proteção identificada.
