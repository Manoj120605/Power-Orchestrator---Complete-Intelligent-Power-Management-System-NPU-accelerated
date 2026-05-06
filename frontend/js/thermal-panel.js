/**
 * Thermal Panel Controller — Desktop App Version
 */

class ThermalPanel {
    constructor() { this._coolingInit = false; }

    update(data) {
        if (!data || !data.thermal) return;
        const t = data.thermal;
        this._t('th-cpu-val', t.cpu_temp.toFixed(1) + '°C');
        this._t('th-gpu-val', t.gpu_temp.toFixed(1) + '°C');
        this._fill('th-cpu-fill', t.cpu_temp, 100);
        this._fill('th-gpu-fill', t.gpu_temp, 100);
        this._colorFill('th-cpu-fill', t.cpu_temp);
        this._colorFill('th-gpu-fill', t.gpu_temp);

        const badge = document.getElementById('thermal-status-badge');
        if (badge) {
            badge.textContent = t.status.toUpperCase();
            const c = {cool:'#22C55E',warm:'#06B6D4',medium:'#EAB308',high:'#EF4444',critical:'#EF4444'};
            badge.style.color = c[t.status]||'#06B6D4';
            badge.style.background = `${c[t.status]||'#06B6D4'}15`;
        }
        this._t('th-cooling-active', t.cooling_profile);
        this._t('th-status-val', t.status);

        if (t.history && t.history.length > 1) {
            const cv = document.getElementById('thermal-chart');
            if (cv) ChartRenderer.drawLineChart(cv, t.history, {
                color:'#EAB308', fillOpacity:0.06, minVal:25, maxVal:100, height:180,
                thresholds:[{value:t.thresholds?.high||80,color:'rgba(239,68,68,0.25)'},{value:t.thresholds?.medium||65,color:'rgba(234,179,8,0.15)'}],
            });
        }
        if (!this._coolingInit) { this._initCooling(t.cooling_profile); this._coolingInit = true; }
        else this._hlCooling(t.cooling_profile);
        this._updateAlerts(t.alerts || []);
    }

    _initCooling(active) {
        const c = document.getElementById('cooling-profiles'); if(!c) return; c.innerHTML = '';
        ['silent','balanced','performance','gaming'].forEach(p => {
            const b = document.createElement('button');
            b.className = 'cooling-btn'+(p===active?' active':''); b.textContent = p; b.id='cool-'+p;
            b.onclick = () => this._setCooling(p); c.appendChild(b);
        });
    }
    _hlCooling(a) { document.querySelectorAll('.cooling-btn').forEach(b => b.classList.toggle('active',b.textContent===a)); }
    async _setCooling(p) {
        try { const r = await fetch('/api/thermal/cooling',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({profile:p})}); if(r.ok) this._hlCooling(p); } catch(e){}
    }
    _updateAlerts(alerts) {
        const el = document.getElementById('thermal-alerts'); if(!el) return;
        if(!alerts.length) { el.innerHTML = '<span class="text-muted">No alerts</span>'; return; }
        el.innerHTML = alerts.slice(-8).reverse().map(a => {
            const cls = a.level==='critical'?'alert-item--critical':a.level==='warning'?'alert-item--warning':'';
            const tm = a.time ? new Date(a.time).toLocaleTimeString('en-US',{hour12:false}) : '';
            return `<div class="alert-item ${cls}"><span class="alert-item__time">${tm}</span><span class="alert-item__msg">${a.message}</span></div>`;
        }).join('');
    }
    _fill(id,v,mx) { const e=document.getElementById(id); if(e) e.style.width=Math.min(100,(v/mx)*100)+'%'; }
    _colorFill(id,t) { const e=document.getElementById(id); if(!e) return; e.style.background = t>=80?'linear-gradient(90deg,#EF4444,#EAB308)':t>=65?'linear-gradient(90deg,#EAB308,#22C55E)':'linear-gradient(90deg,#22C55E,#06B6D4)'; }
    _t(id,txt) { const e=document.getElementById(id); if(e) e.textContent=txt; }
}
