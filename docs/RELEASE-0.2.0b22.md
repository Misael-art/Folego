# Fôlego 0.2.0b22 — interface e monitoramento no Linux

Escolha **Barra de tarefas** na Central, no widget ou na bandeja para acompanhar RAM, CPU, temperatura e bateria sem manter uma janela flutuante. Em painéis que mostram apenas ícones, consulte a prévia da tarefa ou a bandeja. O menu **Ir para** abre a página de revisão escolhida. Em **Opções**, escolha a visualização inicial.

- A Central, o mini, o compacto e as barras compartilham navegação, temas e pausa. A Central recolhida adia a atualização das tabelas.
- Leituras incompletas não comprovam folga. A pausa ou a expiração retira números antigos e bloqueia controles de processos até uma nova leitura válida.
- O histórico e a consulta de referências de temporários receberam correções. O launcher participante pode aguardar uma carga concorrente antes de iniciar outra tarefa.

A prévia foi testada em KDE/Wayland com monitor ativo. Em repouso, o KWin pode demorar a confirmar o tamanho do widget. A apresentação do ícone depende do painel. A versão não amplia permissões de reparo.

Para instalar a partir da fonte, confira SHA256SUMS, extraia o arquivo de fonte completa e execute `./dev setup` e `./dev gui` na pasta extraída. O wheel requer Python 3.14 e o extra `gui` para a interface gráfica.
