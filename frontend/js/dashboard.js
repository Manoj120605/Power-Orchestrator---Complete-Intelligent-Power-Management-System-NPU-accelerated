/**
 * Dashboard Controller — Desktop App Version
 * Handles System Overview: metric strip + charts + process table
 */

class Dashboard {
    constructor() {
        this.cpuHistory = [];
        this.memHistory = [];
    }

    init() {
        this._drawMiniGauge('strip-cpu', 0, '#00B4FF');
        this._drawMiniGauge('strip-ram', 0, '#8B5CF6');
        this._drawMiniGauge('strip-disk', 0, '#22C55E');
    }

    update(data) {
        if (!data || !data.metrics) return;
        const m = data.metrics;

        // Mini gauges
        this._drawMiniGauge('strip-cpu', m.cpu.percent, this._c(m.cpu.percent));
        this._drawMiniGauge('strip-ram', m.memory.percent, this._c(m.memory.percent));
        this._drawMiniGauge('strip-disk', m.disk.percent, this._c(m.disk.percent));

        // Values
        this._t('val-cpu', Math.round(m.cpu.percent) + '%');
        this._t('val-ram', Math.round(m.memory.percent) + '%');
        this._t('val-disk', Math.round(m.disk.percent) + '%');
        this._t('val-freq', Math.round(m.cpu.freq_current) + ' MHz');
        this._t('val-ram-used', m.memory.used_gb + ' GB');
        this._t('val-net-up', m.network.send_rate_kbps + ' KB/s');
        this._t('val-net-down', m.network.recv_rate_kbps + ' KB/s');

        // Temp in strip
        if (data.thermal) {
            this._t('val-temp', data.thermal.cpu_temp.toFixed(1) + '°C');
            this._t('val-gpu-temp', data.thermal.gpu_temp.toFixed(1) + '°C');
        }

        // Badges
        this._t('cpu-badge', Math.round(m.cpu.percent) + '%');
        this._t('mem-badge', Math.round(m.memory.percent) + '%');
        if (data.thermal) this._t('temp-badge', data.thermal.cpu_temp.toFixed(1) + '°C');

        // Health
        this._updateHealth(data.health_score);

        // Charts
        this.cpuHistory = m.cpu.history || this.cpuHistory;
        this.memHistory = m.memory.history || this.memHistory;

        const cpuCanvas = document.getElementById('chart-cpu');
        if (cpuCanvas && this.cpuHistory.length > 1) {
            ChartRenderer.drawLineChart(cpuCanvas, this.cpuHistory, {
                color: '#00B4FF', minVal: 0, maxVal: 100, height: 160
            });
        }

        const memCanvas = document.getElementById('chart-mem');
        if (memCanvas && this.memHistory.length > 1) {
            ChartRenderer.drawLineChart(memCanvas, this.memHistory, {
                color: '#8B5CF6', minVal: 0, maxVal: 100, height: 160
            });
        }

        // Dashboard process table
        this._updateDashProcesses(data.processes || []);
    }

    _drawMiniGauge(id, val, color) {
        const el = document.getElementById(id);
        if (!el) return;
        const canvas = el.querySelector('canvas');
        if (!canvas) return;
        ChartRenderer.drawGauge(canvas, val, color, 'rgba(255,255,255,0.04)', 56);
    }

    _updateDashProcesses(procs) {
        const tbody = document.getElementById('dash-proc-tbody');
        if (!tbody) return;
        const top8 = procs.slice(0, 8);
        tbody.innerHTML = top8.map(p => {
            const sc = p.status === 'running' ? 'running' : p.status === 'sleeping' ? 'sleeping' : 'stopped';
            const cc = p.cpu > 50 ? 'c-red' : p.cpu > 20 ? 'c-amber' : '';
            return `<tr>
                <td>${p.name.length > 20 ? p.name.slice(0,20) + '...' : p.name}</td>
                <td class="${cc}" style="font-family:var(--mono);text-align:right">${p.cpu.toFixed(1)}</td>
                <td style="font-family:var(--mono);text-align:right">${p.memory.toFixed(1)}</td>
                <td><span class="status-indicator status-indicator--${sc}"></span>${sc}</td>
            </tr>`;
        }).join('');
    }

    _updateHealth(score) {
        const ring = document.getElementById('health-ring');
        const val = document.getElementById('health-value');
        if (ring) ring.setAttribute('stroke-dasharray', `${score}, 100`);
        if (val) val.textContent = score;
        if (ring) {
            ring.style.stroke = score < 40 ? '#EF4444' : score < 70 ? '#EAB308' : '#22C55E';
        }
    }

    _c(v) { return v > 85 ? '#EF4444' : v > 65 ? '#EAB308' : '#00B4FF'; }
    _t(id, txt) { const e = document.getElementById(id); if (e) e.textContent = txt; }
}
