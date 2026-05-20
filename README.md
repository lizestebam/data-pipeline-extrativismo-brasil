# Data Pipeline - Extrativismo (Airflow, MinIO, PostgreSQL)

## Visão Geral

Este projeto implementa um pipeline de dados baseado na arquitetura Medallion (Bronze, Silver e Gold), utilizando Apache Airflow para orquestração, MinIO como data lake (compatível com S3) e PostgreSQL como banco de metadados do Airflow.

O pipeline realiza ingestão, transformação e organização de dados públicos relacionados ao extrativismo (ANM, IBGE e SFB), preparando-os para análise.

---

## Arquitetura

* Bronze: ingestão de dados brutos (CSV)
* Silver: dados tratados e padronizados (Parquet)
* Gold: modelo analítico (fatos e dimensões)
* Metadata Layer: geração de catálogo de dados

---

## Tecnologias Utilizadas

* Apache Airflow
* PostgreSQL
* MinIO
* Python
* Pandas, PyArrow
* Jupyter Notebook
* Docker e Docker Compose

---

## Estrutura do Projeto

```
├── infrastructure/        # Configuração do ambiente
├── orchestration/dags/    # DAGs do Airflow
├── src/                   # Lógica do pipeline (ETL)
│   ├── bronze/            # Ingestão
│   ├── silver/            # Transformações
│   ├── gold/              # Modelagem analítica
│   ├── metadata/          # Geração de catálogo
│   └── utils/             # Utilitários
├── storage/               # Data Lake (MinIO)
├── logs/                  # Logs do Airflow
├── Makefile               # Comandos de automação
└── README.md
```

As transformações, ingestões e demais componentes do pipeline estão centralizados em `src/`.
Os DAGs ficam em `orchestration/dags` e são carregados automaticamente pelo Airflow.

---

## Execução

O projeto utiliza um Makefile para facilitar a execução dos comandos.

### Inicialização (primeira execução)

```bash
make init
```

### Subir o ambiente

```bash
make up
```

### Parar o ambiente

```bash
make down
```

### Reiniciar serviços

```bash
make restart
```

### Visualizar logs

```bash
make logs
```

### Listar containers

```bash
make ps
```

---

## Acessos

* Airflow: [http://localhost:8080](http://localhost:8080)
  Usuário: airflow
  Senha: airflow

* MinIO: [http://localhost:9001](http://localhost:9001)
  Usuário: minio
  Senha: minio123

* Jupyter: [http://localhost:8888](http://localhost:8888)

---

## Orquestração

Os principais DAGs disponíveis são:

* bronze_layer: ingestão de dados
* silver_layer: transformação dos dados
* gold_layer: construção do modelo analítico
* metadata_layer: geração de catálogo

Todos ficam disponíveis na interface do Airflow após a inicialização do ambiente.

---

## Organização dos Dados

Os dados são armazenados no MinIO com a seguinte estrutura:

```
storage/
└── extrativism/
    ├── bronze/
    ├── silver/
    ├── gold/
    └── catalog/
```

* Bronze: dados brutos
* Silver: dados tratados
* Gold: dados modelados
* Catalog: metadados
