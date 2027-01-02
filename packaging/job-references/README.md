# Verificação opcional de referências no Linux

O monitor e a CLI continuam com o UID da sessão. Quando a leitura local de
consumidores falha por permissão, a coleta pode consultar um verificador
separado. Uma leitura parcial ou um erro de protocolo protege o lote. Sem
instalação administrativa, o histórico encerrado sai da contagem de vagas
e a exclusão física com processo inacessível permanece bloqueada.

O serviço é ativado pelo socket de sistema com modo 0600 para o usuário
que preparou o pacote. A cada conexão o systemd cria um processo com usuário
dinâmico e até quatro segundos de vida. As capacidades Linux
`CAP_SYS_PTRACE` e `CAP_DAC_READ_SEARCH` são amplas e exigem revisão
administrativa. São limitadas à unidade do verificador. Não aplique
capacidades ao Python nem relaxe Yama. O filtro de chamadas exclui depuração,
montagens e abertura de sockets. O programa percorre somente /proc para
o UID do cliente, compara sessões, o marcador FOLEGO_RUN_ID, diretórios
de trabalho, mapas e descritores. Não executa comandos nem recebe caminhos.
Só devolve um byte de ocupação por ID consultado. A decisão de remover
continua no Fôlego após duas verificações. O recurso exige systemd como PID 1.

## Instalação após revisão

Na raiz do repositório, prepare com o launcher do projeto e um destino
privado novo em disco. O build local não pede privilégios e testa o
leitor em uma árvore sintética. Confira fontes, unidades, executável e
SHA256SUMS antes de autorizar. No terminal da sessão gráfica do usuário,
execute a segunda linha apenas após aprovação administrativa.

```bash
bash packaging/job-references/build.sh "$PWD/.scratch/references-build"
bash packaging/job-references/authorize.sh "$PWD/.scratch/references-build"
```

A autorização usa o diálogo do Polkit. O instalador recusa substituir
uma instalação anterior. Confira `systemctl is-active folego-job-references.socket`
e o campo `cleanup` de `jobs status --root CAMINHO --json` após a rodada
do monitor. Com erro de ativação, confira os destinos antes de repetir.
A cópia administrativa em /var/tmp é identificada na instalação.

Para suspender o verificador, o administrador pode executar
`systemctl disable --now folego-job-references.socket`. Aguarde as instâncias
terminarem. Para remover, confira os hashes da instalação e retire somente
os três arquivos próprios em /usr/local/libexec/folego-job-references,
/etc/systemd/system/folego-job-references.socket e
/etc/systemd/system/folego-job-references@.service. Recarregue o systemd
com `systemctl daemon-reload`. Preserve o diário e os temporários do usuário.
