/**
 * Grant Genius - Frontend Application Logic
 */

document.addEventListener('DOMContentLoaded', () => {
    // --- State ---
    let agencies = [];
    let currentStep = 1;
    const totalSteps = 3;
    let generatedProposal = null;

    // --- DOM Elements ---
    // Views
    const views = {
        dashboard: document.getElementById('view-dashboard'),
        wizard: document.getElementById('view-wizard'),
        loading: document.getElementById('view-loading'),
        result: document.getElementById('view-result')
    };

    // Navigation
    const btnNewProposal = document.getElementById('btn-new-proposal');
    const btnStartWizard = document.getElementById('btn-start-wizard');
    const btnAbout = document.getElementById('btn-about');

    // Wizard
    const form = document.getElementById('proposal-form');
    const agencyGrid = document.getElementById('agency-grid');
    const agencyInput = document.getElementById('agency_id');
    const btnNext = document.getElementById('btn-next');
    const btnPrev = document.getElementById('btn-prev');
    const btnSubmit = document.getElementById('btn-submit');
    const steps = document.querySelectorAll('.step');
    const formSteps = document.querySelectorAll('.form-step');

    // Results
    const btnCopy = document.getElementById('btn-copy');
    const btnExport = document.getElementById('btn-export');

    // --- Initialization ---
    init();

    async function init() {
        showView('dashboard');
        setupEventListeners();
        await fetchAgencies();
    }

    // --- Core Functions ---
    
    function showView(viewId) {
        Object.values(views).forEach(v => {
            v.classList.remove('active-view');
            // Slight delay before hiding completely to allow fade out if needed
            setTimeout(() => {
                if (!v.classList.contains('active-view')) {
                    v.style.display = 'none';
                }
            }, 500);
        });

        const target = views[viewId];
        target.style.display = 'block';
        // Need a tiny reflow delay to trigger CSS transition
        setTimeout(() => {
            target.classList.add('active-view');
        }, 10);
    }

    async function fetchAgencies() {
        try {
            const res = await fetch('/api/agencies');
            const data = await res.json();
            if (data.success) {
                agencies = data.agencies;
                renderAgencyGrid();
            } else {
                showToast('Failed to load agencies', 'error');
            }
        } catch (err) {
            console.error(err);
            agencyGrid.innerHTML = '<p style="color:var(--danger)">Error loading agencies. Is the backend running?</p>';
        }
    }

    function renderAgencyGrid() {
        agencyGrid.innerHTML = '';
        agencies.forEach(agency => {
            const card = document.createElement('div');
            card.className = 'agency-card glass-card';
            card.dataset.id = agency.id;
            card.innerHTML = `
                <div class="agency-logo">${agency.logo}</div>
                <h4 style="color: ${agency.color}">${agency.name}</h4>
            `;
            
            card.addEventListener('click', () => {
                document.querySelectorAll('.agency-card').forEach(c => c.classList.remove('selected'));
                card.classList.add('selected');
                agencyInput.value = agency.id;
                validateStep();
            });

            agencyGrid.appendChild(card);
        });
    }

    // --- Wizard Navigation ---

    function updateWizardUI() {
        // Form Steps
        formSteps.forEach((step, idx) => {
            if (idx + 1 === currentStep) {
                step.style.display = 'block';
                setTimeout(() => step.classList.add('active-step'), 10);
            } else {
                step.classList.remove('active-step');
                step.style.display = 'none';
            }
        });

        // Stepper UI
        steps.forEach((step, idx) => {
            const num = idx + 1;
            step.className = 'step'; // Reset
            if (num < currentStep) step.classList.add('completed');
            if (num === currentStep) step.classList.add('active');
        });

        // Buttons
        btnPrev.disabled = currentStep === 1;
        
        if (currentStep === totalSteps) {
            btnNext.classList.add('hidden');
            btnSubmit.classList.remove('hidden');
        } else {
            btnNext.classList.remove('hidden');
            btnSubmit.classList.add('hidden');
        }

        validateStep();
    }

    function validateStep() {
        let valid = true;
        if (currentStep === 1) {
            valid = agencyInput.value !== '';
        } else {
            const inputs = formSteps[currentStep - 1].querySelectorAll('input[required], textarea[required]');
            inputs.forEach(input => {
                if (!input.value.trim()) valid = false;
            });
        }
        
        btnNext.disabled = !valid;
        btnSubmit.disabled = !valid;
        return valid;
    }

    // --- Generation & Results ---

    async function handleGenerateProposal() {
        if (!validateStep()) {
            showToast('Please fill in all required fields.', 'error');
            return;
        }

        // Collect Form Data
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());

        // Show Loading
        showView('loading');
        simulateLoadingProgress();

        try {
            const res = await fetch('/api/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });
            
            const result = await res.json();
            
            if (result.success) {
                generatedProposal = result.proposal;
                setTimeout(() => {
                    renderResult(generatedProposal);
                    showView('result');
                }, 2000); // Artificial delay to let the loading animation play out
            } else {
                showToast(result.error || 'Generation failed', 'error');
                showView('wizard');
            }
        } catch (err) {
            console.error(err);
            showToast('Network error during generation', 'error');
            showView('wizard');
        }
    }

    function simulateLoadingProgress() {
        const fill = document.querySelector('.progress-fill');
        const status = document.getElementById('loading-status');
        const messages = [
            'Analyzing agency strategic priorities...',
            'Mapping project objectives to keywords...',
            'Structuring proposal narrative...',
            'Applying agency-specific tone and emphasis...',
            'Finalizing document formatting...'
        ];
        
        let progress = 0;
        let msgIdx = 0;
        
        fill.style.width = '0%';
        
        const interval = setInterval(() => {
            progress += Math.random() * 15;
            if (progress >= 100) {
                progress = 100;
                clearInterval(interval);
            }
            fill.style.width = `${progress}%`;
            
            if (progress > (msgIdx + 1) * 20 && msgIdx < messages.length - 1) {
                msgIdx++;
                status.innerText = messages[msgIdx];
            }
        }, 300);
    }

    function renderResult(data) {
        // 1. Render Document
        const c = document.getElementById('proposal-content');
        c.innerHTML = `
            <h1>${data.title}</h1>
            <div class="proposal-meta">
                <p><strong>Principal Investigator:</strong> ${data.pi_name}</p>
                <p><strong>Organization:</strong> ${data.organization}</p>
                <p><strong>Target Agency:</strong> ${data.agency.name}</p>
                <p><em>Generated: ${new Date(data.generated_at).toLocaleDateString()}</em></p>
            </div>
        `;

        data.sections.forEach(sec => {
            c.innerHTML += `
                <div class="proposal-section">
                    <h2>${sec.title}</h2>
                    <p>${sec.body}</p>
                </div>
            `;
        });

        // 2. Render Sidebar Info
        document.getElementById('result-agency-header').innerHTML = `
            <div class="logo">${data.agency.logo}</div>
            <h4 style="color: ${data.agency.color}">${data.agency.id.toUpperCase()} Proposal</h4>
        `;

        // 3. Render Score
        const scoreElem = document.getElementById('result-score');
        const circlePath = document.getElementById('score-path');
        const score = data.alignment_score;
        
        // Update color based on score
        let color = 'var(--danger)';
        if (score > 40) color = 'var(--warning)';
        if (score > 70) color = 'var(--success)';
        
        scoreElem.innerText = score;
        scoreElem.style.color = color;
        circlePath.style.stroke = color;
        // Stroke dasharray format: "value, 100" where value is percentage
        circlePath.style.strokeDasharray = `${score}, 100`;

        // 4. Render Tips
        const tipsContainer = document.getElementById('result-tips');
        tipsContainer.innerHTML = '';
        data.alignment_tips.forEach(tip => {
            tipsContainer.innerHTML += `<li>${tip}</li>`;
        });
    }

    // --- Formating & Export ---
    
    function copyToClipboard() {
        if (!generatedProposal) return;
        
        let text = `${generatedProposal.title}\n\n`;
        text += `PI: ${generatedProposal.pi_name} | Org: ${generatedProposal.organization}\n`;
        text += `Agency: ${generatedProposal.agency.name}\n`;
        text += `==========================================================\n\n`;
        
        generatedProposal.sections.forEach(sec => {
            text += `${sec.title}\n`;
            text += `-`.repeat(sec.title.length) + `\n`;
            text += `${sec.body}\n\n`;
        });

        navigator.clipboard.writeText(text).then(() => {
            showToast('Proposal copied to clipboard!');
        }).catch(err => {
            console.error('Copy failed', err);
            showToast('Failed to copy', 'error');
        });
    }

    function exportTxt() {
        if (!generatedProposal) return;
        
        let text = `${generatedProposal.title}\n\n`;
        generatedProposal.sections.forEach(sec => {
            text += `${sec.title}\n`;
            text += `-`.repeat(sec.title.length) + `\n`;
            text += `${sec.body}\n\n`;
        });

        const blob = new Blob([text], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        const filename = generatedProposal.title.toLowerCase().replace(/[^a-z0-9]/g, '_') + '.txt';
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }

    // --- Utilities ---

    function showToast(msg, type = 'info') {
        const toast = document.getElementById('toast');
        const span = document.getElementById('toast-msg');
        
        span.innerText = msg;
        if (type === 'error') {
            toast.style.background = 'var(--danger)';
        } else {
            toast.style.background = 'var(--primary)';
        }

        toast.classList.add('show');
        setTimeout(() => {
            toast.classList.remove('show');
        }, 3000);
    }

    // --- Event Listeners ---
    function setupEventListeners() {
        btnNewProposal.addEventListener('click', () => {
            currentStep = 1;
            form.reset();
            document.querySelectorAll('.agency-card').forEach(c => c.classList.remove('selected'));
            agencyInput.value = '';
            updateWizardUI();
            showView('wizard');
        });

        btnStartWizard.addEventListener('click', () => {
            currentStep = 1;
            updateWizardUI();
            showView('wizard');
        });

        btnNext.addEventListener('click', () => {
            if (validateStep() && currentStep < totalSteps) {
                currentStep++;
                updateWizardUI();
            }
        });

        btnPrev.addEventListener('click', () => {
            if (currentStep > 1) {
                currentStep--;
                updateWizardUI();
            }
        });

        btnSubmit.addEventListener('click', handleGenerateProposal);

        // Real-time validation for form fields
        form.addEventListener('input', validateStep);

        // Result Actions
        btnCopy.addEventListener('click', copyToClipboard);
        btnExport.addEventListener('click', exportTxt);
    }
});
