CREATE DATABASE Projeto_senac;
USE Projeto_senac;

-- DROP TABLE IF EXISTS poluentes;


CREATE TABLE estacoes (
    estacao VARCHAR(2) PRIMARY KEY,
    estacao_nome VARCHAR(40) NOT NULL,
    codnum INT
);

SELECT * FROM estacoes

CREATE TABLE clima_diario (
    dia DATE PRIMARY KEY,
    chuva_mm DECIMAL(6,1),
    temp_max DECIMAL(4,1),
    temp_min DECIMAL(4,1),
    temp_media DECIMAL(4,1),
    n_estacoes INT
);

SELECT * FROM clima_diario

CREATE TABLE poluentes (
    objectid INT PRIMARY KEY,
    dia DATE NOT NULL,
    estacao VARCHAR(2) NOT NULL,
    poluente VARCHAR(15),
    classificacao VARCHAR(30),
    iqar INT,
    FOREIGN KEY (estacao) REFERENCES estacoes(estacao)
);

SELECT * FROM poluentes




