// Charts JavaScript for Bank Loan System
window.loanCharts = {
    init: function() {
        console.log('Charts initialized');
        
        // Initialize factors chart if data exists
        const factorsData = document.getElementById('factorsData');
        if (factorsData) {
            try {
                const factors = JSON.parse(factorsData.textContent);
                this.createFactorsChart(factors);
            } catch (e) {
                console.error('Error parsing factors data:', e);
            }
        }
        
        // Initialize income breakdown chart
        const monthlyIncome = document.getElementById('monthlyIncome');
        const monthlyEMI = document.getElementById('monthlyEMI');
        if (monthlyIncome && monthlyEMI) {
            try {
                const income = parseFloat(monthlyIncome.textContent);
                const emi = parseFloat(monthlyEMI.textContent);
                this.createIncomeChart(income, emi);
            } catch (e) {
                console.error('Error creating income chart:', e);
            }
        }
    },
    
    createFactorsChart: function(factors) {
        const ctx = document.getElementById('factorsChart');
        if (!ctx) return;
        
        if (typeof Chart === 'undefined') {
            console.error('Chart.js not loaded');
            return;
        }
        
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: Object.keys(factors),
                datasets: [{
                    label: 'Score (%)',
                    data: Object.values(factors),
                    backgroundColor: ['#3498db', '#2ecc71', '#e74c3c', '#f39c12', '#9b59b6']
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                }
            }
        });
    },
    
    createIncomeChart: function(income, emi) {
        const ctx = document.getElementById('incomeBreakdownChart');
        if (!ctx) return;
        
        if (typeof Chart === 'undefined') {
            console.error('Chart.js not loaded');
            return;
        }
        
        const otherExpenses = income * 0.6;
        const savings = Math.max(0, income * 0.4 - emi);
        
        new Chart(ctx, {
            type: 'pie',
            data: {
                labels: ['Other Expenses', 'EMI Payment', 'Savings'],
                datasets: [{
                    data: [otherExpenses, emi, savings],
                    backgroundColor: ['#ff9999', '#66b3ff', '#99ff99']
                }]
            },
            options: {
                responsive: true
            }
        });
    }
};
