# Brasil · Banco Central do Brasil e Conselho Monetário Nacional

Regulação bancária e prudencial, crédito, câmbio, Pix, arranjos de pagamento e Sistema Financeiro Nacional. Inclui resoluções BCB e CMN, instruções normativas, circulares, cartas circulares, atos conjuntos e séries históricas. Comunicados, avisos e atos de efeitos concretos também aparecem no catálogo. Identifique o emissor e a natureza de cada documento antes de citá-lo.

## Onde pesquisar

O [acervo em Markdown](https://github.com/BrunooMoniz/normas-bcb/tree/02053d97538dbd3bcf8ff79ace065a31e9aef009) organiza um arquivo por ato, espécie e ano. O [relatório de cobertura da edição inicial](https://github.com/BrunooMoniz/normas-bcb/tree/02053d97538dbd3bcf8ff79ace065a31e9aef009/COBERTURA.md) descreve as séries. A edição de partida informa **61.139 registros**. A contagem é do compilador.

Consulte os textos em `acervo/`. A carga em lote usa a revisão em `fontes.json`. Para pesquisar no computador, execute `git grep -in pagamento -- acervo/` após clonar este repositório. A versão integral da edição inicial também está disponível no link acima.

## Vigência e atualização

Confira o texto original ou consolidado, os anexos, o dispositivo alterador ou revogador e sua data de efeitos na [consulta oficial](https://www.bcb.gov.br/estabilidadefinanceira/buscanormas). O marcador de revogação e o texto convertido do acervo auxiliar exigem conferência para a data do fato pesquisado. O histórico Git permite recuperar a edição consultada.

A atualização diária no Codex consulta a fonte oficial e o DOU, confere alterações na compilação de [Bruno Moniz](https://github.com/BrunooMoniz/normas-bcb) e registra atos novos, correções e lacunas. Para pesquisa histórica, guarde o identificador do commit junto da referência oficial.

## Conferência com o órgão emissor

A [comparação com o índice do BCB](auditoria/indices-comparados.jsonl.gz) abrange os 61.139 arquivos da edição inicial. A coleta de 02/12/2026 localizou [15 atos adicionais](auditoria/incorporados.json) e confirmou [uma correção no marcador de revogação](auditoria/vigencia-documentada.md). O [relatório dos lotes](auditoria/resultado.json) distingue a conferência do inteiro teor da conferência dos marcadores.
