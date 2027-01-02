# Fôlego 0.2.0b24 para Linux

Clique com o botão direito no ícone do Fôlego na bandeja do sistema.

- **Copiar** e **Colar** enviam os atalhos de edição ao aplicativo em foco.
- **Teclado** abre o teclado virtual. **Reparo** leva à tela de Acessibilidade para escolher e revisar a ação.
- **Prompts** reúne 16 modelos por categoria. Escolher um modelo copia o texto.
- **Custom** separa textos e macros e permite editar ou atualizar a biblioteca. Selecionar uma macro executa o atalho salvo.

Escolha **Somente bandeja** para recolher as janelas. Clique no ícone para voltar. Em Opções, é possível salvar o modo de abertura. A área vazia sob os atalhos da mini horizontal agora é transparente.

## Validação

**Limitação conhecida** — O ensaio de duas horas da b24 foi reprovado em um dos 27 critérios. Houve um pico de atraso do loop gráfico de 602,2 ms nos primeiros 11 segundos, acima do limite de 500 ms. O percentil 99 ficou em até 5 ms. Em Qt offscreen com coletor sintético, os 120 trabalhos e os 20 cancelamentos terminaram, com 80 intenções e 80 resultados verificados. Essa medição não certifica a latência do compositor.

A versão passou em 91 testes focados no checkout. O pacote instalado foi verificado no KDE. No Plasma Wayland, os comandos de edição chegaram a um campo descartável com memória própria e o teclado virtual preservou o foco. Em uma instância isolada, a abertura direta pela bandeja, os modelos, o texto Custom de exemplo e a tela de reparo foram conferidos sem executar reparos ou macros pessoais. O teste de abertura usou monitor ativo. O ajuste de transparência foi verificado em temas claro e escuro.

## Instalação

Com os quatro arquivos na mesma pasta, confira a integridade com `sha256sum -c SHA256SUMS`. O arquivo de fonte completa inclui o wrapper e o lockfile. Após a extração, use `./dev setup` e `./dev gui` na raiz. O wheel e o sdist exigem Python 3.14 e o extra `gui` para a interface.
