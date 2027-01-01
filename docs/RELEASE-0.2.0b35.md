# Fôlego 0.2.0b35

Prévia para Linux e KDE. Melhora a investigação de travamentos e das quedas
para 400 MHz no Steam Deck LCD (Jupiter). Mantém os critérios de alerta da
[ventoinha na b33](RELEASE-0.2.0b33.md).

A b34 foi usada na validação local. A b35 corrige a recuperação quando a
janela do Fôlego só volta a abrir depois de mais de uma hora no boot novo.
É possível recuperar o trecho anterior enquanto as páginas ainda existirem.

## Depois de um travamento

1. Em **Disco → Saúde do host**, confira a última leitura e os sinais do
   kernel. O Fôlego reconhece mensagens de pânico, bloqueio, falta de memória,
   temperatura, hardware, armazenamento e GPU. Uma mensagem crítica do kernel
   pode ser preservada por categoria e horário mesmo se faltarem amostras.
2. Abra **Ver gráficos**, escolha a inicialização anterior e selecione
   **15 minutos**. Quando ainda há dados, uma cópia independente preserva
   o trecho anterior à última amostra. Cada uma das 16 cópias pode ter até
   181 leituras e 512 KiB. As cópias curtas continuam disponíveis. O Fôlego
   indica lacunas e preserva o que já existe quando atinge o limite.
   Se não conseguir ampliar a janela, informa que só tem a cópia curta.
3. Em **Sistema, KWin e GPU**, compare o tempo das leituras básicas do Linux,
   da resposta do compositor e do acesso aos sensores gráficos. As leituras
   têm ritmos diferentes. A ausência de pontos pode indicar que a consulta
   estava indisponível ou que o registro parou.
4. **Comparar kernels** consulta até oito sessões anteriores do journal ao
   clicar. Separa os pedidos de encerramento das sessões sem registro final.
   A consulta exclui o boot atual e informa quando falta a versão do kernel.

Para consultar o mesmo histórico pelo terminal, substitua `UUID` pelo
identificador do boot no formato com hífens.

```bash
folego disk health --json
folego disk timeline --boot-id UUID --samples 181 --json
folego disk kernels --json
folego disk crash-evidence status
```

O último comando informa se o pstore EFI está permitido e se há registros
legíveis no kernel e no arquivo do systemd. Esses registros podem vir de
outra sessão. A consulta não habilita o pstore nem altera o GRUB.

## Custo de observação

- O resumo `cpu_floor` cruza leituras válidas da mesma inicialização com o
  sinal da ventoinha, a temperatura e a potência medida da APU. Uma mudança
  simultânea pode preservar até duas amostras extras dos sensores por dois
  minutos, sem outro temporizador, varredura de processos ou consulta à GPU.
- A janela reaproveita os registros validados de sessões em aberto enquanto
  o arquivo permanece estável. O boot e os processos voltam a ser conferidos
  em cada leitura. As ações continuam consultando as proteções no ato.
- O inventário reduz alocações por processo. A janela curta do histórico
  cheio grava JSON compacto em uma única serialização e mantém a sincronização
  em disco. O monitor de entrada consulta dispositivos no KWin com `busctl`
  quando disponível e exige uma resposta completa e tipada.
- Para recuperar o trecho anterior no primeiro diagnóstico, a busca pode
  percorrer as 96 páginas rotativas de até 64 KiB. Ela para ao cobrir o
  intervalo do boot correto e não se repete se já houver cópia válida.

## Limites

O resumo conta leituras. A coleta por evento muda o espaçamento entre elas,
portanto a proporção de pontos não mede o tempo em 400 MHz. Um travamento
total pode interromper a gravação antes de deixar evidência. O histórico
ajuda a investigar o problema sem atribuir uma causa à coincidência dos sinais.
Esta atualização preserva kernel, driver, limites de potência e controle
da ventoinha. Não há teste de estresse nem simulação de travamento no Deck.

## Instalação

Reúna os quatro anexos da prévia em um diretório e confira-os com
`sha256sum -c SHA256SUMS`. Para usar a fonte completa, extraia o arquivo
`Folego-0.2.0b35-source.tar.gz` e execute `./dev setup` e `./dev gui` na pasta
extraída. O wheel e o sdist exigem Python 3.14 e o extra `gui` para a interface.
