/**
 * Main App Controller — Desktop Application
 * Sidebar navigation, view switching, WebSocket wiring, status bar
 */
(function() {
    'use strict';

    const dashboard = new Dashboard();
    const npuPanel = new NPUPanel();
    const thermalPanel = new ThermalPanel();
    const powerPanel = new PowerPanel();
    const processPanel = new ProcessPanel();

    // Init
    dashboard.init();
    npuPanel.init();

    // ── Sidebar Navigation ──────────────────────────────────────────
    const navBtns = document.querySelectorAll('.sidebar__btn');
    const views = document.querySelectorAll('.view');

    navBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const target = btn.dataset.view;
            navBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            views.forEach(v => v.classList.remove('view--active'));
            const viewEl = document.getElementById('view-' + target);
            if (viewEl) viewEl.classList.add('view--active');
            // Redraw charts on view switch
            setTimeout(() => dashboard.init(), 50);
        });
    });

    // ── Clock ────────────────────────────────────────────────────────
    function tick() {
        const now = new Date();
        const t = now.toLocaleTimeString('en-US', { hour12: false });
        const el = document.getElementById('sb-time');
        if (el) el.textContent = t;
    }
    tick(); setInterval(tick, 1000);

    // ── WebSocket ────────────────────────────────────────────────────
    const ws = new WebSocketManager();

    ws.on('data', (data) => {
        if (data.type !== 'state_update') return;
        dashboard.update(data);
        npuPanel.update(data);
        thermalPanel.update(data);
        powerPanel.update(data);
        processPanel.update(data);
        updateStatusBar(data);
        updatePredChart(data);
    });

    ws.on('connected', () => {
        const el = document.getElementById('connection-status');
        if (el) { el.className = 'titlebar__status connected'; }
    });
    ws.on('disconnected', () => {
        const el = document.getElementById('connection-status');
        if (el) { el.className = 'titlebar__status disconnected'; }
    });

    ws.connect();

    // ── Status Bar ───────────────────────────────────────────────────
    function updateStatusBar(data) {
        const pw = data.power || {};
        const bat = data.metrics?.battery || {};
        const npu = data.npu?.npu || {};

        setText('sb-profile', 'Profile: ' + (pw.profile_label || pw.active_profile || '--'));
        setText('sb-battery', 'Battery: ' + (bat.percent || '--') + '%');
        setText('sb-source', 'Source: ' + (bat.plugged ? 'AC' : 'Battery'));
        setText('sb-npu', 'NPU: ' + (npu.available ? 'Active' : npu.openvino_installed ? 'CPU' : 'Sim'));
        setText('sb-ws', 'WS: ' + (data.connections || 0));

        // Optimizer status in analytics view
        if (data.prediction) {
            setText('opt-strategy', pw.active_profile || '--');
            setText('opt-count', '--');
        }
    }

    // ── Predictions ──────────────────────────────────────────────────
    let lastPreds = null;

    async function fetchPreds() {
        try {
            const r = await fetch('/api/predictions');
            if (r.ok) { const j = await r.json(); lastPreds = j.predictions || []; renderPredCards(lastPreds); }
        } catch(e) {}
    }

    function updatePredChart(data) {
        const cv = document.getElementById('prediction-chart');
        if (!cv) return;
        ChartRenderer.drawPredictionChart(cv, dashboard.cpuHistory, dashboard.memHistory, lastPreds || []);
    }

    function renderPredCards(preds) {
        const c = document.getElementById('prediction-cards');
        if (!c || !preds) return;
        c.innerHTML = preds.map(p => {
            const cc = p.predicted_cpu>80?'c-red':p.predicted_cpu>60?'c-amber':'c-blue';
            return `<div class="pred-card"><div class="pred-card__time">+${p.minutes_ahead}min</div><div class="pred-card__val ${cc}">${Math.round(p.predicted_cpu)}%</div><div class="pred-card__label">CPU</div></div>`;
        }).join('');
    }

    fetchPreds();
    setInterval(fetchPreds, 15000);

    // ── Resize ───────────────────────────────────────────────────────
    let rt;
    window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => dashboard.init(), 200); });

    function setText(id, txt) { const e = document.getElementById(id); if (e) e.textContent = txt; }
})();
