---
titulo: "Circular N° 3.884"
orgao: "Banco Central do Brasil"
tipo: "Circular"
numero: "3884"
data: 2018-03-22
ementa: "Dispõe sobre procedimento para o cálculo da taxa de juros \"NTNm\" de que trata o art. 4º da Resolução nº 4.645, de 16 março de 2018."
revogada: false
responsavel: "SECRE"
versao_texto: "PDF do portal do BCB"
publicacao: "Publicada no DOU de 26/3/2018, Seção 1, p. 27/28, republicada no DOU de 27/3/2018, Seção 1, p. 31."
normas_vinculadas: ["RESOLUÇÃO 4645/2018"]
referencias: ["Lei nº 9.365/1996, art. 2º.", "Resolução CMN nº 4.645/2018."]
fonte: "https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo=Circular&numero=3884"
arquivo: "https://normativos.bcb.gov.br/Lists/Normativos/Attachments/50553/Circ_3884_v1_O.pdf"
sha256_arquivo: 913f338c5df1183bd909a3fc467525ee69b21cfcda3fcfd634978330349c03cd
baixado_em: 2026-12-22
---
# Circular N° 3.884

CIRCULAR Nº 3.884, DE 22 DE MARÇO DE 2018
Dispõe sobre procedimento para o cálculo da taxa de
juros “NTNm” de que trata o art. 4º da Resolução nº
4.645, de 16 março de 2018.
A Diretoria Colegiada do Banco Central do Brasil, em sessão realizada em 22 de março
de 2018, com base no art. 2º da Lei nº 9.365, de 16 de dezembro de 1996, tendo em vista o disposto
na Resolução nº 4.645, de 16 de março de 2018,
RESOLVE:
Art. 1º A taxa “NTNm” de que trata o art. 4º da Resolução nº 4.645, de 16 de março
de 2018, será calculada com base nas taxas relativas ao prazo de três anos (TT) apuradas a cada dia
útil a partir da estrutura a termo de taxas de juros das Notas do Tesouro Nacional, Série B (NTN-B),
de acordo com a fórmula abaixo, e expressa sob a forma anual, em termos percentuais, considerando
a convenção de 252 dias úteis, com duas casas decimais:
∑𝑛 𝑇𝑇

𝑁𝑇𝑁𝑚 = 𝑖=1𝑛 𝑖, em que:
I - TTi corresponde à i-ésima taxa de juros relativa ao prazo de três anos apurada a
cada dia útil a partir da estrutura a termo de taxas de juros das NTN-B, disponível nos seis meses
imediatamente anteriores ao dia de apuração da taxa “NTNm”, contados de data a data, expressa sob
a forma anual, em termos percentuais, considerando a convenção de 252 dias úteis, com duas casas
decimais;
II - n corresponde ao número de dias úteis com taxas TT disponíveis nos seis meses
imediatamente anteriores ao dia de apuração da taxa “NTNm”, contados de data a data.
Art. 2º As taxas TT mencionadas no inciso I do art. 1º serão calculadas a partir da
estrutura a termo de taxas de juros das NTN-B a ser estimada diariamente com base na seguinte
fórmula, conforme determinado pelo art. 5º da Resolução nº 4.645, de 2018:
𝑟() = 𝛽0 + 𝛽1 (

1−𝑒 −𝜆1 
𝜆1 

1−𝑒 −𝜆1 

) + 𝛽2 (

𝜆1 

1−𝑒 −𝜆2 

− 𝑒 −𝜆1  ) + 𝛽3 (

𝜆2 

− 𝑒 −𝜆2  ), em que:

I -  corresponde ao prazo, em anos, considerando a convenção de 252 dias úteis;
II - β0, β1, β2, β3, λ1 e λ2 correspondem aos parâmetros calculados a partir de
metodologia de minimização de erros gerados no processo de estimação de que trata o art. 5º;
III - r() corresponde à taxa de juros à vista, com capitalização contínua, relativa ao
prazo  expressa sob a forma anual, em termos percentuais, considerando a convenção de 252 dias
úteis.
Parágrafo único. Para fins de apuração das taxas de juros a que se refere o caput, será
aplicada conversão ao regime de capitalização anual, considerando a convenção de 252 dias úteis.
Art. 3º A base de dados para a estimação da estrutura a termo de taxas de juros de
que trata o art. 2º serão as operações definitivas com NTN-B realizadas no mercado secundário,
registradas no Sistema Especial de Liquidação e de Custódia (Selic), excluídas as operações que
apresentarem taxas discrepantes, de acordo com tratamento estatístico.

§ 1º O vencimento de NTN-B que sistematicamente não apresentar negociações no
mercado secundário será excluído da base de dados.
§ 2º Se determinado vencimento de NTN-B não apresentar número suficiente de
negócios que possibilite a estimação adequada de sua taxa, será utilizada taxa de juros indicativa que
tenha ampla aceitação como referência de preços no mercado financeiro nacional, para a NTN-B
daquele vencimento.
Art. 4º Para cada vencimento de NTN-B que compõe a base de dados de que trata o
art. 3º será calculada, a cada dia útil, a taxa de juros média (TM), de acordo com a fórmula abaixo,
expressa sob a forma anual, em termos percentuais, considerando a convenção de 252 dias úteis:
𝑇𝑀𝑘 =

∑𝑛
𝑗=1 𝐹𝑗 𝑥𝑖𝑗
∑𝑛
𝑗=1 𝐹𝑗

, em que:

I - Fj corresponde ao montante financeiro da j-ésima operação definitiva do k-ésimo
vencimento de NTN-B;
II - ij corresponde à taxa de juros da j-ésima operação definitiva do k-ésimo
vencimento de NTN-B, expressa sob a forma anual, em termos percentuais, considerando a
convenção de 252 dias úteis;
III - n corresponde ao número de operações definitivas com o k-ésimo vencimento
de NTN-B.
Art. 5º Os parâmetros β0, β1, β2, β3, λ1 e λ2 mencionados no art. 2º serão calculados
diariamente a partir da minimização da média dos quadrados dos erros de estimação.
§ 1º Os erros de estimação consistem na diferença entre o preço médio de cada
vencimento de NTN-B que compõe a base de cálculo e o respectivo preço teórico.
§ 2º O preço médio de cada vencimento de NTN-B corresponde ao somatório de
seus pagamentos descontados pela taxa de juros média calculada de acordo com o art. 4º.
§ 3º O preço teórico de cada vencimento de NTN-B corresponde ao somatório de
seus pagamentos descontados pelas taxas de juros estimadas conforme a estrutura a termo de
taxa de juros de que trata o art. 2º para cada prazo de pagamento.
§ 4º O quadrado do erro de estimação de cada vencimento de NTN-B será
ponderado pelo valor inverso da medida da duração do título a que se refere.
§ 5º Na eventual impossibilidade de estimação, para um determinado dia, dos
parâmetros mencionados no caput, inclusive em virtude de insuficiência de informações sobre
negociações no mercado secundário e, simultaneamente, ausência das taxas indicativas
mencionadas no § 2º do art. 3º, serão adotados no cálculo da taxa de juros relativa ao prazo de
três anos os parâmetros utilizados no dia útil imediatamente anterior.

Circular nº 3.884, de 22 de março de 2018

Página 2 de 3

Art. 6º Esta Circular entra em vigor na data de sua publicação.

Reinaldo Le Grazie
Diretor de Política Monetária
Este texto não substitui o publicado no DOU de 26/3/2018, Seção 1, p. 27/28, republicado no
DOU de 27/3/2018, Seção 1, p. 31,e no Sisbacen.

Circular nº 3.884, de 22 de março de 2018

Página 3 de 3
