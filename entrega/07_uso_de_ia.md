# Declaração de Uso de Inteligência Artificial

Em conformidade com as regras do desafio técnico **RotaCerta API (v1.3)**, este documento registra de forma transparente como ferramentas de Inteligência Artificial foram utilizadas ao longo do trabalho.

## 1. Ferramentas Utilizadas

* **Gemini Plus** e **Claude Sonnet 5.5** — utilizados como assistentes para apoio em revisão de requisitos, estruturação de documentação técnica, geração inicial de código de testes `pytest` e configuração de pipeline CI.

## 2. Onde e Como a IA Foi Utilizada

| Entrega | Uso da IA | Verificação / Validação Humana | 
| ----- | ----- | ----- | 
| **T1** (`01_analise_especificacao.md`) | Apoio na organização das ambiguidades, lacunas e premissas da especificação. | Todas as referências a `RF01`–`RF06` e `RN01`–`RN11` foram conferidas manualmente contra `docs/ESPECIFICACAO.md`. | 
| **T2** (`02_plano_de_testes.md`) | Estruturação das seções do plano de testes, riscos e técnicas. | Escopo, prioridades e critérios de entrada/saída revisados para caber na janela de 10 horas. | 
| **T3** (`03_casos_de_teste.md`) | Formatação das tabelas de casos de teste e matriz de rastreabilidade. | Valores financeiros e limites conferidos manualmente e alinhados aos testes executados. | 
| **T4** (`tests/test_rotacerta.py`) | Geração e ampliação da suíte parametrizada em `pytest` com `@pytest.mark.xfail`. | **Validação real via `pytest -v`** (`164 passed, 42 xfailed`). Um caso inicial de arredondamento (`DEF-06`) deu `XPASS` por ponto flutuante e foi corrigido para casos que realmente divergem (`VUC 1007.5`, `1012.5`, `1013.5`). | 
| **T5** (`04_defeitos.md`) | Organização e formatação dos relatórios `DEF-01` a `DEF-17`. | **Todos os 17 defeitos foram reproduzidos na prática** via `pytest` e alguns também verificados manualmente no Swagger UI (`/docs`). | 
| **T6** (`05_revisao_testes_ia.md`) | Apoio na redação da revisão técnica de `revisao_ia/test_gerado_por_ia.py`. | Análise de oráculo, isolamento, determinismo e asserções conferida linha a linha; `revisao_ia/` não foi alterado. | 
| **T7** (`testes.yml` e `README.md`) | Geração do workflow do GitHub Actions e instruções de execução. | Validado com a estrutura do repositório e Python 3.12. | 
| **T8** (`06_relatorio_final.md` e `07_uso_de_ia.md`) | Estruturação do relatório executivo e desta declaração. | Números (`164 passed, 42 xfailed`, 17 defeitos) conferidos com a saída real do terminal. | 

## 3. Garantias e Decisões Humanas

* Nenhum arquivo dentro de `app/` ou `revisao_ia/` foi alterado.
* Nenhum defeito foi reportado sem antes ser reproduzido contra a aplicação real.
* Os resultados esperados dos testes foram derivados da especificação (`docs/ESPECIFICACAO.md`), nunca copiados cegamente da saída da API.