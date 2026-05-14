# Arquitetura Big Data para Dados Sintéticos Hospitalares: Simulação, Armazenamento e Mineração de Padrões

**[Nome do Discente]¹, [Nome do Orientador]¹**

¹Pontifícia Universidade Católica de Minas Gerais (PUC Minas)  
Curso de Ciência da Computação  
Poços de Caldas - MG - Brasil  
[email.do.discente@sga.pucminas.br], [email.do.orientador@pucminas.br]

## Abstract

This paper presents the development of a modular architecture for synthetic hospital data generation, storage, statistical validation, pattern mining and dashboard visualization. The proposed pipeline connects to a PostgreSQL hospital database in read-only mode for schema analysis, extracts metadata from tables, columns, keys, relationships and constraints, and creates a separate synthetic schema to prevent changes to the original database. The solution was implemented in Python using libraries for database access, data processing, synthetic generation, validation and association rule mining. Preliminary results show that the architecture was able to analyze 1,101 tables and 9,657 columns, generate 861,321 synthetic records and produce validation, mining and dashboard artifacts without exporting real sensitive samples. The project contributes to academic experimentation with hospital data while respecting privacy principles and preparing future integration with Big Data environments.

## Resumo

Este artigo apresenta o desenvolvimento de uma arquitetura modular para geração de dados sintéticos hospitalares, armazenamento, validação estatística, mineração de padrões e visualização por dashboards. O pipeline proposto conecta-se a um banco hospitalar PostgreSQL em modo de leitura para análise estrutural, extrai metadados de tabelas, colunas, chaves, relacionamentos e restrições, e cria um schema separado para dados sintéticos, evitando alterações na base original. A solução foi implementada em Python, utilizando bibliotecas para acesso a banco de dados, processamento de dados, geração sintética, validação e mineração de regras de associação. Os resultados preliminares mostram que a arquitetura analisou 1.101 tabelas e 9.657 colunas, gerou 861.321 registros sintéticos e produziu artefatos de validação, mineração e dashboards sem exportar amostras reais sensíveis. O projeto contribui para a experimentação acadêmica com dados hospitalares respeitando princípios de privacidade e preparando futuras integrações com ambientes de Big Data.

## 1 Introdução

O uso de dados hospitalares em pesquisas acadêmicas, testes de software e análises computacionais apresenta grande potencial para apoiar a tomada de decisão, a formação de profissionais e o desenvolvimento de soluções em ciência de dados. Entretanto, bases hospitalares reais frequentemente contêm informações pessoais e sensíveis, como dados de identificação, atendimento, histórico clínico e eventos relacionados à saúde. No contexto brasileiro, a Lei Geral de Proteção de Dados Pessoais (LGPD) estabelece cuidados específicos para o tratamento de dados pessoais e sensíveis, tornando inadequado o uso direto de bases reais em ambientes de experimentação sem mecanismos robustos de proteção.

Neste cenário, dados sintéticos tornam-se uma alternativa relevante para permitir análises, testes e mineração de padrões sem expor dados reais identificáveis. Diferentemente de uma simples anonimização, a geração sintética busca criar registros artificiais compatíveis com a estrutura e com características estatísticas da base original, preservando tipos, relacionamentos e coerência analítica. Assim, pesquisadores podem trabalhar com uma base segura para fins educacionais e exploratórios, reduzindo riscos de exposição indevida.

Este trabalho apresenta a construção de um pipeline completo denominado **Arquitetura Big Data para Dados Sintéticos Hospitalares: Simulação, Armazenamento e Mineração de Padrões**. O projeto foi desenvolvido como parte de uma atividade acadêmica relacionada ao estágio obrigatório em Ciência da Computação, com o objetivo de preparar uma arquitetura reutilizável para análise de bancos hospitalares PostgreSQL, geração de dados sintéticos, armazenamento em schema separado, validação estatística, mineração de regras de associação e visualização dos resultados em painel web.

## 2 Revisão de Literatura

A literatura relacionada ao tema envolve três eixos principais: proteção de dados pessoais em saúde, geração de dados sintéticos e mineração de padrões em bases transacionais. Em conjunto, esses temas permitem construir uma solução segura, reprodutível e útil para experimentação acadêmica.

### 2.1 Dados Sintéticos e Privacidade

Dados sintéticos são registros artificialmente gerados para representar propriedades estruturais ou estatísticas de uma base original sem reproduzir diretamente seus indivíduos. Em contextos de saúde, essa abordagem é especialmente importante, pois permite que estudantes e pesquisadores testem modelos, validem pipelines e desenvolvam dashboards sem acessar dados reais sensíveis. A LGPD reforça essa necessidade ao tratar dados de saúde como dados pessoais sensíveis, exigindo maior cuidado no seu armazenamento, processamento e compartilhamento.

No projeto desenvolvido, a proteção de privacidade foi tratada como requisito arquitetural. A base real é usada apenas para introspecção de metadados e cálculo de agregados estatísticos. Não são exportadas amostras reais, nomes, documentos, telefones, endereços ou qualquer outro dado identificável. Além disso, toda a escrita ocorre em um schema separado, denominado `synthetic_hospital`, impedindo sobrescrita ou modificação da estrutura original.

### 2.2 PostgreSQL, Metadados e Arquitetura de Dados

O PostgreSQL fornece catálogos e views de metadados, como `information_schema`, que permitem identificar schemas, tabelas, colunas, tipos de dados, nulabilidade, chaves primárias, chaves estrangeiras e restrições. Esse tipo de introspecção é fundamental para automatizar a leitura de bancos complexos, especialmente quando a base possui muitas tabelas e relacionamentos.

Em uma arquitetura de dados, essa etapa corresponde à camada de ingestão de metadados. A partir dela, é possível selecionar tabelas relevantes, inferir papéis semânticos de campos e preparar a geração sintética. Essa separação também favorece a evolução futura para ambientes de Big Data, nos quais a ingestão, o processamento, o armazenamento e a análise podem ser distribuídos em camadas distintas, como bronze, silver e gold.

### 2.3 Mineração de Padrões

A mineração de padrões busca identificar relações frequentes entre itens em uma base transacional. Algoritmos como Apriori e FP-Growth são amplamente utilizados para encontrar itemsets frequentes e regras de associação, calculando métricas como suporte, confiança e lift. Em dados hospitalares sintéticos, essa abordagem pode revelar combinações recorrentes entre faixa etária, tipo de atendimento, sexo, diagnósticos, procedimentos, exames e classificações clínicas.

No contexto deste trabalho, a mineração é aplicada apenas sobre dados sintéticos, evitando exposição de dados reais. A transformação transacional converte colunas categóricas compactas em itens no formato `coluna=valor`, permitindo gerar itemsets e regras sem depender de registros reais sensíveis.

## 3 Metodologia

A metodologia adotada consistiu na construção incremental de um pipeline modular em Python, organizado em camadas de configuração, banco de dados, leitura de schema, geração sintética, validação, mineração, exportação e dashboard. O projeto foi estruturado em diretórios específicos, incluindo `src/`, `docs/`, `sql/`, `tests/`, `notebooks/` e `output/`.

O fluxo geral implementado segue as seguintes etapas:

1. Conexão ao PostgreSQL real em `localhost:5433/esus`.
2. Leitura automática da arquitetura do banco.
3. Extração de metadados estruturais.
4. Seleção de tabelas e campos relevantes.
5. Geração de dados sintéticos compatíveis.
6. Criação de schema sintético separado.
7. Carga dos dados sintéticos no PostgreSQL.
8. Validação estatística por agregados.
9. Mineração de padrões com Apriori e FP-Growth.
10. API analítica local, dashboards interativos e exportações de métricas.

**Figura 01 - Fluxo conceitual do pipeline desenvolvido**

```text
PostgreSQL real -> análise de schema -> geração sintética -> schema sintético
       -> validação estatística -> mineração de padrões -> dashboards
```

### 3.1 Análise da Estrutura do Banco

A primeira etapa consistiu na implementação de um leitor automático da arquitetura do PostgreSQL. Esse módulo consulta metadados de schemas, tabelas, colunas, tipos, nulabilidade, chaves primárias, chaves estrangeiras, relacionamentos, restrições e contagens por tabela. Os resultados são salvos em arquivos JSON e CSV dentro de `docs/schema_analysis/`.

Para selecionar tabelas e campos analiticamente relevantes, foi criada uma estratégia baseada em nomes de tabelas, nomes de colunas, tipos de dados e relacionamentos. Termos como paciente, atendimento, idade, sexo, pressão, diagnóstico, procedimento, exame, data, unidade, classificação e evento clínico recebem maior relevância. Campos potencialmente identificáveis, como CPF, CNS, nome, telefone, e-mail e endereço, são marcados para receber tratamento sintético, sem uso dos valores reais.

No ambiente analisado, o pipeline identificou 2 schemas, 1.101 tabelas e 9.657 colunas. A Tabela 01 apresenta exemplos de tabelas com maior pontuação de relevância para fins analíticos.

**Tabela 01 - Exemplos de tabelas priorizadas pelo critério de relevância**

| Tabela | Registros reais agregados | Colunas | Pontuação |
|---|---:|---:|---:|
| tb_fat_atendimento_individual | 0 | 81 | 48 |
| tb_fat_atendimento_odonto | 0 | 81 | 46 |
| tb_proced | 5.265 | 24 | 43 |
| tb_acomp_cidadaos_vinculados | 0 | 59 | 39 |
| tb_fat_proced_atend | 0 | 40 | 31 |

### 3.2 Geração e Armazenamento dos Dados Sintéticos

A geração sintética foi implementada a partir dos metadados extraídos. O módulo considera tipos de dados, nulabilidade, chaves primárias, chaves estrangeiras e papéis semânticos inferidos. Campos de idade recebem faixas plausíveis, campos de sexo recebem categorias sintéticas, campos de diagnóstico e procedimento recebem códigos artificiais, campos de data recebem valores coerentes e campos identificáveis recebem identificadores artificiais.

O armazenamento ocorre no schema `synthetic_hospital`, criado separadamente do schema real. O sistema contém uma proteção explícita que impede o uso do mesmo schema como origem e destino. Essa decisão reduz o risco de sobrescrita de tabelas reais e torna o pipeline mais seguro para execução em ambiente acadêmico.

Ao final da geração, foram criadas 1.101 tabelas sintéticas e 861.321 registros artificiais. Esses dados foram exportados em CSV para `output/synthetic/` e também preparados para carga no PostgreSQL sintético.

**Tabela 02 - Principais módulos implementados**

| Módulo | Finalidade |
|---|---|
| `parser` | Leitura de schemas, tabelas, colunas, chaves e constraints |
| `synthetic` | Geração e carga dos dados sintéticos |
| `validation` | Comparação agregada entre dados reais e sintéticos |
| `mining` | Mineração de itemsets e regras de associação |
| `dashboards` | Exportações analíticas e integração com frontend local |
| `tests` | Testes automatizados básicos |

### 3.3 Validação Estatística e Mineração de Padrões

A validação estatística foi construída para comparar a base real e a base sintética somente por meio de agregados. O módulo calcula contagens por tabela, proporção de nulos, métricas numéricas e frequências categóricas sintéticas rotuladas. Dessa forma, não há exportação de amostras reais nem exposição de valores identificáveis.

Na execução preliminar, foram validadas 1.101 tabelas, com 26.750 métricas numéricas e 27.852 linhas de frequências categóricas sintéticas. Os relatórios foram gerados em CSV, JSON, Markdown e PNG, permitindo análise posterior e integração com ferramentas de visualização.

A mineração de padrões foi realizada sobre os dados sintéticos. O módulo transforma colunas categóricas compactas em transações e aplica Apriori e FP-Growth. Na execução observada, foram processadas 416.765 transações sintéticas, com 11 itemsets frequentes identificados e nenhum conjunto de regras de associação acima dos limiares configurados. Esse resultado indica que os dados sintéticos iniciais possuem dispersão categórica elevada, o que pode ser ajustado futuramente com parametrização mais fina das distribuições.

### 3.4 API Analítica e Dashboard Frontend

Em substituição à dependência de ferramentas externas de BI, foi proposta uma camada de dashboards analíticos locais. Essa camada é composta por uma API REST em FastAPI e por um frontend em React, TypeScript, TailwindCSS e Recharts. A API expõe endpoints para métricas como resumo do pipeline, distribuição de idade, distribuição de sexo, procedimentos, diagnósticos, evolução temporal, integridade referencial, qualidade estatística e regras de associação.

O dashboard consome somente dados sintéticos, metadados e agregados seguros. Seu objetivo é apoiar a apresentação acadêmica do projeto e facilitar a interpretação dos resultados por usuários não técnicos. A execução é realizada pelos comandos `python main.py start-api` e `python main.py start-dashboard`, com acesso local pelo navegador.

## 4 Considerações Finais

O projeto desenvolvido demonstra a viabilidade de uma arquitetura modular para criação de uma base hospitalar sintética a partir da estrutura de um banco PostgreSQL real, respeitando princípios de privacidade e separação entre ambiente real e sintético. A solução implementada realiza introspecção automática da base, seleção de campos relevantes, geração de registros artificiais, armazenamento em schema separado, validação estatística, mineração de padrões e visualização por dashboard.

Os resultados preliminares mostram que o pipeline foi capaz de operar sobre uma arquitetura de grande porte, contendo mais de mil tabelas e milhares de colunas, sem exportar dados reais sensíveis. A geração de 861.321 registros sintéticos e a criação de relatórios agregados demonstram que a abordagem pode apoiar pesquisas acadêmicas, testes de software, ensino de ciência de dados e futuras análises hospitalares em ambiente seguro.

Também se destaca a preparação da arquitetura para evolução futura. A separação entre ingestão, processamento, armazenamento e análise favorece a integração posterior com tecnologias de Big Data, como HDFS, MinIO, Spark, Dask, Airflow e camadas analíticas em data lakes.

### 4.1 Trabalhos Futuros

Como trabalhos futuros, pretende-se aprimorar a modelagem estatística dos dados sintéticos, incorporando distribuições mais próximas da base real por meio de agregados seguros. Também é possível evoluir a preservação de integridade referencial em cenários com relacionamentos complexos, gerar arquivos Parquet para integração com data lakes, criar uma API para servir os resultados do pipeline e expandir o dashboard para incluir filtros interativos por tabela, período e domínio clínico.

Outra possibilidade é incluir modelos generativos mais avançados, desde que utilizados com mecanismos de proteção contra memorização de dados reais. Por fim, a arquitetura pode ser integrada a um ambiente distribuído com MinIO ou HDFS, permitindo processamento em larga escala e construção de camadas analíticas para novos trabalhos acadêmicos.

## Referências

Agrawal, R., Imielinski, T., Swami, A. (1993) “Mining association rules between sets of items in large databases”, Proceedings of the ACM SIGMOD International Conference on Management of Data.

BRASIL (2018) “Lei nº 13.709, de 14 de agosto de 2018. Lei Geral de Proteção de Dados Pessoais (LGPD)”.

Faker Contributors (s.d.) “Faker: Python package that generates fake data”, disponível em: https://faker.readthedocs.io/.

Han, J., Pei, J., Yin, Y. (2000) “Mining frequent patterns without candidate generation”, Proceedings of the ACM SIGMOD International Conference on Management of Data.

Hipp, J., Güntzer, U., Nakhaeizadeh, G. (2000) “Algorithms for association rule mining: a general survey and comparison”, ACM SIGKDD Explorations Newsletter.

McKinney, W. (2010) “Data Structures for Statistical Computing in Python”, Proceedings of the 9th Python in Science Conference.

Mlxtend Contributors (s.d.) “Mlxtend: machine learning extensions”, disponível em: https://rasbt.github.io/mlxtend/.

PostgreSQL Global Development Group (s.d.) “PostgreSQL Documentation”, disponível em: https://www.postgresql.org/docs/.

SQLAlchemy Authors (s.d.) “SQLAlchemy Documentation”, disponível em: https://docs.sqlalchemy.org/.

FastAPI (s.d.) “FastAPI Documentation”, disponível em: https://fastapi.tiangolo.com/.

React (s.d.) “React Documentation”, disponível em: https://react.dev/.

Recharts (s.d.) “Recharts Documentation”, disponível em: https://recharts.org/.
