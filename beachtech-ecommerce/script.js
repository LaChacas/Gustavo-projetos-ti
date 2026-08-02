// --- Validação do formulário "Fale Conosco" ---
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("contactForm");
  const status = document.getElementById("status");

  if (form) {
    form.addEventListener("submit", (e) => {
      e.preventDefault();

      // Pega os campos
      const nome = document.getElementById("nome").value.trim();
      const email = document.getElementById("email").value.trim();
      const assunto = document.getElementById("assunto").value;
      const mensagem = document.getElementById("mensagem").value.trim();

      // Verifica se estão vazios
      if (!nome || !email || !assunto || !mensagem) {
        status.textContent = "⚠️ Por favor, preencha todos os campos obrigatórios.";
        status.style.color = "red";
        return;
      }

      // Verificação básica de e-mail
      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      if (!emailRegex.test(email)) {
        status.textContent = "⚠️ Digite um e-mail válido.";
        status.style.color = "red";
        return;
      }

      // Tudo certo
      status.textContent = "✅ Mensagem enviada com sucesso! Entraremos em contato em até 2 dias úteis.";
      status.style.color = "green";
      form.reset();
    });
  }

  // --- Mensagem ao finalizar compra ---
  const formCompra = document.getElementById("finalizarForm");
  const msg = document.getElementById("mensagemCompra");

  if (formCompra) {
    formCompra.addEventListener("submit", (e) => {
      e.preventDefault();
      msg.textContent = "✅ Compra finalizada com sucesso! Obrigado por escolher a Beach Tech.";
      msg.style.color = "green";
    });
  }

  // --- Efeito de clique nos produtos ---
  const produtos = document.querySelectorAll(".card h3");
  produtos.forEach((produto) => {
    produto.addEventListener("click", () => {
      alert(`Você clicou em: ${produto.textContent}`);
    });
  });
});
