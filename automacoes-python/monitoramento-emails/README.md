# Monitoramento de e-mails

Automacao em Python que conecta em contas IMAP, coleta cabecalhos de e-mails, agrupa conversas por assunto/referencias e gera planilhas Excel para acompanhamento de pendencias.

## Principais recursos

- Leitura de multiplas pastas IMAP com processamento em paralelo.
- Agrupamento de threads por assunto, Message-ID e References.
- Calculo de tempo pendente e tempo de resposta.
- Exportacao para Excel com abas por conta, filtros, congelamento de cabecalho e formatacao.

## Configuracao

Crie um arquivo baseado em `accounts.example.json` e informe o caminho pela variavel `EMAIL_ACCOUNTS_FILE`.

```powershell
$env:EMAIL_ACCOUNTS_FILE="accounts.local.json"
$env:EMAIL_OUTPUT_DIR="outputs"
python robo_email_seminovos_localiza.py --dias 30
```

