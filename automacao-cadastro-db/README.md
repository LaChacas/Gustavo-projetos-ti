# Automacao Cadastro DB

Recorte do banco de dados da automacao de cadastro, mantido como schema publico sem `.env`, chaves de Supabase ou dados reais.

## Conteudo

- `migrations/001_schema.sql`: tabelas `clientes` e `servicos`, campos de pendencias, historico em JSONB e trigger de `updated_at`.

## Observacao

As politicas originais estao abertas porque o projeto local usava acesso amplo durante desenvolvimento. Para producao, o ideal e trocar por regras baseadas em autenticacao e perfis de usuario.

