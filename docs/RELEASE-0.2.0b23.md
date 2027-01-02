# Fôlego 0.2.0b23 para Linux

O espaço vazio sob a mini horizontal fica transparente ao abrir os atalhos.
Os botões mantêm o fundo do tema para facilitar a leitura.

Escolha **Somente bandeja** no menu da Central, do widget ou da bandeja para
recolher as janelas e manter o monitoramento. Clique no ícone para voltar.
Em **Opções**, selecione esse modo para iniciar assim. Se a bandeja estiver
indisponível na seleção, a Central fica acessível. O Plasma pode agrupar o
ícone entre os itens ocultos.

Prévia para testes. No ensaio de duas horas da b22, o atraso máximo do loop
gráfico chegou a 596 ms, acima do limite de 500 ms. Esta prévia não certifica
a resolução do pico nem a retomada física após repouso.

O arquivo de fontes completo inclui o wrapper e o lockfile. Verifique os arquivos
com `sha256sum -c SHA256SUMS`. O wheel e o sdist requerem Python 3.14 e a
dependência opcional de interface para a GUI.
