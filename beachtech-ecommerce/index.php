<?php
/* ============================================
   PÁGINA PRINCIPAL - PRODUTOS EM DESTAQUE
   Exibe produtos marcados como destaque no banco
   ============================================ */

// Inicia a sessão
session_start();

// Inclui configuração do banco
require "config.php";

/* --------------------------------------------
   CONFIGURA CHARSET UTF-8
   Garante que acentos sejam exibidos corretamente
   -------------------------------------------- */
if (method_exists($conn, 'set_charset')) {
    $conn->set_charset('utf8mb4');
}

/* --------------------------------------------
   CONSULTA PRODUTOS EM DESTAQUE
   Busca apenas produtos onde destaque = 1
   -------------------------------------------- */
$sql = "SELECT * FROM produtos WHERE destaque = 1 ORDER BY id DESC";
$result = $conn->query($sql);

// Verifica se houve erro na consulta
if (!$result) {
    die("Erro na consulta ao banco: " . $conn->error);
}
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
  <!-- ==========================================
       CABEÇALHO
       ========================================== -->
  <header class="site-header">
    <div class="container header-inner">
      <h1 class="logo">Beach Tech</h1>
      <p class="slogan">As melhores peças de computador para turbinar sua máquina!</p>
      <nav class="barra_de_navegacao">
        <a href="index.php" aria-current="page">Principal</a>
        <a href="mais_opcoes.php">Mais Opções</a>
        <a href="carrinho.php">Carrinho</a>
        <a href="fale_conosco.html">Fale Conosco</a>
      </nav>
    </div>
  </header>

  <!-- ==========================================
       CONTEÚDO PRINCIPAL
       ========================================== -->
  <main class="container">
    <section id="produtoDestaque" class="produtos">
      <h2>Produtos em Destaque</h2>
      <div class="grade-produtos">
        
        <?php if ($result && $result->num_rows > 0): ?>
          <!-- ========== PRODUTOS DO BANCO DE DADOS ========== -->
          <?php while ($p = $result->fetch_assoc()): ?>
            <?php
              /* --------------------------------------------
                 SANITIZAÇÃO E VALIDAÇÃO DOS DADOS
                 -------------------------------------------- */
              // ID do produto (garante que seja inteiro)
              $id = (int)($p['id'] ?? 0);
              
              // Nome do produto (protege contra XSS)
              $nome = htmlspecialchars(
                  $p['nome'] ?? 'Produto sem nome', 
                  ENT_QUOTES | ENT_SUBSTITUTE, 
                  'UTF-8'
              );
              
              // Descrição do produto
              $descricao = htmlspecialchars(
                  $p['descricao'] ?? 'Sem descrição disponível', 
                  ENT_QUOTES | ENT_SUBSTITUTE, 
                  'UTF-8'
              );
              
              // Preço formatado (R$ 1.234,56)
              $preco = isset($p['preco']) && is_numeric($p['preco']) 
                  ? number_format((float)$p['preco'], 2, ',', '.') 
                  : '0,00';
              
              /* --------------------------------------------
                 TRATAMENTO DA IMAGEM
                 Problema principal estava aqui!
                 -------------------------------------------- */
              $imagem_bd = $p['imagem'] ?? '';
              
              // Remove espaços em branco
              $imagem_bd = trim($imagem_bd);
              
              // Verifica se a imagem está vazia ou é inválida
              if (empty($imagem_bd)) {
                  // Usa imagem de placeholder do site placeholder.com
                  $imagem = 'https://via.placeholder.com/300x300/cccccc/666666?text=Sem+Imagem';
              } 
              // Verifica se é uma URL completa (http:// ou https://)
              elseif (preg_match('/^https?:\/\//i', $imagem_bd)) {
                  // É uma URL externa, usa diretamente
                  $imagem = htmlspecialchars($imagem_bd, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
              } 
              // Se não for URL, assume que é caminho relativo
              else {
                  // Ajusta o caminho (assumindo que imagens ficam em /images/)
                  $imagem = htmlspecialchars(
                      'images/' . $imagem_bd, 
                      ENT_QUOTES | ENT_SUBSTITUTE, 
                      'UTF-8'
                  );
              }
            ?>
            
            <!-- ========== CARD DO PRODUTO ========== -->
            <article class="card">
              <!-- Imagem com fallback caso não carregue -->
              <img 
                src="<?= $imagem ?>" 
                alt="<?= $nome ?>"
                onerror="this.onerror=null; this.src='https://via.placeholder.com/300x300/cccccc/666666?text=Erro+ao+Carregar';"
                loading="lazy"
              >
              
              <!-- Nome do produto -->
              <h3><?= $nome ?></h3>
              
              <!-- Descrição -->
              <p><?= $descricao ?></p>
              
              <!-- Preço -->
              <p><strong>R$ <?= $preco ?></strong></p>
              
              <!-- Botão adicionar ao carrinho -->
              <a href="add_carrinho.php?id=<?= $id ?>" class="btn">
                🛒 Adicionar ao Carrinho
              </a>
            </article>
          <?php endwhile; ?>
          
        <?php else: ?>
          <!-- ========== SEM PRODUTOS EM DESTAQUE ========== -->
          <div style="width: 100%; text-align: center; padding: 40px;">
            <p style="font-size: 1.2rem; color: #666;">
              😔 Nenhum produto em destaque no momento.
            </p>
            <p>
              <a href="mais_opcoes.php" style="color: #2563eb; text-decoration: none; font-weight: 600;">
                Ver todos os produtos →
              </a>
            </p>
          </div>
          
          <!-- ========== CARDS ESTÁTICOS DE EXEMPLO (OPCIONAL) ========== -->
          <article class="card">
            <img 
              src="https://images1.kabum.com.br/produtos/fotos/517751/placa-de-video-rtx-4070-super-gigabyte-windforce-nvidia-geforce-12gb-gddr6-dlss-ray-tracing-gv-n407swf3-12gd_1707245338_m.jpg" 
              alt="Placa de Vídeo RTX 4070 SUPER"
              loading="lazy"
            />
            <h3>Placa de Vídeo RTX 4070 Super Gigabyte Windforce</h3>
            <p>Alto desempenho para jogos e edição de vídeo. 12GB GDDR6.</p>
            <p><strong>R$ 3.999,90</strong></p>
            <a href="#" class="btn" onclick="alert('Este é apenas um exemplo!'); return false;">
              Ver detalhes
            </a>
          </article>
        <?php endif; ?>
        
      </div>
    </section>

    <!-- ==========================================
         SEÇÃO DE NOTÍCIAS
         ========================================== -->
    <section class="noticias">
      <h2>📰 Notícias</h2>
      
      <article class="noticia">
        <h3>Nova geração de placas de vídeo chega ao mercado</h3>
        <p>A Beach Tech traz em primeira mão as GPUs mais potentes para gamers e profissionais de edição.</p>
        <small style="color: #666;">Publicado em: 02/12/2024</small>
      </article>
      
      <article class="noticia">
        <h3>🎉 Promoção de lançamento</h3>
        <p>Na compra de um processador Intel i9, ganhe um desconto especial em memórias RAM!</p>
        <small style="color: #666;">Válido até: 31/12/2024</small>
      </article>
      
      <article class="noticia">
        <h3>💡 Dicas para montar seu PC Gamer</h3>
        <p>Confira nosso guia completo para escolher as melhores peças e montar o setup dos sonhos!</p>
        <small style="color: #666;">Leia mais em nosso blog →</small>
      </article>
    </section>

  </main>

  <!-- ==========================================
       RODAPÉ
       ========================================== -->
  <footer class="site-footer">
    <p>&copy; 2025 Beach Tech - Todos os direitos reservados</p>
    <p style="font-size: 0.9rem; margin-top: 5px;">
      <a href="#" style="color: white; margin: 0 10px;">Política de Privacidade</a> | 
      <a href="#" style="color: white; margin: 0 10px;">Termos de Uso</a>
    </p>
  </footer>
</body>
</html>