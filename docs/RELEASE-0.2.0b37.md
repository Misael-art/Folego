# Fôlego 0.2.0b37

O Fôlego para Linux e KDE agora abre na **Bandeja do sistema** por padrão.
Clique no ícone principal para abrir a Central. Para recolher as janelas,
use o novo botão **Bandeja do sistema** logo abaixo de **Barra de tarefas**.
A coleta continua em segundo plano.

Em **Opções → Sessão → Modo de abertura**, escolha como iniciar da próxima
vez. A atualização preserva a escolha salva. Se a bandeja não estiver
disponível, a Central aparece para você continuar com acesso ao Fôlego.

## Como ativar os indicadores

Temperatura ACPI, frequência da CPU, uso de RAM e carga da bateria têm
ícones numéricos e alarmes independentes. Os quatro começam desligados.
O ícone principal continua mostrando a folga geral do computador.

1. Abra **Opções → Aparência → Indicadores da bandeja** ou clique com o
   botão direito no ícone do Fôlego e escolha **Configurar indicadores…**.
2. Marque **Mostrar** nas linhas desejadas. A escolha vale imediatamente e
   fica salva. Se um ícone ficar oculto, confira a área de itens ocultos
   do Plasma. Passe o ponteiro sobre o número para ler o estado ou clique
   para abrir a Central.
3. Para ouvir alertas, habilite **Avisos sonoros** e marque **Alarme** nas
   linhas desejadas. Use **Testar alarme** para conferir o som. Desmarcar
   **Mostrar** também desarma o alarme daquela leitura.

![Indicadores da bandeja com dados de demonstração](assets/indicadores-bandeja.png)

## Como interpretar as cores

Verde indica condição normal, âmbar pede atenção e vermelho com exclamação
indica uma condição crítica. Cinza significa que faltam dados para classificar
a leitura. Um traço substitui valores ausentes, antigos ou com coleta pausada.

| Indicador | Quando fica vermelho |
| --- | --- |
| ACPI em °C | A margem térmica fica insuficiente. Com limite passivo de 100 °C no Jupiter, o alerta começa em 90 °C. |
| CPU em GHz ou MHz | O Fôlego detecta uma queda sustentada de frequência sob carga. No Jupiter, usa a segunda maior frequência entre as oito CPUs lógicas. |
| RAM em uso | A memória disponível fica abaixo do limite crítico da Central, de 10% por padrão. |
| Bateria em % | Durante a descarga, a carga chega a 10% ou menos, ou a tensão atinge o nível crítico. |

O alarme exige duas leituras vermelhas consecutivas. Toca uma vez por
episódio, com pelo menos um minuto entre avisos dos indicadores. Duas
leituras válidas fora do vermelho permitem um novo episódio. O Fôlego
respeita o volume, o mudo e o Modo Auditor.

## Desempenho e instalação

Os indicadores reutilizam as amostras da Central, inclusive com a janela
oculta. O Fôlego só redesenha os números quando a apresentação muda.
Esta versão mantém a coleta e o diagnóstico de travamentos da
[prévia b35](RELEASE-0.2.0b35.md). A atualização não exige troca de kernel,
alteração do GRUB ou reinicialização do computador.

Reúna os quatro anexos da prévia em uma pasta e execute
`sha256sum -c SHA256SUMS`. Para usar a fonte completa, extraia
`Folego-0.2.0b37-source.tar.gz` e execute `./dev setup` e `./dev gui`
na pasta extraída. O wheel e o sdist exigem Python 3.14 e o extra `gui`
para a interface.
