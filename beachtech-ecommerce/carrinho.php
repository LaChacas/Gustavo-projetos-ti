<?php
session_start();
require "config.php";

$carrinho = $_SESSION['carrinho'] ?? [];

if (count($carrinho) > 0) {
    $ids = implode(',', array_keys($carrinho));
    $sql = "SELECT * FROM produtos WHERE id IN ($ids)";
    $result = $conn->query($sql);
} else {
    $result = null;
}

// Calcular subtotal
$subtotal = 0;
$produtos_carrinho = [];
if ($result && $result->num_rows > 0) {
    while ($produto = $result->fetch_assoc()) {
        $id = $produto['id'];
        $quantidade = $carrinho[$id];
        $total_produto = $produto['preco'] * $quantidade;
        $subtotal += $total_produto;
        $produtos_carrinho[] = [
            'dados' => $produto,
            'quantidade' => $quantidade,
            'total' => $total_produto
        ];
    }
}

$frete = 30.54;
$total_final = $subtotal + $frete;
?>
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <!-- Define a codificação de caracteres (acentos, ç, etc) -->
  <meta charset="UTF-8">
  <!-- Torna o site responsivo em dispositivos móveis -->
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <!-- Título que aparece na aba do navegador -->
  <title>Carrinho — Beach Tech</title>
  <!-- Link para o arquivo CSS (estilos visuais) -->
  <link rel="stylesheet" href="carrinho.css">
  <!-- Link para arquivo JavaScript - defer = carrega depois do HTML -->
  <script defer src="script.js"></script>
</head>
<body>
  <!-- ==========================================
       CABEÇALHO (HEADER)
       Logo e menu de navegação
       ========================================== -->
  <header class="site-header">
    <div class="container header-inner">
      <!-- Logo da loja -->
      <h1 class="logo">Beach Tech</h1>
      <!-- Frase de efeito/slogan -->
      <p class="slogan">As melhores peças de computador para turbinar sua máquina!</p>
      
      <!-- Menu de navegação -->
      <nav class="barra_de_navegacao">
        <!-- Link para página principal -->
        <a href="index.php">Principal</a>
        <!-- Link para mais opções de produtos -->
        <a href="mais_opcoes.php">Mais Opções</a>
        <!-- Link para esta página (página atual) -->
        <a href="carrinho.php" aria-current="page">Carrinho</a>
        <!-- Link para página de contato -->
        <a href="fale_conosco.html">Fale Conosco</a>
      </nav>
    </div>
  </header>

  <!-- ==========================================
       CONTEÚDO PRINCIPAL (MAIN)
       Produtos no carrinho e resumo do pedido
       ========================================== -->
  <main class="container">
    
    <!-- ==========================================
         SEÇÃO: PRODUTOS NO CARRINHO
         Mostra os itens que o usuário adicionou
         ========================================== -->
    <section id="produtos" class="produtos">
      <!-- Título da seção -->
      <h2>Produtos no Carrinho</h2>
      
      <?php if (count($produtos_carrinho) > 0): ?>
        <!-- Grade de produtos (organiza os cards em colunas) -->
        <div class="grade-produtos">
          
          <?php foreach ($produtos_carrinho as $item): 
            $produto = $item['dados'];
            $quantidade = $item['quantidade'];
            $total_produto = $item['total'];
          ?>
            <!-- ========== PRODUTO DINÂMICO ========== -->
            <article class="card">
              <!-- Imagem do produto -->
              <img 
                src="<?= htmlspecialchars($produto['imagem']) ?>" 
                alt="<?= htmlspecialchars($produto['nome']) ?>"
              >
              <!-- Nome do produto -->
              <h3><?= htmlspecialchars($produto['nome']) ?></h3>
              <!-- Descrição, quantidade e preço -->
              <p>
                <?= htmlspecialchars($produto['descricao']) ?> — 
                <strong>R$ <?= number_format($produto['preco'], 2, ',', '.') ?></strong>
              </p>
              <p>Quantidade: <?= $quantidade ?> | Total: <strong>R$ <?= number_format($total_produto, 2, ',', '.') ?></strong></p>
              <!-- Link para remover produto -->
              <a href="remover_carrinho.php?id=<?= $produto['id'] ?>" class="btn-remover">Remover</a>
            </article>
          <?php endforeach; ?>

        </div>
      <?php else: ?>
        <!-- Mensagem quando carrinho vazio -->
        <p class="carrinho-vazio">Seu carrinho está vazio. <a href="../html/index.html">Voltar para a loja</a></p>
      <?php endif; ?>
    </section>

    <?php if (count($produtos_carrinho) > 0): ?>
      <!-- ==========================================
           SEÇÃO: RESUMO DO PEDIDO
           Calcula e mostra o total da compra
           ========================================== -->
      <section id="carrinho" class="resumo-carrinho">
        <!-- Título da seção -->
        <h2>Resumo do Pedido</h2>
        
        <!-- Lista de itens com preços -->
        <ul class="lista-resumo">
          <?php foreach ($produtos_carrinho as $item): 
            $produto = $item['dados'];
            $quantidade = $item['quantidade'];
            $total_produto = $item['total'];
          ?>
            <li>
              <?= htmlspecialchars($produto['nome']) ?> (x<?= $quantidade ?>) — 
              <span>R$ <?= number_format($total_produto, 2, ',', '.') ?></span>
            </li>
          <?php endforeach; ?>
        </ul>
        
        <!-- Cálculos do pedido -->
        <div class="calculos">
          <!-- Subtotal (soma dos produtos) -->
          <p class="linha-calculo">
            <span>Subtotal:</span>
            <strong>R$ <?= number_format($subtotal, 2, ',', '.') ?></strong>
          </p>
          <!-- Valor do frete -->
          <p class="linha-calculo">
            <span>Frete:</span>
            <strong>R$ <?= number_format($frete, 2, ',', '.') ?></strong>
          </p>
          <!-- Total final (subtotal + frete) -->
          <p class="linha-total">
            <span>Total:</span>
            <strong id="total">R$ <?= number_format($total_final, 2, ',', '.') ?></strong>
          </p>
        </div>

        <!-- Formulário para finalizar compra -->
        <form id="finalizarForm" method="post">
          <!-- Botão de finalizar -->
          <button type="submit" class="btn-finalizar">Finalizar Compra</button>
        </form>
        
        <!-- Div onde aparecerá mensagem após clicar em finalizar -->
        <div id="mensagemCompra"></div>
      </section>
    <?php endif; ?>

  </main>

  <!-- ==========================================
       RODAPÉ (FOOTER)
       Copyright e informações finais
       ========================================== -->
  <footer class="site-footer">
    <p>&copy; 2025 Beach Tech - Todos os direitos reservados</p>
  </footer>

  <!-- ==========================================
       JAVASCRIPT - LÓGICA DA FINALIZAÇÃO
       Código que roda quando clicar em "Finalizar Compra"
       ========================================== -->
  <script>
    // Pega o formulário pelo ID
    const finalizarForm = document.getElementById('finalizarForm');
    // Pega a div onde aparecerá a mensagem
    const mensagemCompra = document.getElementById('mensagemCompra');

    // Adiciona um "ouvinte" para o evento de envio do formulário
    if (finalizarForm) {
      finalizarForm.addEventListener('submit', function(event) {
        // Impede o formulário de recarregar a página (comportamento padrão)
        event.preventDefault();
        
        // Exibe mensagem de sucesso
        mensagemCompra.innerHTML = '<p class="mensagem-sucesso">✓ Compra finalizada com sucesso! Obrigado por comprar na Beach Tech!</p>';
        
        // Rola a página até a mensagem
        mensagemCompra.scrollIntoView({ behavior: 'smooth' });
      });
    }
  </script>
</body>