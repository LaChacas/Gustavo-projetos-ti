# Medicao de placas

Automacao com SeleniumBase que le uma planilha, pesquisa placas em um sistema web, adiciona despesas em lote e atualiza o status de cada linha no Excel.

## Principais recursos

- Selecao de planilha por janela do sistema.
- Login automatizado por variaveis de ambiente.
- Processamento em lotes de 50 placas.
- Marcacao de sucesso ou nao encontrado na propria planilha.
- Esperas e tentativas para telas web lentas.

## Configuracao

```powershell
$env:MEDICAO_URL_LOGIN="https://sistema.exemplo.com/login.aspx"
$env:MEDICAO_URL_MEDICAO="https://sistema.exemplo.com/wbpMedicaoServicoPendente.aspx"
$env:MEDICAO_USERNAME="usuario"
$env:MEDICAO_PASSWORD="senha"
$env:MEDICAO_CLIENTE_NOME="CLIENTE EXEMPLO"
python medicao_placas.py
```

