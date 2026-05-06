/**
 * Power Panel Controller — Desktop App Version
 */
class PowerPanel {
    constructor() { this._init = false; }

    update(data) {
        if (!data || !data.power) return;
        const pw = data.power;
        if (!this._init && pw.available_profiles) { this._initProfiles(pw.available_profiles, pw.active_profile); this._init = true; }
        else this._hl(pw.active_profile);

        // Battery
        const bat = data.metrics?.battery || {};
        const fill = document.getElementById('battery-fill');
        if (fill) { fill.style.width = (bat.percent||0)+'%'; fill.style.background = bat.percent<15?'#EF4444':bat.percent<30?'#EAB308':'#22C55E'; }
        this._t('battery-percent', (bat.percent||0)+'%');
        const src = document.getElementById('battery-source');
        if (src) { src.textContent = bat.plugged ? 'Plugged In' : 'On Battery'; src.className = 'battery-text__src '+(bat.plugged?'c-green':'c-amber'); }
        const tm = document.getElementById('battery-time');
        if (tm) { if (bat.time_left_sec && bat.time_left_sec>0) { tm.textContent = Math.floor(bat.time_left_sec/3600)+'h '+Math.floor((bat.time_left_sec%3600)/60)+'m'; } else tm.textContent = bat.plugged ? 'Charging' : ''; }

        // KV
        this._t('pwr-active-profile', pw.profile_label || pw.active_profile);
        this._t('pwr-last-change', pw.last_change ? new Date(pw.last_change).toLocaleTimeString('en-US',{hour12:false}) : '--');
        this._t('pwr-source', bat.plugged ? 'AC Power' : 'Battery');

        // History table
        this._updateHistory(pw.history || []);
    }

    _initProfiles(profiles, active) {
        const c = document.getElementById('power-profiles'); if(!c) return; c.innerHTML = '';
        const rgb = {'#10B981':'16,185,129','#3B82F6':'59,130,246','#F59E0B':'245,158,11','#EF4444':'239,68,68','#22C55E':'34,197,94','#EAB308':'234,179,8'};
        for (const [key,cfg] of Object.entries(profiles)) {
            const b = document.createElement('button');
            b.className = 'profile-btn'+(key===active?' active':''); b.id = 'pbtn-'+key;
            b.style.setProperty('--profile-color', cfg.color);
            b.innerHTML = `<div class="profile-btn__dot"></div><span class="profile-btn__name">${cfg.label}</span><span class="profile-btn__cpu">CPU &le;${cfg.cpu_max}%</span>`;
            b.onclick = () => this._set(key); c.appendChild(b);
        }
    }
    _hl(a) { document.querySelectorAll('.profile-btn').forEach(b => b.classList.toggle('active', b.id==='pbtn-'+a)); }
    async _set(p) {
        try { const r = await fetch('/api/power/profile',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({profile:p})}); if(r.ok) this._hl(p); } catch(e){}
    }
    _updateHistory(hist) {
        const tb = document.getElementById('power-history-tbody'); if(!tb) return;
        if (!hist.length) { tb.innerHTML = '<tr><td colspan="4" class="text-muted" style="text-align:center">No history</td></tr>'; return; }
        tb.innerHTML = hist.slice().reverse().slice(0,10).map(h => {
            const t = h.time ? new Date(h.time).toLocaleTimeString('en-US',{hour12:false}) : '--';
            return `<tr><td>${t}</td><td>${h.from}</td><td>${h.to}</td><td>${h.auto?'Auto':'Manual'}</td></tr>`;
        }).join('');
    }
    _t(id,txt) { const e=document.getElementById(id); if(e) e.textContent=txt; }
}
