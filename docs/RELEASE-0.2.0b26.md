# Fôlego 0.2.0b26 para Linux

A prévia amplia o diagnóstico de travamentos do desktop e o acompanhamento de tarefas participantes.

## Depois de um reinício

Abra **Disco → Saúde do host** ou execute `folego disk health`. A tela identifica qual fonte registrou atividade por último e a diferença entre os horários. O relógio monotônico tem prioridade dentro de um mesmo boot. O intervalo observado não mede quanto tempo a máquina ficou travada.

Quando o boot anterior termina sem um pedido de desligamento reconhecido, o observador da interface procura preservar até seis amostras locais identificadas, o último horário do journal e categorias de eventos de vídeo. Consulte `folego disk timeline --boot-id UUID --json` com o UUID hifenizado. Uma janela parcial continua indicada como parcial. O diretório privado `host-timeline-incidents` aceita até 16 registros de 64 KiB cada. Uma cópia existente é verificada e preservada. Se a cota acabar, o painel informa a limitação.

A linha do tempo principal tem cota própria. Quando faltar espaço para uma linha, use `folego disk timeline-archive` para listar os boots encerrados e revise um deles pelo ID antes de confirmar. O comando preserva a consulta ao arquivo antigo. A contingência continua limitada aos dois últimos boots que a utilizaram. Os contadores de espaço referem-se à cota da aplicação.

## Vídeo e desempenho

- Quando disponíveis, as leituras incluem saídas ativas, mudanças de conexão, ocupação e temperatura da GPU AMD, uso de VRAM e GTT, idade do pulso da interface e da última resposta D-Bus do KWin. A resposta do KWin não comprova que o monitor recebeu imagem.
- A consulta de eventos após um incidente usa uma janela limitada do kernel e conserva somente categorias e horários. O Fôlego não coleta conteúdo de tela, EDID ou argumentos de comandos nesse diagnóstico.
- A abertura registra os tempos de construção da janela, bandeja, primeira pintura e primeiro pulso. Consultas secundárias começam em etapas. A primeira pintura pode ficar ausente na abertura direta pela bandeja.
- A linha do tempo mostra até três consumidores de CPU, com identidade de processo, grupo, sessão Linux e associação observada a agentes. O histórico distingue variações de páginas de swap da quantidade ocupada.

## Trabalho participante

Com estimativas, `folego session run` verifica a margem do host novamente durante o trabalho. No próximo ponto seguro, o próprio processo pode chamar `folego session checkpoint --ram-mib 768 --disk-mib 256 --destination .` com as estimativas da etapa seguinte e prosseguir apenas com saída zero. A consulta exige a mesma sessão e duas leituras estáveis. O launcher não encerra nem suspende processos para obter margem. A admissão mede o consumo de grupos de Python e FFmpeg e reconhece compilações Gradle.

## Instalação e limites

Confira os quatro arquivos da prévia na mesma pasta com `sha256sum -c SHA256SUMS`. A fonte completa inclui `./dev` e o lockfile. Após a extração, use `./dev setup` e `./dev gui` na raiz. O wheel e o sdist exigem Python 3.14 e o extra `gui` para a interface.

O diagnóstico permanece observacional. Não há identificação automática da causa física, intervenção em drivers ou garantia de evitar novo travamento. A prévia não certifica duas horas de estabilidade contínua. As evidências e os limites da validação estão na [passagem do projeto](HANDOFF.md).
