# Contribuindo com o Sistema Diário de Obras (DDO)

Agradecemos o interesse em contribuir com o projeto! Este guia define o fluxo padrão para reportar problemas, sugerir melhorias e enviar código.

## Fluxo de contribuição (Fork + Pull Request)

A branch `main` é protegida contra `push` direto. Toda alteração deve passar por **Pull Request**:

1. **Abra uma Issue** antes de iniciar grandes alterações para alinharmos escopo e arquitetura.
2. **Faça um Fork** do repositório para sua conta ou organização.
3. **Crie uma branch** a partir da `main`:
   ```bash
   git checkout -b feat/minha-melhoria
   ```
4. **Implemente e teste** suas alterações localmente:
   ```bash
   make test
   ./check.sh
   ```
5. **Faça commits claros** no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/) em português (`pt-BR`):
   - `feat(diarios): adicionar filtro por periodo`
   - `fix(medicoes): corrigir calculo de saldo acumulado`
   - `docs(readme): atualizar instrucoes de deploy`
6. **Abra um Pull Request** para a `main` preenchendo o template de PR.

## Diretrizes técnicas

Antes de modificar o código, consulte:
- [`AGENTS.md`](./AGENTS.md) — convenções de backend, frontend, segurança e fluxo de build;
- [`PROJECT.md`](./PROJECT.md) — especificação técnica de modelos, API e permissões.

Regras essenciais:
- Nunca commitar `.env`, credenciais, dumps de banco ou dados reais de obras/pessoas.
- Valores monetários sempre em `DecimalField` (nunca `FloatField`).
- Respeitar estritamente o isolamento entre perfis (`PROINFRA`, `Engenheiro`, `Empresa`, `Público`).
- Manter compatibilidade multi-instituição (sem hardcodar identidade visual ou dados específicos de uma única instituição).

## Licença das contribuições

Ao enviar um Pull Request, você concorda que sua contribuição será licenciada sob a mesma licença do projeto ([Apache License 2.0](./LICENSE)), preservando os créditos institucionais descritos em [`NOTICE`](./NOTICE).
