/**
 * Process Panel Controller — Desktop App Version
 */
class ProcessPanel {
    update(data) {
        if (!data) return;
        // Full table in Processes view
        this._updateFull(data.processes || []);
        // App detection badge
        this._badge(data.detected_apps || {});
    }

    _updateFull(procs) {
        const tb = document.getElementById('proc-full-tbody');
        if (!tb) return;
        this._t('proc-count', procs.length + ' processes');
        if (!procs.length) { tb.innerHTML = '<tr><td colspan="5" class="text-muted" style="text-align:center">No data</td></tr>'; return; }
        tb.innerHTML = procs.map(p => {
            const sc = p.status==='running'?'running':p.status==='sleeping'?'sleeping':'stopped';
            const cc = p.cpu>50?'c-red':p.cpu>20?'c-amber':'';
            const mc = p.memory>50?'c-red':p.memory>20?'c-amber':'';
            return `<tr><td>${p.pid}</td><td>${p.name}</td><td class="${cc}">${p.cpu.toFixed(1)}</td><td class="${mc}">${p.memory.toFixed(1)}</td><td><span class="status-indicator status-indicator--${sc}"></span>${sc}</td></tr>`;
        }).join('');
    }

    _badge(apps) {
        const b = document.getElementById('proc-app-badge');
        const db = document.getElementById('dash-app-badge');
        const keys = Object.keys(apps);
        const setText = (el) => {
            if (!el) return;
            if (keys.length > 0) {
                el.textContent = keys[0].replace(/_/g,' ').toUpperCase();
                el.style.color = keys[0]==='gaming'?'#EF4444':keys[0]==='development'?'#8B5CF6':'#00B4FF';
                el.style.background = keys[0]==='gaming'?'rgba(239,68,68,0.1)':keys[0]==='development'?'rgba(139,92,246,0.1)':'rgba(0,180,255,0.1)';
            } else { el.textContent = ''; }
        };
        setText(b); setText(db);
    }
    _t(id,txt) { const e=document.getElementById(id); if(e) e.textContent=txt; }
}
