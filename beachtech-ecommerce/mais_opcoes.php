<?php
session_start();
require "config.php";

// configura charset para evitar problemas de acentuação
if (method_exists($conn, 'set_charset')) {
    $conn->set_charset('utf8mb4');
}

// consulta produtos em destaque
$result = $conn->query("SELECT * FROM produtos WHERE destaque = 1");
?>
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Beach Tech - Peças de Computador</title>
  <link rel="stylesheet" href="index.css" />
  <script defer src="script.js"></script>
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <h1 class="logo">Beach Tech</h1>
      <p class="slogan">As melhores peças de computador para turbinar sua máquina!</p>
      <nav class="barra_de_navegacao">
        <a rel="opcao1" href="index.php">Principal</a>
        <a rel="opcao2" href="mais_opcoes.php">Mais Opções</a>
        <a rel="opcao3" href="carrinho.php">Carrinho</a>
        <a rel="opcao4" href="fale_conosco.html">Fale Conosco</a>
      </nav>
    </div>
  </header>

  <main class="container">
    <section id="produtoDestaque" class="produtos">
      <h2>Produtos em Destaque</h2>
      <div class="grade-produtos">
        <?php if ($result && $result->num_rows > 0): ?>
          <?php while ($p = $result->fetch_assoc()): ?>
            <?php
              // proteger saída
              $id = (int)($p['id'] ?? $p['id_produto'] ?? 0);
              $nome = htmlspecialchars($p['nome'] ?? 'Produto sem nome', ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
              $descricao = htmlspecialchars($p['descricao'] ?? '', ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
              $imagem = htmlspecialchars($p['imagem'] ?? '', ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
              $preco = isset($p['preco']) ? number_format((float)$p['preco'], 2, ',', '.') : '0,00';
              // fallback de imagem caso campo venha vazio
              if (empty($imagem)) {
                  $imagem = 'placeholder.jpg'; // coloque um placeholder válido na raiz ou ajuste o caminho
              }
            ?>
            <article class="card">
              <img src="<?= $imagem ?>" alt="<?= $nome ?>" onerror="this.src='placeholder.jpg'">
              <h3><?= $nome ?></h3>
              <p><?= $descricao ?></p>
              <p><strong>R$ <?= $preco ?></strong></p>
              <a href="add_carrinho.php?id=<?= $id ?>" class="btn">Adicionar ao Carrinho</a>
            </article>
          <?php endwhile; ?>
        <?php else: ?>
          <!-- Mensagem quando não houver produtos em destaque -->
          <p>Nenhum produto em destaque no momento. Volte mais tarde!</p>

          <!-- Mantém alguns cards estáticos como fallback (opcional) -->
          <article class="card">
            <img src="https://images1.kabum.com.br/produtos/fotos/517751/placa-de-video-rtx-4070-super-gigabyte-windforce-nvidia-geforce-12gb-gddr6-dlss-ray-tracing-gv-n407swf3-12gd_1707245338_m.jpg" alt="Placa de Vídeo RTX 4070 SUPER" />
            <h3>Placa de Vídeo RTX 4070 Super Gigabyte Windforce NVIDIA GeForce, 12GB</h3>
            <p>Alto desempenho para jogos e edição de vídeo.</p>
          </article>
        <?php endif; ?>
      </div>
    </section>

    <section class="noticias">
      <h2>Notícias</h2>
      <article class="noticia">
        <h3>Nova geração de placas de vídeo chega ao mercado</h3>
        <p>A Beach Tech traz em primeira mão as GPUs mais potentes para gamers e profissionais de edição.</p>
      </article>
      <article class="noticia">
        <h3>Promoção de lançamento</h3>
        <p>Na compra de um processador Intel i9, ganhe um desconto especial em memórias RAM!</p>
      </article>
    </section>

  </main>

  <footer class="site-footer">
    <p>&copy; 2025 Beach Tech - Todos os direitos reservados</p>
  </footer>
</body>
</html>