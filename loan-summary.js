document.addEventListener('DOMContentLoaded', function() {
    // Initialize the payment schedule
    generatePaymentSchedule();
    
    // Set up event listeners
    setupEventListeners();
    
    // Initialize chatbot functionality
    initChatbot();
});

function generatePaymentSchedule() {
    const scheduleBody = document.getElementById('scheduleBody');
    if (!scheduleBody) return;
    
    // Clear any existing rows
    scheduleBody.innerHTML = '';
    
    // Example data - in a real app, this would come from your backend
    const loanAmount = 900000; // ₹9,00,000
    const emiAmount = 91875; // ₹91,875
    const interestRate = 10; // 10% per annum
    const tenure = 12; // 12 months
    
    let remainingPrincipal = loanAmount;
    const monthlyRate = (interestRate / 12) / 100;
    
    // Start date is today
    const startDate = new Date();
    
    for (let i = 1; i <= tenure; i++) {
        // Calculate interest for this month
        const monthlyInterest = remainingPrincipal * monthlyRate;
        const principal = emiAmount - monthlyInterest;
        
        // Update remaining principal (don't go below 0)
        remainingPrincipal = Math.max(0, remainingPrincipal - principal);
        
        // Calculate due date (1st of next month)
        const dueDate = new Date(startDate);
        dueDate.setMonth(startDate.getMonth() + i);
        
        // Format the row
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${i}</td>
            <td>${formatDate(dueDate)}</td>
            <td>₹${principal.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
            <td>₹${monthlyInterest.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
            <td>₹${emiAmount.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
            <td>₹${remainingPrincipal.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
        `;
        
        scheduleBody.appendChild(row);
    }
}

function formatDate(date) {
    const options = { day: '2-digit', month: 'short', year: 'numeric' };
    return date.toLocaleDateString('en-IN', options);
}

function setupEventListeners() {
    // PDF download button
    const downloadPdfBtn = document.getElementById('downloadPdfBtn');
    if (downloadPdfBtn) {
        downloadPdfBtn.addEventListener('click', generatePdf);
    }
    
    // Print button is already set up with onclick="window.print()"
}

function generatePdf() {
    // In a real app, you would use a library like jsPDF to generate a PDF
    // For now, we'll just open the print dialog
    window.print();
}

function initChatbot() {
    const chatContainer = document.getElementById('chatbotContainer');
    const chatWindow = document.getElementById('chatbotWindow');
    const chatButton = document.createElement('button');
    
    if (!chatContainer) return;
    
    // Create chat button if it doesn't exist
    if (!chatButton) {
        chatButton.className = 'chatbot-button';
        chatButton.innerHTML = '💬';
        chatButton.setAttribute('aria-label', 'Chat with our AI assistant');
        chatContainer.insertBefore(chatButton, chatWindow);
    }
    
    // Toggle chat window visibility
    chatButton.addEventListener('click', () => {
        chatWindow.classList.toggle('visible');
    });
    
    // Close button
    const closeButton = document.getElementById('chatbotClose');
    if (closeButton) {
        closeButton.addEventListener('click', () => {
            chatWindow.classList.remove('visible');
        });
    }
    
    // Handle suggestion clicks
    const suggestionButtons = document.querySelectorAll('.suggestion-btn');
    suggestionButtons.forEach(button => {
        button.addEventListener('click', (e) => {
            const question = e.target.getAttribute('data-question');
            if (question) {
                sendMessage(question);
            }
        });
    });
    
    // Handle send button click
    const sendButton = document.getElementById('chatbotSend');
    const chatInput = document.getElementById('chatbotInput');
    
    if (sendButton && chatInput) {
        sendButton.addEventListener('click', () => {
            const message = chatInput.value.trim();
            if (message) {
                sendMessage(message);
                chatInput.value = '';
            }
        });
        
        // Handle Enter key
        chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                const message = chatInput.value.trim();
                if (message) {
                    sendMessage(message);
                    chatInput.value = '';
                }
            }
        });
    }
}

function sendMessage(message) {
    const messagesContainer = document.getElementById('chatbotMessages');
    if (!messagesContainer) return;
    
    // Add user message
    const userMessage = document.createElement('div');
    userMessage.className = 'chat-message user-message';
    userMessage.innerHTML = `
        <div class="message-content">
            <p>${message}</p>
        </div>
    `;
    messagesContainer.appendChild(userMessage);
    
    // Simulate bot response (in a real app, this would be an API call)
    setTimeout(() => {
        const botResponse = getBotResponse(message);
        const botMessage = document.createElement('div');
        botMessage.className = 'chat-message bot-message';
        botMessage.innerHTML = `
            <div class="message-content">
                <p>${botResponse}</p>
            </div>
        `;
        messagesContainer.appendChild(botMessage);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }, 1000);
    
    // Scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function getBotResponse(question) {
    // Simple response mapping - in a real app, this would be more sophisticated
    const responses = {
        'Why was my loan rejected?': 'Your loan application was rejected due to a combination of factors including your credit score, income level, and existing debt obligations. Would you like more specific details?',
        'How can I improve my chances of approval?': 'To improve your chances of loan approval, you can: 1) Improve your credit score, 2) Reduce existing debt, 3) Increase your income, and 4) Provide additional collateral if possible.',
        'What does credit score mean?': 'A credit score is a numerical representation of your creditworthiness, based on your credit history. It helps lenders assess the risk of lending you money. Higher scores indicate lower risk to lenders.',
        'default': 'I can help you with questions about your loan application, credit score, or ways to improve your chances of approval. What would you like to know?'
    };
    
    // Find a matching response or return the default
    for (const [key, value] of Object.entries(responses)) {
        if (question.toLowerCase().includes(key.toLowerCase())) {
            return value;
        }
    }
    
    return responses['default'];
}
