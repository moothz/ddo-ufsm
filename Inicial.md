Desenvolvimento de novo software

Analise as colocações abaixo e gere um PROJECT.md que descreve, em detalhes, todos os detalhes técnicos e necessários par a implementação, bem como uma TODOLIST compreensiva para um modelo de linguagem seguir a implementação no futuro.
Antes de gerar, você deve ser criterioso com dúvidas e me perguntar para deixar o mais completo possível. Você pode sugerir funções já existentes em programas renomados (state of the art)

Título: Diário de Obras PROINFRA UFSM

Objetivo principal:
Empresas que fazem obras dentro da UFSM devem ser fiscalizadas pelos Engenheiros da PROINFRA

# Atores e funções

## PROINFRA
Usuário administrador, criado ao dar deploy ou com script que recria o mesmo

Função principal é cadastrar Engenheiros, Empresas e Obras
Vincula Empresas e Engenheiros às obras, ambos tem login e senha no sistema.
Engenheiros podem ver todas as obras, mas só podem fazer edições nas que estão vinculados
Empresas só podem ver as obras as quais estão vinculadas
australian

## Empresa
- Publica relatos do andamento da obra (diariamente, ideal)
- Publica "Medições". Uma medição diz quantas unidades de cada item do orçamento foi utilizada/executada na medição atual
- Cadastra colaboradores (nome e cargo)

## Engenheiro
- Visualiza e marca como "Visto" os diários, podendo fazer comentários nos mesmos
- Visualiza e marca como "Aceito" as medições. A medição só é considerada válida, fixa, após um engenheiro aprovar. O engenheiro pode "Retornar" a medição para que a empresa corrija os valores (eles podem corrigir a qualquer momento, mas a ação "Retornar" coloca uma flag no painel da empresa para notificá-la da necessidade). Medições "Aceitas" não podem ser mais modificadas, apenas se o engenheiro "Reabrir" a mesma
- Publica vistorias

# Classes

## Empresa

## Engenheiro

## Obra
N° Contrato (string)
N° processo (string)
Objeto Contratato
Construtora
CNPJ
Endereço
Área total (float, em m²)
Fiscal

## Diário
Representa a publicação de um item no diário
- Descrição texto
- Anexos: Fotos, Vídeos, Áudios
- Funcionários vinculados (opcional), checkboxes de funcionários

## Orçamento
Vinculado a uma obra
Será gerado inicialmente a partir da importação de um arquivo excel
Orcamento_exemplo.xlsx

Formato do arquivo:
Linha 4 e 5: Cabeçalho da tabela
Possui itens com subitens como 1, 1.1, 1.2, 2, 2.1. O item mostra o total dos seus subitens

O orçamento define a unidade de cada item, a quantidade contratada, o valor unitário
Separadamente, valores com BDI e totais para o valor separado da mão de obra (MO) e materiais (MAT.)

## Cronograma
Vinculado a uma obra
Será importado assim como o orçamento:
Cronograma_exemplo.xlsx

## Medição
A medição representa uma utilização de um ou mais itens do orçamento inicial
A empresa cadastra uma medição, um engenheiro verifica e aprova ou retorna para ajuste
A medição vai indicar quais itens foram utilizados e quantidade unitária (pode ser float). Já faz o cálculo do valor e mostra pro usuário.
As medições são incrementais, a cada medição, na exibição dos orçamentos é mostrada por ordem e quanto resta do total

## Vistoria
Descrição
Clima (opções como Seco, Ensolarado, Nublado - pode marcar vários)
Fotos

## Obra
ID (algo como 079/2025)
Nome
Descrição
Orçamento
Cronograma
Engenheiros e Empresas vinculados