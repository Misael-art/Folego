# Fôlego 0.2.0b27

Prévia Linux de 30 de dezembro de 2026 para acompanhar e proteger o Steam Deck Jupiter quando a capacidade de processamento cai.

## Diagnóstico

- A detecção funciona desde o primeiro boot observado. Três leituras completas em pelo menos 15 s, com pelo menos sete das oito CPUs em até 450 MHz e ocupação global de pelo menos 10%, confirmam a queda sustentada. A bandeja avisa uma vez por episódio, com intervalo mínimo de cinco minutos. Ociosidade isolada não dispara esse aviso.
- Em **Disco → Saúde do host** e `folego disk health --json`, confira as frequências da CPU e os dados da APU. No Van Gogh com DRM ativo, o leitor aceita o quadro [gpu_metrics v2.4 do Linux 6.18](https://github.com/torvalds/linux/blob/v6.18/drivers/gpu/drm/amd/include/kgd_pp_interface.h#L1359-L1423) preenchido pelo [driver AMD](https://github.com/torvalds/linux/blob/v6.18/drivers/gpu/drm/amd/pm/swsmu/smu11/vangogh_ppt.c#L1736-L1805). O quadro reúne frequências, potência média, temperatura por núcleo e indicadores de limitação. A interface distingue a temperatura ACPI da maior leitura dos núcleos. Os dados da APU podem ter até um intervalo de coleta de diferença em relação à CPU. A idade acompanha a amostra.
- Para o RPM, o leitor separa a [entrada do tacômetro e a indicação de falha](https://docs.kernel.org/hwmon/sysfs-interface.html) dos controles de rotação. A ausência de driver ou de um sensor reconhecido é explicitada. Zero RPM exige uma leitura válida. Uma ventoinha externa não representa a interna do Jupiter.

## Trabalho participante

`session capacity` e `session run` com estimativas verificam a frequência antes e depois da medição. O piso em sete ou oito CPUs adia a carga inclusive em uma consulta avulsa. Temperatura e frequência são revalidadas imediatamente antes da liberação do processo. As faixas preventivas começam em 80 °C, com adiamento a partir de 85 °C. Um limite inferior do próprio sensor prevalece.

Após a restrição, a GUI e a CLI acumulam pelo menos três leituras completas e estáveis em 40 s ou mais, abaixo de 80 °C, com pelo menos duas CPUs a 1 GHz ou mais. Lacunas acima de 35 s, medições inválidas ou nova queda interrompem a sequência. Em 90 °C ou a 10 °C do limite passivo, o que ocorrer primeiro, continua valendo também a espera de quatro minutos após o pico. O comando `session checkpoint` preserva sua exigência adicional de duas leituras favoráveis entre lotes. Aplicações externas ao protocolo continuam sob responsabilidade de seus usuários.

## Histórico durante a saturação

O histórico principal mantém os tetos de 4 MiB por boot, 32 MiB e 64 arquivos. A janela de emergência continua com até seis amostras por boot nos dois últimos boots afetados. A gravação adicional é feita em grupos de seis leituras, em até 96 páginas privadas de 64 KiB cada. A cada volta, o Fôlego valida a identidade, a sequência, o conteúdo e o resumo SHA-256 da página antes de reutilizá-la. Uma página inválida é preservada. Os arquivos principais e os dossiês de incidentes ficam fora da rotação.

Use `folego disk timeline --samples 576 --json` para consultar até 576 amostras. A 15 s por leitura, isso representa aproximadamente 2h24. A consulta continua marcada como parcial quando usa a contingência. Para investigar um boot específico, acrescente `--boot-id` com o identificador correspondente. `disk timeline-archive` continua exigindo revisão manual.

## Instalação e limites

Confira os pacotes com `sha256sum -c SHA256SUMS`. A fonte completa inclui o wrapper e o lockfile. Após extrair a fonte, use `./dev setup` e `./dev gui`. Os pacotes Python exigem Python 3.14 e o extra `gui` para a interface.

As faixas são preventivas e específicas do Jupiter. O Fôlego não controla a ventoinha, os clocks, o TDP ou o driver. A causa física da redução e dos travamentos segue em investigação. Esta prévia não certifica estabilidade por duas horas nem recuperação física do equipamento. A [passagem do projeto](HANDOFF.md) registra os testes e pendências.
