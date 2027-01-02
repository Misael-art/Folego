# Fôlego 0.2.0b28

Prévia para Linux e KDE de 30 de dezembro de 2026. A nova janela permite
comparar a frequência e o uso da CPU, a temperatura e a alimentação no mesmo
intervalo de tempo. Os dados de diagnóstico permanecem na máquina.

## Acompanhar o host ao vivo

Abra **Opções → Diagnóstico → Gráficos do host** ou **Disco → Saúde do host →
Ver gráficos**. Escolha 15 minutos, uma hora, duas horas ou todo o período
disponível. A janela usa a coleta da Central, normalmente a cada cinco
segundos. **Fixar gráfico** mantém a imagem enquanto o monitor continua
coletando. **Voltar ao vivo** mostra as leituras recentes.

Clique no gráfico ou percorra os pontos com as setas. Os detalhes incluem
bateria, GPU, potência da APU e rotação da ventoinha quando disponíveis. A
tela informa a idade de uma leitura anterior da APU e omite os valores que
não correspondem à amostra selecionada.

## Investigar um incidente

Escolha uma inicialização e abra **Registros críticos e marcadores**. A
janela mostra os cinco minutos anteriores e posteriores à ocorrência. Para
partir de um registro mais antigo, selecione a linha em **Auditoria** e
clique em **Gráficos**. Use **Atualizar** para reler o histórico e buscar
novos incidentes da auditoria.

Os marcadores incluem quedas de frequência, entrada na margem térmica,
mudanças de alimentação, falhas de aplicativos e eventos do sistema. No
Jupiter, o fundo destacado na faixa da CPU indica intervalos em que a
proteção de recuperação registrou a liberação da espera. Outros critérios
de admissão de carga continuam valendo.

O gravador pode antecipar uma amostra ao entrar na margem térmica, no
máximo uma vez por minuto, mantendo as cotas de armazenamento. A janela
consulta até 576 amostras da linha do tempo e 360 registros de auditoria.
Ela informa a cobertura parcial e preserva lacunas. Eventos entre leituras
podem escapar. Os gráficos ajudam a comparar sinais, sem determinar a
causa física de uma queda de frequência ou de um travamento.

## Instalação

Baixe os quatro anexos no mesmo diretório e confira os arquivos com
`sha256sum -c SHA256SUMS`. Para usar o ambiente gerenciado, extraia a
fonte completa, entre na pasta do projeto e execute `./dev setup` e
`./dev gui`. O wheel e o sdist exigem Python 3.14 e o extra `gui` para a
interface. Esta prévia mantém as proteções da b27 e não altera a rotação
da ventoinha, os limites de frequência nem o TDP.
