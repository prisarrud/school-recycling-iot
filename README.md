# school-recycling-iot
An IoT prototype that uses simulated sensors to predict when public school recycling bins will fill up and recommend which bin to empty first.

## Execução local

Com Docker, Docker Compose e make, execute `make up` e abra
[o painel Streamlit](http://localhost:8501). O broker MQTT fica disponível em
`localhost:1883`, com acesso anônimo para desenvolvimento local.

- `make logs` acompanha os logs dos serviços.
- `make down` encerra os serviços e preserva o volume do PostgreSQL.

O PostgreSQL cria a tabela `collector_readings` ao inicializar um volume novo.
O simulador e o consumidor estão definidos no perfil `workers` e terão os
comandos integrados na próxima etapa.
