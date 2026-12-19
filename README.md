# Desafio de Engenharia de Testes — RotaCerta API (v1.3)

Este repositório contém a entrega completa do desafio técnico de Engenharia de Testes para a **RotaCerta API (v1.3)**, incluindo análise de especificação, plano de testes, casos de teste rastreáveis, suíte automatizada em `pytest`, relatório de defeitos reproduzidos, revisão de testes gerados por IA, pipeline de CI e relatório final.

---

## Pré-requisitos

* **Python 3.12** instalado e acessível no terminal

---

## Como configurar o ambiente e executar os testes

### Windows (PowerShell)

```powershell
# 1. Criar o ambiente virtual
python -m venv .venv

# 2. Ativar o ambiente virtual
.\.venv\Scripts\Activate.ps1

# 3. Atualizar o pip e instalar as dependências
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Executar a suíte principal com relatório de cobertura
pytest -v --cov=app --cov-report=term-missing
```

> **Dica (Windows):** caso o PowerShell bloqueie a ativação do ambiente virtual, execute uma única vez:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

---

### Linux / macOS (Bash / Zsh)

```bash
# 1. Criar o ambiente virtual
python3 -m venv .venv

# 2. Ativar o ambiente virtual
source .venv/bin/activate

# 3. Atualizar o pip e instalar as dependências
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Executar a suíte principal com relatório de cobertura
pytest -v --cov=app --cov-report=term-missing
```

---

## Comandos úteis

### Rodar a suíte de revisão de IA (T6)
*(Mantida intacta em `revisao_ia/` apenas para fins de análise crítica)*

```bash
pytest revisao_ia -v
```

### Subir a API localmente (exploração via Swagger UI)

```bash
uvicorn app.main:app --reload
```

Depois de subir o servidor, acesse no navegador:
* **Swagger UI (interativo):** `http://127.0.0.1:8000/docs`
* **Health check:** `http://127.0.0.1:8000/health`

Para encerrar o servidor, pressione **`Ctrl + C`** no terminal.

---

## Status atual da suíte

* **Resultado:** **`164 passed, 42 xfailed`** (0 falhas inesperadas, 0 erros)
* **Configuração:** `xfail_strict = true` no `pytest.ini`
* Os testes marcados com `@pytest.mark.xfail` reproduzem os **17 defeitos** documentados em `entrega/04_defeitos.md` (`DEF-01` a `DEF-17`). Quando um defeito for corrigido no código da API, o `pytest` acusará `XPASS`, sinalizando que o marcador já pode ser removido para tornar o teste uma regressão permanente.

---

## Integração Contínua (CI)

O workflow do GitHub Actions em `.github/workflows/testes.yml` é disparado automaticamente a cada `push` ou `pull request` nas branches `main` ou `master`. Ele configura o Python 3.12 em `ubuntu-latest`, instala as dependências e executa:

```bash
pytest -v --cov=app --cov-report=term-missing
```

---

## Estrutura da entrega

| Arquivo / Pasta | Descrição | Tarefa |
|---|---|---|
| `entrega/01_analise_especificacao.md` | Análise de ambiguidades, lacunas e premissas da especificação | **T1** |
| `entrega/02_plano_de_testes.md` | Plano e estratégia de testes, riscos e critérios de entrada/saída | **T2** |
| `entrega/03_casos_de_teste.md` | Casos de teste e matriz de rastreabilidade (`RF01`–`RF06`, `RN01`–`RN11`) | **T3** |
| `tests/test_rotacerta.py` | Suíte automatizada parametrizada em `pytest` | **T4** |
| `entrega/04_defeitos.md` | Relatório detalhado dos 17 defeitos reproduzidos (`DEF-01` a `DEF-17`) | **T5** |
| `entrega/05_revisao_testes_ia.md` | Revisão técnica de `revisao_ia/test_gerado_por_ia.py` | **T6** |
| `.github/workflows/testes.yml` | Pipeline de CI no GitHub Actions | **T7** |
| `entrega/06_relatorio_final.md` | Relatório executivo final e recomendação (`NO-GO`) | **T8** |
| `entrega/07_uso_de_ia.md` | Declaração de uso de Inteligência Artificial | **T8** |

---

## Regras respeitadas

* O código-fonte em `app/` **não foi alterado**.
* O arquivo `revisao_ia/test_gerado_por_ia.py` **não foi alterado**.
* Todos os dados de teste são **fictícios**.
* Todo defeito reportado em `entrega/04_defeitos.md` foi **efetivamente reproduzido**.