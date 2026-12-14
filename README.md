# Calendário de Migrações — Grupo Trigo

Site **independente** (Streamlit) que mostra as migrações de unidades em um calendário mensal, com edição de data e status protegida por senha. Usa a mesma planilha base do Dashboard Pre-Op (aba `Geral`), **somente leitura**, e não altera o dashboard existente.

## Como funciona

- **Quais linhas entram:** coluna L (`Tipo`) começando com *MIGRAÇÃO*. Coluna A (`Status`) pode ser `PREVISTO` ou `REALIZADO`. (A planilha não tem coluna AB; a regra usa A e L.)
- **Cores:** amarelo = data prevista, pendente de confirmação · verde-claro = data confirmada · verde-escuro = migração concluída.
- **Concluída:** vem do Status `REALIZADO` da planilha (nunca só pela data). Usa a *Data Realizada* (ou a Data Prevista, se faltar) e não é editável.
- **Status inicial:** toda unidade `PREVISTO` começa como *Pendente de confirmação* até alguém confirmar no site.
- **Edições:** gravadas em banco próprio (SQLite por padrão), separado da planilha, com histórico. Sobrevivem à releitura da planilha (a cada 1 h ou pelo botão *Atualizar planilha agora*). Se a data da planilha mudar depois de uma edição, a edição é mantida e aparece um aviso de conflito; *Voltar para a planilha* remove a edição.
- **Sem duplicidade:** chave = marca + unidade normalizadas.

## Rodar localmente

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # defina EDIT_PASSWORD
streamlit run app.py
```

Sem SharePoint acessível, o app usa o arquivo local (`dados/PROJETOS PREOP 2026 - DASH.xlsx` ou o caminho informado na barra lateral).

## Configuração (variáveis de ambiente ou `secrets.toml`)

| Chave | Descrição |
|---|---|
| `EDIT_PASSWORD` | Senha única de edição. Sem ela, o site fica somente leitura. |
| `DATABASE_URL` | Banco das edições. Padrão `sqlite:///dados/calendario.db`; PostgreSQL: `postgresql+psycopg2://...` (instale `psycopg2-binary`). |
| `PLANILHA_URL` / `PLANILHA_LOCAL` | Link do SharePoint / caminho do arquivo local. |

## Publicar no GitHub

```bash
git init && git add . && git commit -m "Calendário de Migrações"
git branch -M main
git remote add origin https://github.com/<org>/calendario-migracoes.git
git push -u origin main
```

`secrets.toml`, bancos `.db` e planilhas `.xlsx` estão no `.gitignore`.

**Persistência em hospedagem:** em serviços com disco efêmero (ex.: Streamlit Community Cloud) o SQLite é apagado a cada reinício. Use disco persistente ou um PostgreSQL via `DATABASE_URL`.

## Testes

```bash
pip install pytest && pytest tests
```

Requer Streamlit ≥ 1.40.

