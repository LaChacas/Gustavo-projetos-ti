<?php
session_start();
require "config.php";

// Verifica se foi passado o id do produto
if (isset($_GET['id'])) {
    $id = intval($_GET['id']);

    // Buscar o produto no banco para garantir que existe
    $sql = "SELECT * FROM produtos WHERE id = $id";
    $result = $conn->query($sql);

    if ($result->num_rows > 0) {
        // Produto existe, adicionar na sessão carrinho
        if (!isset($_SESSION['carrinho'])) {
            $_SESSION['carrinho'] = [];
        }

        // Se o produto já estiver no carrinho, aumentar quantidade
        if (isset($_SESSION['carrinho'][$id])) {
            $_SESSION['carrinho'][$id]++;
        } else {
            $_SESSION['carrinho'][$id] = 1;
        }
    }
}

// Redirecionar para o carrinho
header("Location: carrinho.php");
exit;
?>
