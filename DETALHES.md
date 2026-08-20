# 📖 DETALHES DO SISTEMA — DDO UFSM

> Este documento registra detalhes operacionais, fórmulas de cálculo, regras de negócio e explicações aprofundadas sobre o funcionamento do Sistema Diário de Obras (DDO) da PROINFRA / UFSM.
> Novos tópicos e esclarecimentos técnicos devem ser adicionados neste arquivo conforme o sistema evolui.

---

## 📑 Índice
1. [Cálculo de Indicadores e KPIs](#1-cálculo-de-indicadores-e-kpis)
   - [Progresso Executado (Avanço Físico-Financeiro)](#progresso-executado-avanço-físico-financeiro)

---

## 1. Cálculo de Indicadores e KPIs

### Progresso Executado (Avanço Físico-Financeiro)

O indicador de **Progresso Executado (%)** representa a porcentagem da obra que já foi efetivamente realizada, medida e homologada pela fiscalização da UFSM.

#### 📐 Fórmula de Cálculo
$$\text{Progresso Executado (\%)} = \left( \frac{\sum \text{Valor Total das Medições Aprovadas}}{\text{Valor Total do Contrato / Orçamento}} \right) \times 100$$

---

#### 🔍 Regras e Componentes do Cálculo

1. **Filtro de Status das Medições (Numerador):**
   - Apenas medições com **`status = 'aprovada'`** são contabilizadas no cálculo.
   - Medições nos status `rascunho`, `submetida` ou `retornada` **não** afetam o percentual de avanço físico-financeiro nem o saldo executado.

2. **Valor Acumulado de cada Medição:**
   - O valor total de cada medição é computado somando os itens medidos:
     $$\text{Valor da Medição} = \sum (\text{Quantidade Medida do Subitem} \times \text{Valor Unitário Reajustado})$$
   - Valores unitários respeitam a data-base e o percentual de reajuste contratual dinamicamente quando aplicável.

3. **Valor Total de Referência (Denominador):**
   - Utiliza o `valor_contrato` cadastrado na Obra.
   - Caso a obra possua orçamento detalhado importado (ex: OrcaFascio), utiliza-se o valor total calculado a partir da soma dos subitens (itens folha) com reajustes aplicados.

---

#### 📍 Onde este KPI é exibido no sistema

* **Painel Público (`/obras` e `/obras/:id`):** Cards e barras de progresso que permitem à comunidade acadêmica e externa acompanhar a evolução de cada obra no campus.
* **Painel PROINFRA / Admin (`/admin/dashboard`):** Coluna *Execução Físico-Financeira* na listagem e visão macro das obras gerenciadas.
* **Painel do Engenheiro e da Empresa (`/engenheiro/minhas-obras` e `/empresa/minhas-obras`):** Indicador visual de progresso nos cards das obras vinculadas.
* **Curva S / Cronograma Físico-Financeiro (`/obras/:id/cronograma`):** Comparativo visual e percentual entre a linha do *Previsto* no cronograma e a curva do *Real Executado* medido.
* **Relatórios e PDFs de Medição:** Resumos executivos e prestação de contas emitidos via WeasyPrint.

---
