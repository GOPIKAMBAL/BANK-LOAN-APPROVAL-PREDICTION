// Results Page Logic
document.addEventListener('DOMContentLoaded', function() {
    // Initialize the page with data from the template
    initResultsPage();
    
    // Setup chatbot functionality
    setupChatbot();
    
    // Setup download button
    const downloadBtn = document.getElementById('downloadBtn');
    if (downloadBtn) {
        downloadBtn.addEventListener('click', generatePDF);
    }
});

// Make decision data available globally
const decisionData = window.decisionData || {
    approved: false,
    score: 0,
    interest_rate: 0,
    emi: 0,
    credit_score: 0,
    loan_amount: 0,
    loan_term: 12,
    monthly_income: 0,
    existing_emi: 0,
    employment_years: 0,
    loan_purpose: 'Personal',
    factors: {}
};

function initResultsPage() {
    console.log('Initializing results page with data:', decisionData);
    
    // Update the status card
    updateStatusCard(decisionData);
    
    // Update the loan details
    updateLoanDetails(decisionData);
    
    // Update the decision factors
    updateDecisionFactors(decisionData);
    
    // Update the gauge
    updateGauge(decisionData.score);
    
    // Render charts if data is available
    if (decisionData.factors && Object.keys(decisionData.factors).length > 0) {
        renderFeatureChart(decisionData.factors);
    }
    
    // Update financial summary
    updateFinancialSummary(decisionData);
}

function updateStatusCard(data) {
    const statusBadge = document.getElementById('statusBadge');
    const statusTitle = document.querySelector('.status-title');
    const statusMessage = document.querySelector('.status-message');
    
    if (!statusBadge || !statusTitle || !statusMessage) return;
    
    if (data.approved) {
        statusBadge.className = 'status-badge approved';
        statusBadge.innerHTML = '<i class="fas fa-check-circle"></i> Approved';
        statusTitle.textContent = 'Congratulations! Your Loan is Approved';
        statusMessage.textContent = `Your application has been approved with a score of ${data.score.toFixed(1)}%`;
    } else {
        statusBadge.className = 'status-badge rejected';
        statusBadge.innerHTML = '<i class="fas fa-times-circle"></i> Not Approved';
        statusTitle.textContent = 'Application Not Approved';
        statusMessage.textContent = `Your application was not approved. Your score was ${data.score.toFixed(1)}%`;
    }
}

function updateLoanDetails(data) {
    // Update the loan amount
    const loanAmountEl = document.getElementById('loanAmount');
    if (loanAmountEl) {
        loanAmountEl.textContent = formatCurrency(data.loan_amount || 0);
    }
    
    // Update the interest rate
    const interestRateEl = document.getElementById('interestRate');
    if (interestRateEl) {
        interestRateEl.textContent = `${data.interest_rate || 0}%`;
    }
    
    // Update the loan term
    const loanTermEl = document.getElementById('loanTerm');
    if (loanTermEl) {
        loanTermEl.textContent = `${data.loan_term || 12} months`;
    }
    
    // Update the EMI
    const emiEl = document.getElementById('emiAmount');
    if (emiEl) {
        emiEl.textContent = formatCurrency(data.emi || 0);
    }
    
    // Update the credit score
    const creditScoreEl = document.getElementById('creditScore');
    if (creditScoreEl) {
        creditScoreEl.textContent = data.credit_score || 0;
        
        // Update credit score indicator
        const creditScoreIndicator = document.querySelector('.credit-score-indicator');
        if (creditScoreIndicator) {
            const score = data.credit_score || 0;
            let scoreClass = 'poor';
            
            if (score >= 750) scoreClass = 'excellent';
            else if (score >= 700) scoreClass = 'good';
            else if (score >= 650) scoreClass = 'fair';
            else if (score >= 600) scoreClass = 'average';
            
            creditScoreIndicator.className = `credit-score-indicator ${scoreClass}`;
            creditScoreIndicator.style.width = `${Math.min(100, (score / 900) * 100)}%`;
        }
    }
}

function updateDecisionFactors(data) {
    const factorsContainer = document.getElementById('decisionFactors');
    if (!factorsContainer || !data.factors) return;
    
    // Clear existing factors
    factorsContainer.innerHTML = '';
    
    // Add each factor
    Object.entries(data.factors).forEach(([factor, score]) => {
        const factorEl = document.createElement('div');
        factorEl.className = 'factor-item';
        
        const factorName = document.createElement('div');
        factorName.className = 'factor-name';
        factorName.textContent = factor;
        
        const factorScore = document.createElement('div');
        factorScore.className = 'factor-score';
        factorScore.textContent = `${score.toFixed(1)}%`;
        
        const factorBar = document.createElement('div');
        factorBar.className = 'factor-bar';
        
        const factorBarFill = document.createElement('div');
        factorBarFill.className = 'factor-bar-fill';
        factorBarFill.style.width = `${score}%`;
        
        // Set color based on score
        if (score >= 70) factorBarFill.style.backgroundColor = '#10B981'; // Green
        else if (score >= 40) factorBarFill.style.backgroundColor = '#F59E0B'; // Yellow
        else factorBarFill.style.backgroundColor = '#EF4444'; // Red
        
        factorBar.appendChild(factorBarFill);
        
        factorEl.appendChild(factorName);
        factorEl.appendChild(factorScore);
        factorEl.appendChild(factorBar);
        
        factorsContainer.appendChild(factorEl);
    });
}

function updateFinancialSummary(data) {
    // Update monthly payment
    const monthlyPaymentEl = document.getElementById('monthlyPayment');
    if (monthlyPaymentEl) {
        monthlyPaymentEl.textContent = formatCurrency(data.emi || 0);
    }
    
    // Update total interest
    const totalInterest = (data.emi * data.loan_term) - data.loan_amount;
    const totalInterestEl = document.getElementById('totalInterest');
    if (totalInterestEl) {
        totalInterestEl.textContent = formatCurrency(Math.max(0, totalInterest));
    }
    
    // Update total payment
    const totalPaymentEl = document.getElementById('totalPayment');
    if (totalPaymentEl) {
        totalPaymentEl.textContent = formatCurrency(data.emi * data.loan_term);
    }
}

// Helper function to format currency
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        maximumFractionDigits: 0
    }).format(amount);
}

// Update the gauge with the approval score
function updateGauge(score) {
    const gauge = document.getElementById('gaugeNeedle');
    const gaugeValue = document.getElementById('gaugeValue');
    
    if (!gauge || !gaugeValue) return;
    
    // Ensure score is between 0 and 100
    const normalizedScore = Math.min(100, Math.max(0, score || 0));
    
    // Calculate rotation (0° to 180°)
    const rotation = (normalizedScore / 100) * 180;
    
    // Update the gauge needle
    gauge.style.transform = `rotate(${rotation}deg)`;
    
    // Update the value display
    gaugeValue.textContent = `${normalizedScore.toFixed(1)}%`;
    
    // Update color based on score
    if (normalizedScore >= 70) {
        gaugeValue.style.color = '#10B981'; // Green
    } else if (normalizedScore >= 40) {
        gaugeValue.style.color = '#F59E0B'; // Yellow
    } else {
        gaugeValue.style.color = '#EF4444'; // Red
    }
}
            emi: decisionData.emi || 0,
            expenses: 20000,  // Default value, should be replaced with actual data
            savings: 10000   // Default value, should be replaced with actual data
        },
        commands: generateCommands(decisionData)
    };

    // Update status card
    updateStatusCard(resultData);
    
    // Render charts
    if (resultData.features.length > 0) {
        renderFeatureChart(resultData.features);
    }
    
    renderPieChart(resultData.financials);
    updateGauge(resultData.score);
    
    // Render commands
    renderCommands(resultData.commands);
}

function updateStatusCard(data) {
    const statusCard = document.getElementById('statusCard');
    const statusText = document.getElementById('statusText');
    const statusDetail = document.getElementById('statusDetail');
    
    // Reset classes
    statusText.className = 'status-text';
    statusCard.className = 'status-card';
    
    if (data.approved) {
        statusCard.classList.add('approved');
        statusText.textContent = 'Loan Status: Approved';
        statusText.classList.add('status-approved-text');
        statusDetail.textContent = `Congratulations! Your application has been approved with a score of ${data.score.toFixed(1)}%.`;
    } else {
        statusCard.classList.add('rejected');
        statusText.textContent = 'Loan Status: Rejected';
        statusText.classList.add('status-rejected-text');
        statusDetail.textContent = `Your application received a score of ${data.score.toFixed(1)}%. Please see recommendations below.`;
    }
}

function renderFeatureChart(features) {
    const container = document.getElementById('featureChart');
    if (!container) return;
    
    // Sort features by value
    const sortedFeatures = [...features].sort((a, b) => b.value - a.value);
    
    // Clear container
    container.innerHTML = '';
    
    // Create bars for each feature
    sortedFeatures.forEach(feature => {
        const row = document.createElement('div');
        row.className = 'bar-row';
        
        const label = document.createElement('div');
        label.className = 'bar-label';
        label.innerHTML = `
            <span>${feature.name}</span>
            <strong>${(feature.value * 100).toFixed(0)}%</strong>
        `;
        
        const track = document.createElement('div');
        track.className = 'bar-track';
        
        const fill = document.createElement('div');
        fill.className = `bar-fill ${feature.impact}`;
        fill.style.width = `${feature.value * 100}%`;
        
        track.appendChild(fill);
        row.appendChild(label);
        row.appendChild(track);
        container.appendChild(row);
    });
}

function renderPieChart(financials) {
    const pieChart = document.getElementById('pieChart');
    const legend = document.getElementById('pieLegend');
    if (!pieChart || !legend) return;
    
    const { income, emi, expenses, savings } = financials;
    const total = income / 12; // Monthly income
    
    const data = [
        { name: 'EMI', value: emi, color: '#2563eb' },
        { name: 'Expenses', value: expenses, color: '#eab308' },
        { name: 'Savings', value: savings, color: '#22c55e' },
        { name: 'Remaining', value: total - emi - expenses - savings, color: '#e5e7eb' }
    ];
    
    // Clear previous content
    pieChart.innerHTML = '';
    legend.innerHTML = '';
    
    // Create SVG for pie chart
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 200 200');
    svg.setAttribute('width', '100%');
    svg.setAttribute('height', '100%');
    
    let cumulativePercent = 0;
    
    data.forEach(item => {
        // Skip if value is 0 or negative
        if (item.value <= 0) return;
        
        // Calculate start and end angles
        const startAngle = cumulativePercent * 360;
        const percent = item.value / total;
        const endAngle = (cumulativePercent + percent) * 360;
        
        // Create path for each segment
        const startRad = (startAngle - 90) * (Math.PI / 180);
        const endRad = (endAngle - 90) * (Math.PI / 180);
        
        const x1 = 100 + Math.cos(startRad) * 100;
        const y1 = 100 + Math.sin(startRad) * 100;
        const x2 = 100 + Math.cos(endRad) * 100;
        const y2 = 100 + Math.sin(endRad) * 100;
        
        const largeArcFlag = percent > 0.5 ? 1 : 0;
        
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', `M100,100 L${x1},${y1} A100,100 0 ${largeArcFlag},1 ${x2},${y2} Z`);
        path.setAttribute('fill', item.color);
        path.setAttribute('stroke', 'white');
        path.setAttribute('stroke-width', '2');
        
        svg.appendChild(path);
        
        // Add to legend
        const li = document.createElement('li');
        li.innerHTML = `
            <span class="dot" style="background: ${item.color}"></span>
            <span>${item.name}: ₹${item.value.toLocaleString()}</span>
        `;
        legend.appendChild(li);
        
        cumulativePercent += percent;
    });
    
    pieChart.appendChild(svg);
}

function updateGauge(score) {
    const gauge = document.getElementById('gaugeNeedle');
    const gaugeValue = document.getElementById('gaugeValue');
    const gaugeContainer = document.querySelector('.gauge');
    
    if (!gauge || !gaugeValue) return;
    
    // Update value display
    gaugeValue.textContent = `${score.toFixed(1)}%`;
    
    // Set needle rotation (0-180 degrees)
    const rotation = (score / 100) * 180;
    gauge.style.transform = `rotate(${rotation}deg)`;
    
    // Update gauge color based on score
    if (score < 40) {
        gaugeContainer.classList.add('rejected');
        gaugeContainer.classList.remove('approved');
    } else {
    // Check if jsPDF is available
    if (typeof jspdf === 'undefined') {
        console.error('jsPDF is not loaded');
        alert('PDF generation is not available. Please try again later.');
        return;
    }
    
    try {
        // Create a new PDF document
        const { jsPDF } = window.jspdf;
        const doc = new jsPDF();
        
        // Add title
        doc.setFontSize(22);
        doc.setTextColor(37, 99, 235);
        doc.text('Loan Application Results', 20, 30);
        
        // Add status
        doc.setFontSize(16);
        doc.setTextColor(0, 0, 0);
        const status = document.getElementById('statusText').textContent;
        doc.text(`Status: ${status}`, 20, 50);
        
        // Add score
        const score = document.getElementById('gaugeValue').textContent;
        doc.text(`Approval Score: ${score}`, 20, 65);
        
        // Add date
        const today = new Date();
        doc.text(`Report Date: ${today.toLocaleDateString()}`, 20, 80);
        
        // Add a line
        doc.setDrawColor(200, 200, 200);
        doc.line(20, 90, 190, 90);
        
        // Add feature importance
        doc.setFontSize(14);
        doc.setTextColor(37, 99, 235);
        doc.text('Key Factors', 20, 105);
        
        doc.setFontSize(10);
        doc.setTextColor(0, 0, 0);
        
        const features = [
            'Credit Score: 85%',
            'Income Stability: 72%',
            'Debt-to-Income: 65%',
            'Loan Amount: 42%',
            'Employment History: 88%'
        ];
        
        features.forEach((feature, index) => {
            doc.text(`• ${feature}`, 25, 120 + (index * 7));
        });
        
        // Add recommendations
        doc.setFontSize(14);
        doc.setTextColor(37, 99, 235);
        doc.text('Recommendations', 20, 165);
        
        doc.setFontSize(10);
        doc.setTextColor(0, 0, 0);
        
        const recommendations = [
            'Maintain your credit score above 750',
            'Keep your debt-to-income ratio below 40%',
            'Consider a co-applicant if needed',
            'Review your credit report for errors',
            'Avoid applying for new credit soon'
        ];
        
        recommendations.forEach((rec, index) => {
            doc.text(`• ${rec}`, 25, 180 + (index * 7));
        });
        
        // Add footer
        doc.setFontSize(8);
        doc.setTextColor(150, 150, 150);
        doc.text('This is an auto-generated report. For official documents, please contact our support.', 20, 280);
        
        // Save the PDF
        doc.save(`loan_decision_${today.getTime()}.pdf`);
        
    } catch (error) {
        console.error('Error generating PDF:', error);
        alert('Failed to generate PDF. Please try again later.');
    }
}

function setupChatbot() {
    const chatbotToggle = document.getElementById('chatbotToggle');
    const chatbotWindow = document.getElementById('chatbotWindow');
    const chatbotClose = document.getElementById('chatbotClose');
    const chatbotMessages = document.getElementById('chatbotMessages');
    const chatbotInput = document.getElementById('chatbotInput');
    const chatbotSend = document.getElementById('chatbotSend');
    const suggestionBtns = document.querySelectorAll('.suggestion-btn');

    if (!chatbotToggle || !chatbotWindow) return;

    chatbotToggle.addEventListener('click', () => {
        chatbotWindow.classList.toggle('active');
    });

    if (chatbotClose) {
        chatbotClose.addEventListener('click', () => {
            chatbotWindow.classList.remove('active');
        });
    }

    if (suggestionBtns.length > 0) {
        suggestionBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                const question = btn.getAttribute('data-question');
                sendMessage(question);
            });
        });
    }

    if (chatbotSend) {
        chatbotSend.addEventListener('click', () => {
            const message = chatbotInput.value.trim();
            if (message) {
                sendMessage(message);
                chatbotInput.value = '';
            }
        });
    }

    if (chatbotInput) {
        chatbotInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                const message = chatbotInput.value.trim();
                if (message) {
                    sendMessage(message);
                    chatbotInput.value = '';
                }
            }
        });
    }

    function sendMessage(message) {
        if (!chatbotMessages) return;
        
        const userMessageDiv = document.createElement('div');
        userMessageDiv.className = 'chat-message user-message';
        userMessageDiv.innerHTML = `
            <div class="message-content">
                <p>${message}</p>
            </div>
        `;
        chatbotMessages.appendChild(userMessageDiv);
        chatbotMessages.scrollTop = chatbotMessages.scrollHeight;

        // Simulate bot response after a short delay
        setTimeout(() => {
            const botResponse = getBotResponse(message);
        const botMessageDiv = document.createElement('div');
        botMessageDiv.className = 'chat-message bot-message';
        botMessageDiv.innerHTML = `
            <div class="message-content">
                <p>${botResponse}</p>
            </div>
        `;
            chatbotMessages.appendChild(botMessageDiv);
            chatbotMessages.scrollTop = chatbotMessages.scrollHeight;
        }, 1000);
    }

    function getBotResponse(message) {
        const lowerMessage = message.toLowerCase();
        
        if (lowerMessage.includes('reject') || lowerMessage.includes('denied') || lowerMessage.includes('not approved')) {
            return "Loan rejections can occur due to low credit score, insufficient income, high debt-to-income ratio, or incomplete documentation. Would you like specific guidance on any of these factors?";
        } else if (lowerMessage.includes('improve') || lowerMessage.includes('chance')) {
            return "To improve your chances: 1) Maintain a credit score above 700, 2) Keep debt-to-income ratio below 40%, 3) Provide complete documentation, 4) Have stable employment history, and 5) Consider a co-applicant if needed.";
        } else if (lowerMessage.includes('credit score') || lowerMessage.includes('fico')) {
            return "A credit score is a numerical representation of your creditworthiness, typically ranging from 300-850. It's based on your payment history, credit utilization, length of credit history, types of credit, and recent inquiries. Higher scores improve loan approval chances.";
        } else if (lowerMessage.includes('next') || lowerMessage.includes('step')) {
            return "Next steps in the loan process: 1) Review your loan terms, 2) Submit any requested documents, 3) Wait for final approval, 4) Sign the loan agreement, and 5) Receive funds. Would you like more details on any of these steps?";
        } else if (lowerMessage.includes('thank') || lowerMessage.includes('thanks')) {
            return "You're welcome! Is there anything else I can help you with regarding your loan application?";
        } else if (lowerMessage.includes('hello') || lowerMessage.includes('hi') || lowerMessage === 'hey') {
            return "Hello! I'm your loan assistant. How can I help you with your loan application today?";
        } else {
            return "I'm here to help with loan-related questions! You can ask about your application status, credit scores, approval requirements, or any other loan-related topics.";
        }
    }
}
