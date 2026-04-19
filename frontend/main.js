document.addEventListener('DOMContentLoaded', () => {
    // --- UI ELEMENTS ---
    const chatForm = document.getElementById('chat-form');
    const chatInput = document.getElementById('chat-input');
    const chatHistory = document.getElementById('chat-history');
    const sendButton = document.getElementById('send-button');
    const suggestionChips = document.querySelectorAll('.suggestion-chip');
    const navItems = document.querySelectorAll('.nav-item');
    const viewSections = document.querySelectorAll('.view-section');

    // --- CHART INSTANCES ---
    let gaugeChart = null;
    let radarChart = null;
    let driversChart = null;
    let mapData = [];
    let diseases = [];
    let years = [];
    let globalFilters = {
        disease: 'Malaria',
        year: 2024
    };

    // --- INITIALIZATION ---
    if (typeof marked !== 'undefined') {
        marked.setOptions({ breaks: true, gfm: true });
    }

    // --- NAVIGATION LOGIC ---
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const targetView = item.getAttribute('data-view');

            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');

            viewSections.forEach(view => view.classList.remove('active'));
            document.getElementById(`${targetView}-view`).classList.add('active');

            if (targetView === 'dashboard') {
                setTimeout(initDashboard, 100);
            }
        });
    });

    // --- CHAT LOGIC ---
    async function handleSendMessage(message) {
        if (!message) return;
        addMessage(message, true);
        chatInput.value = '';
        sendButton.disabled = true;
        chatInput.disabled = true;
        const typingIndicator = addTypingIndicator();

        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: message })
            });
            const data = await response.json();
            removeTypingIndicator();
            if (response.ok) {
                setTimeout(() => addMessage(data.response), 300);
            } else {
                addMessage("Sorry, I encountered an error communicating with the server.", false);
            }
        } catch (error) {
            console.error("Error:", error);
            removeTypingIndicator();
            addMessage("⚠️ Cannot reach the server. Make sure the backend is running.", false);
        } finally {
            sendButton.disabled = false;
            chatInput.disabled = false;
            chatInput.focus();
        }
    }

    chatForm.addEventListener('submit', (e) => {
        e.preventDefault();
        handleSendMessage(chatInput.value.trim());
    });

    chatInput.addEventListener('input', () => {
        sendButton.disabled = chatInput.value.trim() === '';
    });

    suggestionChips.forEach(chip => {
        chip.addEventListener('click', () => handleSendMessage(chip.textContent));
    });

    // --- DASHBOARD CORE LOGIC ---
    async function initDashboard() {
        // Initialize Charts once if they don't exist
        if (!gaugeChart) initGauge();
        if (!radarChart) initRadar();
        if (!driversChart) fetchFeatureImportance();
        if (diseases.length === 0) await fetchMetadata();

        // Setup global listener
        document.getElementById('global-disease-sel').addEventListener('change', (e) => {
            globalFilters.disease = e.target.value;
            updateAllAnalyses();
        });
        document.getElementById('global-year-sel').addEventListener('change', (e) => {
            globalFilters.year = parseInt(e.target.value);
            updateAllAnalyses();
        });

        updateAllAnalyses();
    }

    async function updateAllAnalyses() {
        updateSandboxPrediction();
        fetchMapData();
        updatePersonaRisk();
        fetchFeatureImportance();
    }

    async function fetchMetadata() {
        try {
            const [dResp, yResp] = await Promise.all([
                fetch('/api/diseases'),
                fetch('/api/years')
            ]);
            diseases = await dResp.json();
            years = await yResp.json();

            populateDropdowns();
        } catch (e) {
            console.error("Metadata fetch failed", e);
        }
    }

    function populateDropdowns() {
        const dSel = document.getElementById('global-disease-sel');
        const ySel = document.getElementById('global-year-sel');

        if (dSel) {
            dSel.innerHTML = diseases.map(d => `<option value="${d}">${d === globalFilters.disease ? 'selected' : ''}>${d}</option>`).join('');
            dSel.value = globalFilters.disease;
        }
        if (ySel) {
            ySel.innerHTML = years.map(y => `<option value="${y}" ${y === globalFilters.year ? 'selected' : ''}>${y}</option>`).join('');
            ySel.value = globalFilters.year;
        }
    }


    // 1. What-If Sandbox Logic
    const sandboxSliders = ['access', 'doctors', 'urban', 'edu'];
    sandboxSliders.forEach(id => {
        const slider = document.getElementById(`slider-${id}`);
        const valSpan = document.getElementById(`val-${id}`);
        slider.addEventListener('input', () => {
            valSpan.textContent = slider.value;
            debouncedSandboxUpdate();
        });
    });

    let sandboxTimeout = null;
    function debouncedSandboxUpdate() {
        clearTimeout(sandboxTimeout);
        sandboxTimeout = setTimeout(updateSandboxPrediction, 300);
    }

    async function updateSandboxPrediction() {
        const features = {
            'Country': 'USA',
            'Year': globalFilters.year, // Using global filter
            'Disease Name': globalFilters.disease, // Using global filter
            'Disease Category': 'Infectious',
            'Age Group': '36-60',
            'Gender': 'Female',
            'Treatment Type': 'Medication',
            'Availability of Vaccines/Treatment': 'Yes',
            'Prevalence Rate (%)': 1.5,
            'Mortality Rate (%)': 0.2,
            'Healthcare Access (%)': parseFloat(document.getElementById('slider-access').value),
            'Doctors per 1000': parseFloat(document.getElementById('slider-doctors').value),
            'Urbanization Rate (%)': parseFloat(document.getElementById('slider-urban').value),
            'Education Index': parseFloat(document.getElementById('slider-edu').value)
        };

        try {
            const resp = await fetch('/api/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ features })
            });
            const data = await resp.json();
            if (resp.ok) {
                updateGauge(data.recovery_rate); // Use Recovery Rate for the Gauge
            }
        } catch (e) {
            console.error("Sandbox prediction failed", e);
        }
    }

    function initGauge() {
        const ctx = document.getElementById('gauge-mortality').getContext('2d');
        gaugeChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                datasets: [{
                    data: [80, 20],
                    backgroundColor: ['#3b82f6', '#1c202a'],
                    borderWidth: 0,
                    circumference: 180,
                    rotation: 270,
                }]
            },
            options: {
                aspectRatio: 2,
                cutout: '80%',
                plugins: { legend: { display: false }, tooltip: { enabled: false } }
            }
        });
    }

    function updateGauge(val) {
        if (!gaugeChart) return;
        gaugeChart.data.datasets[0].data = [val, 100 - val];
        gaugeChart.update();
    }

    // 2. Geospatial Globe Logic
    async function fetchMapData() {
        try {
            const resp = await fetch(`/api/map_data?disease=${encodeURIComponent(globalFilters.disease)}&year=${globalFilters.year}`);
            mapData = await resp.json();
            renderGlobe();
        } catch (e) {
            console.error("Map data fetch failed", e);
        }
    }

    function renderGlobe() {
        if (!document.getElementById('risk-globe-container')) return;
        const filtered = mapData; // Already filtered by API
        const countries = filtered.map(d => d.Country);
        const risks = filtered.map(d => d['Incidence Rate (%)']);

        const data = [{
            type: 'choropleth',
            locationmode: 'country names',
            locations: countries,
            z: risks,
            text: countries,
            colorscale: [
                [0, 'rgba(59, 130, 246, 0.8)'],
                [1, 'rgba(239, 68, 68, 0.8)']
            ],
            autocolorscale: false,
            reversescale: false,
            marker: { line: { color: 'rgba(255,255,255,0.2)', width: 0.5 } },
            colorbar: { thickness: 10, len: 0.5, tickfont: { color: '#9ba1a6' } },
        }];

        const layout = {
            geo: {
                projection: { type: 'orthographic' },
                bgcolor: 'rgba(0,0,0,0)',
                showocean: true,
                oceancolor: 'rgba(10, 25, 47, 0.6)',
                showland: true,
                landcolor: '#1c202a',
                showcountries: true,
                countrycolor: '#2e3440',
                lakecolor: 'rgba(10, 25, 47, 0.6)',
                showlakes: true,
                resolution: 50
            },
            margin: { l: 0, r: 0, t: 0, b: 0 },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            autosize: true
        };

        const config = {
            responsive: true,
            displayModeBar: false,
            scrollZoom: false
        };

        Plotly.newPlot('risk-globe-container', data, layout, config);
    }

    // 3. Persona Radar Logic
    const ageSel = document.getElementById('sel-age');
    const genderSel = document.getElementById('sel-gender');

    if (ageSel) ageSel.addEventListener('change', updatePersonaRisk);
    if (genderSel) genderSel.addEventListener('change', updatePersonaRisk);

    function initRadar() {
        const canvas = document.getElementById('radar-risk');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        radarChart = new Chart(ctx, {
            type: 'radar',
            data: {
                labels: ['Incidence', 'Cost', 'Recovery', 'Improvement', 'Risk (DALY)'],
                datasets: [{
                    label: 'Predicted Risk Profile',
                    data: [20, 40, 60, 30, 10], // Init with dummy values so it's visible
                    backgroundColor: 'rgba(59, 130, 246, 0.3)',
                    borderColor: '#3b82f6',
                    pointBackgroundColor: '#3b82f6',
                    borderWidth: 2
                }]
            },
            options: {
                maintainAspectRatio: false,
                scales: {
                    r: {
                        angleLines: { color: 'rgba(255,255,255,0.1)' },
                        grid: { color: 'rgba(255,255,255,0.1)' },
                        pointLabels: { color: '#9ba1a6', font: { size: 10 } },
                        ticks: { display: false, stepSize: 20 },
                        suggestedMin: 0,
                        suggestedMax: 100
                    }
                },
                plugins: { legend: { display: false } }
            }
        });
    }

    async function updatePersonaRisk() {
        const features = {
            'Country': 'USA',
            'Year': globalFilters.year,
            'Disease Name': globalFilters.disease,
            'Disease Category': 'Infectious',
            'Age Group': ageSel.value,
            'Gender': genderSel.value,
            'Treatment Type': 'Medication',
            'Availability of Vaccines/Treatment': 'Yes',
            'Prevalence Rate (%)': 1.5, 'Mortality Rate (%)': 0.2,
            'Healthcare Access (%)': 80, 'Doctors per 1000': 2.5,
            'Education Index': 0.8, 'Urbanization Rate (%)': 75
        };

        console.log("Updating Persona Risk with features:", features);

        try {
            const resp = await fetch('/api/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ features })
            });
            const data = await resp.json();
            console.log("Persona Prediction received:", data);

            if (resp.ok) {
                // Normalize for Radar (roughly scale target ranges to 0-100)
                const radarData = [
                    (data.incidence_rate || 0) * 10,
                    (data.expected_cost || 0) / 250,
                    (data.recovery_rate || 0),
                    (data.improvement || 0) * 10,
                    (data.dalys || 0) * 10
                ];
                radarChart.data.datasets[0].data = radarData;
                radarChart.update();

                const alertBox = document.getElementById('persona-alert');
                if (data.dalys > 8.0) {
                    alertBox.textContent = "High-Priority Outreach Target";
                    alertBox.classList.add('high');
                } else {
                    alertBox.textContent = "Low Risk Demographic";
                    alertBox.classList.remove('high');
                }
            }
        } catch (e) { console.error(e); }
    }

    // 4. Feature Importance Logic
    async function fetchFeatureImportance() {
        try {
            const resp = await fetch('/api/feature_importance');
            const data = await resp.json();
            if (resp.ok) {
                renderDriversChart(data);
                const topFeature = Object.keys(data)[0];
                const secondFeature = Object.keys(data)[1];
                const ratio = (data[topFeature] / data[secondFeature]).toFixed(1);
                document.getElementById('driver-insight').innerHTML = `
                    Our model found that <strong>${topFeature}</strong> is the most critical driver of disease outcomes, 
                    with a <strong>${ratio}x</strong> stronger impact than ${secondFeature} in this region.
                `;
            }
        } catch (e) { console.error(e); }
    }

    function renderDriversChart(data) {
        const labels = Object.keys(data).slice(0, 7);
        const values = Object.values(data).slice(0, 7);
        const ctx = document.getElementById('bar-drivers').getContext('2d');
        driversChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Feature Importance',
                    data: values,
                    backgroundColor: 'rgba(59, 130, 246, 0.6)',
                    borderRadius: 6
                }]
            },
            options: {
                indexAxis: 'y',
                plugins: { legend: { display: false } },
                scales: {
                    x: { grid: { display: false }, ticks: { display: false } },
                    y: { grid: { display: false }, ticks: { color: '#9ba1a6' } }
                }
            }
        });
    }

    // --- HELPERS ---
    function addMessage(content, isUser = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isUser ? 'user-message' : 'assistant-message'}`;
        let formattedContent = content;
        if (!isUser && typeof marked !== 'undefined') {
            formattedContent = marked.parse(content);
        } else if (!isUser) {
            formattedContent = content.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
            formattedContent = `<p>${formattedContent}</p>`;
        } else {
            formattedContent = `<p>${content}</p>`;
        }
        messageDiv.innerHTML = `
            <div class="message-avatar">${isUser ? getUserAvatar() : getBotAvatar()}</div>
            <div class="message-content">${formattedContent}</div>
        `;
        chatHistory.appendChild(messageDiv);
        scrollToBottom();
        return messageDiv;
    }

    function addTypingIndicator() {
        const indicator = document.createElement('div');
        indicator.className = 'message assistant-message typing-indicator-container';
        indicator.id = 'typing-indicator';
        indicator.innerHTML = `
            <div class="message-avatar">${getBotAvatar()}</div>
            <div class="message-content" style="padding: 12px 20px;">
                <div class="typing-indicator"><div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div></div>
            </div>
        `;
        chatHistory.appendChild(indicator);
        scrollToBottom();
        return indicator;
    }

    function removeTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) indicator.remove();
    }

    function scrollToBottom() { chatHistory.scrollTop = chatHistory.scrollHeight; }
    const getUserAvatar = () => '<i class="fa-solid fa-user"></i>';
    const getBotAvatar = () => '<i class="fa-solid fa-robot"></i>';

    // Handle Resize
    window.addEventListener('resize', () => {
        if (gaugeChart) gaugeChart.resize();
        if (radarChart) radarChart.resize();
        if (driversChart) driversChart.resize();
        const globeContainer = document.getElementById('risk-globe-container');
        if (globeContainer && globeContainer.innerHTML !== "") {
            Plotly.Plots.resize(globeContainer);
        }
    });

    // --- ADMIN LOGIN LOGIC ---
    const adminBtn = document.getElementById('admin-login-btn');
    const loginModal = document.getElementById('login-modal');
    const closeBtn = document.getElementById('close-modal');
    const loginForm = document.getElementById('admin-login-form');
    const loginError = document.getElementById('login-error');
    const originalFormHTML = loginForm ? loginForm.innerHTML : '';

    if (adminBtn && loginModal) {
        adminBtn.addEventListener('click', () => {
            loginModal.style.display = 'flex';
        });

        closeBtn.addEventListener('click', () => {
            loginModal.style.display = 'none';
        });

        window.addEventListener('click', (e) => {
            if (e.target === loginModal) {
                loginModal.style.display = 'none';
            }
        });

        loginForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const user = document.getElementById('admin-user').value;
            const pass = document.getElementById('admin-pass').value;

            // FAKE HARDCODED LOGIN VALIDATION
            if (user === 'admin' && pass === 'password123') {
                loginError.style.display = 'none';
                loginForm.innerHTML = '<p style="text-align:center; color:#10b981; font-weight:600;">Authenticating... Redirecting to Research Environment</p>';

                setTimeout(() => {
                    window.open("https://colab.research.google.com/drive/1jMjUpe1BcmpkwzBDIENdMRbOKz_b8ZLG#scrollTo=8wXpR8qtcUgE", "_blank");
                    // Optionally reset the form/close modal after opening new tab
                    loginModal.style.display = 'none';
                    if (loginForm) {
                        loginForm.reset();
                        loginForm.innerHTML = originalFormHTML;
                        attachLoginFormListener(); // Re-attach listener after innerHTML change
                    }
                }, 1500);
            } else {
                loginError.textContent = "Invalid credentials. Unauthorized access restricted.";
                loginError.style.display = 'block';

                // Shake effect on error
                const modalContent = loginModal.querySelector('.modal-content');
                if (modalContent) {
                    modalContent.style.animation = 'none';
                    setTimeout(() => {
                        modalContent.style.animation = 'shake 0.4s ease';
                    }, 10);
                }
            }
        });
    }

    function attachLoginFormListener() {
        const newForm = document.getElementById('admin-login-form');
        if (newForm) {
            newForm.addEventListener('submit', handleLoginSubmit);
        }
    }

    // Refactor the login submit logic into a reusable function
    function handleLoginSubmit(e) {
        e.preventDefault();
        const user = document.getElementById('admin-user').value;
        const pass = document.getElementById('admin-pass').value;
        const loginForm = document.getElementById('admin-login-form');
        const loginError = document.getElementById('login-error');
        const loginModal = document.getElementById('login-modal');

        if (user === 'admin' && pass === 'password123') {
            loginError.style.display = 'none';
            loginForm.innerHTML = '<p style="text-align:center; color:#10b981; font-weight:600; padding: 20px;">Authenticating... Redirecting to Research Environment</p>';

            setTimeout(() => {
                window.open("https://colab.research.google.com/drive/1jMjUpe1BcmpkwzBDIENdMRbOKz_b8ZLG#scrollTo=8wXpR8qtcUgE", "_blank");
                loginModal.style.display = 'none';
                loginForm.innerHTML = originalFormHTML;
                attachLoginFormListener();
            }, 1500);
        } else {
            loginError.textContent = "Invalid credentials. Unauthorized access restricted.";
            loginError.style.display = 'block';
            const modalContent = loginModal.querySelector('.modal-content');
            if (modalContent) {
                modalContent.style.animation = 'none';
                setTimeout(() => {
                    modalContent.style.animation = 'shake 0.4s ease';
                }, 10);
            }
        }
    }
});

