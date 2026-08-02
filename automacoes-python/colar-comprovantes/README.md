# Colar comprovantes

Automacao financeira para validar pastas de processamento, unir PDFs de guias e comprovantes, criar backup dos arquivos originais e enviar relatorio por e-mail.

## Principais recursos

- Validacao de nomes e arquivos obrigatorios.
- Comparacao entre linhas da planilha e paginas dos PDFs.
- Geracao de PDFs finais por item.
- Backup automatico antes da movimentacao.
- Relatorio HTML por SMTP.

## Configuracao

As credenciais e caminhos devem ser informados por variaveis de ambiente.

```powershell
$env:COMPROVANTES_INPUT_DIR="entrada"
$env:COMPROVANTES_BACKUP_DIR="backup"
$env:COMPROVANTES_OUTPUT_DIR="saida"
$env:SMTP_SERVER="smtp.exemplo.com"
$env:SMTP_USERNAME="automacao@empresa.com.br"
$env:SMTP_PASSWORD="sua-senha"
python colar_comprovantes.py
```

