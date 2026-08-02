CREATE DATABASE IF NOT EXISTS beachtech CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE beachtech;

CREATE TABLE IF NOT EXISTS produtos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nome VARCHAR(180) NOT NULL,
  descricao TEXT,
  preco DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  imagem VARCHAR(500),
  destaque TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO produtos (nome, descricao, preco, imagem, destaque) VALUES
('Placa de video RTX 4070 Super', 'GPU para jogos, edicao de video e tarefas graficas intensas.', 3999.90, 'https://via.placeholder.com/300x300?text=RTX+4070', 1),
('Processador Intel Core i9', 'Processador de alta performance para computadores gamer e workstations.', 3299.90, 'https://via.placeholder.com/300x300?text=Core+i9', 1),
('Memoria RAM 32GB DDR5', 'Kit de memoria para multitarefa e alto desempenho.', 899.90, 'https://via.placeholder.com/300x300?text=RAM+DDR5', 0);

