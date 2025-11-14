// Gráficos e funcionalidades interativas
document.addEventListener('DOMContentLoaded', function() {
    // Adicionar animações aos cards
    const cards = document.querySelectorAll('.metric-card');
    cards.forEach((card, index) => {
        card.style.animation = `slideIn 0.5s ease-out ${index * 0.1}s forwards`;
    });
});

// Animação de slide-in
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
`;
document.head.appendChild(style);

// Função para formatar moeda
function formatarMoeda(valor) {
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    }).format(valor);
}

// Função para confirmar exclusão
function confirmarDelecao(mensagem = 'Tem certeza que deseja deletar?') {
    return confirm(mensagem);
}

// Função para formatar data
function formatarData(data) {
    return new Intl.DateTimeFormat('pt-BR', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit'
    }).format(new Date(data));
}
