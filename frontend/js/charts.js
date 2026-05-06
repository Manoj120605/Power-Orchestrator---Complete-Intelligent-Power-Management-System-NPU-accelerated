/**
 * Canvas Chart Rendering — Desktop App Version
 * Compact gauge and line chart drawing
 */

class ChartRenderer {
    static drawGauge(canvas, value, color, bgColor = 'rgba(255,255,255,0.04)', size = 120) {
        const ctx = canvas.getContext('2d');
        const dpr = window.devicePixelRatio || 1;
        canvas.width = size * dpr;
        canvas.height = size * dpr;
        canvas.style.width = size + 'px';
        canvas.style.height = size + 'px';
        ctx.scale(dpr, dpr);

        const cx = size / 2, cy = size / 2;
        const r = size * 0.38;
        const lineW = Math.max(3, size * 0.06);
        const startAngle = 0.75 * Math.PI;
        const endAngle = 2.25 * Math.PI;
        const totalArc = endAngle - startAngle;
        const valAngle = startAngle + (totalArc * Math.min(value, 100) / 100);

        ctx.clearRect(0, 0, size, size);

        // BG arc
        ctx.beginPath(); ctx.arc(cx, cy, r, startAngle, endAngle);
        ctx.strokeStyle = bgColor; ctx.lineWidth = lineW; ctx.lineCap = 'round'; ctx.stroke();

        // Value arc
        if (value > 0) {
            ctx.beginPath(); ctx.arc(cx, cy, r, startAngle, valAngle);
            ctx.strokeStyle = color; ctx.lineWidth = lineW; ctx.lineCap = 'round'; ctx.stroke();
        }
    }

    static drawLineChart(canvas, data, opts = {}) {
        const {
            color = '#00B4FF', fillOpacity = 0.08, lineWidth = 1.5,
            minVal = null, maxVal = null, height = 120,
            thresholds = [],
        } = opts;

        const ctx = canvas.getContext('2d');
        const dpr = window.devicePixelRatio || 1;
        const w = canvas.parentElement ? canvas.parentElement.clientWidth : 400;
        const h = height;
        canvas.width = w * dpr; canvas.height = h * dpr;
        canvas.style.width = w + 'px'; canvas.style.height = h + 'px';
        ctx.scale(dpr, dpr); ctx.clearRect(0, 0, w, h);

        if (!data || data.length < 2) return;

        const pad = { top: 6, bottom: 6, left: 2, right: 2 };
        const cw = w - pad.left - pad.right;
        const ch = h - pad.top - pad.bottom;

        const mn = minVal !== null ? minVal : Math.min(...data) * 0.9;
        const mx = maxVal !== null ? maxVal : Math.max(...data) * 1.1 || 100;
        const range = mx - mn || 1;
        const stepX = cw / (data.length - 1);

        // Grid
        ctx.strokeStyle = 'rgba(255,255,255,0.03)'; ctx.lineWidth = 1;
        for (let i = 0; i < 4; i++) {
            const y = pad.top + (ch / 4) * i;
            ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke();
        }

        // Thresholds
        for (const t of thresholds) {
            const y = pad.top + ch - ((t.value - mn) / range) * ch;
            ctx.strokeStyle = t.color; ctx.lineWidth = 1; ctx.setLineDash([3,3]);
            ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke();
            ctx.setLineDash([]);
        }

        const pts = data.map((v, i) => ({ x: pad.left + i * stepX, y: pad.top + ch - ((v - mn) / range) * ch }));

        // Fill
        const grad = ctx.createLinearGradient(0, pad.top, 0, h);
        grad.addColorStop(0, ChartRenderer._a(color, fillOpacity));
        grad.addColorStop(1, 'transparent');
        ctx.beginPath(); ctx.moveTo(pts[0].x, h);
        for (const p of pts) ctx.lineTo(p.x, p.y);
        ctx.lineTo(pts[pts.length-1].x, h); ctx.closePath();
        ctx.fillStyle = grad; ctx.fill();

        // Line
        ctx.beginPath(); ctx.moveTo(pts[0].x, pts[0].y);
        for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
        ctx.strokeStyle = color; ctx.lineWidth = lineWidth; ctx.lineCap = 'round'; ctx.stroke();

        // End dot
        const last = pts[pts.length-1];
        ctx.beginPath(); ctx.arc(last.x, last.y, 2.5, 0, Math.PI * 2);
        ctx.fillStyle = color; ctx.shadowColor = color; ctx.shadowBlur = 6; ctx.fill(); ctx.shadowBlur = 0;
    }

    static drawPredictionChart(canvas, cpuHist, memHist, preds) {
        const ctx = canvas.getContext('2d');
        const dpr = window.devicePixelRatio || 1;
        const w = canvas.parentElement ? canvas.parentElement.clientWidth : 400;
        const h = 180;
        canvas.width = w * dpr; canvas.height = h * dpr;
        canvas.style.width = w + 'px'; canvas.style.height = h + 'px';
        ctx.scale(dpr, dpr); ctx.clearRect(0, 0, w, h);

        const pad = { top: 14, bottom: 20, left: 2, right: 2 };
        const cw = w - pad.left - pad.right;
        const ch = h - pad.top - pad.bottom;

        const allCpu = [...(cpuHist||[]), ...(preds||[]).map(p=>p.predicted_cpu||0)];
        const allMem = [...(memHist||[]), ...(preds||[]).map(p=>p.predicted_memory||0)];
        const histLen = (cpuHist||[]).length;
        const total = allCpu.length;
        if (total < 2) return;

        const stepX = cw / (total - 1);

        // Grid
        ctx.strokeStyle = 'rgba(255,255,255,0.03)'; ctx.lineWidth = 1;
        for (let i = 0; i <= 4; i++) {
            const y = pad.top + (ch/4)*i;
            ctx.beginPath(); ctx.moveTo(pad.left,y); ctx.lineTo(w-pad.right,y); ctx.stroke();
        }

        // Divider
        if (histLen > 0 && (preds||[]).length > 0) {
            const dx = pad.left + (histLen-1)*stepX;
            ctx.strokeStyle = 'rgba(255,255,255,0.08)'; ctx.setLineDash([3,3]);
            ctx.beginPath(); ctx.moveTo(dx,pad.top); ctx.lineTo(dx,h-pad.bottom); ctx.stroke();
            ctx.setLineDash([]);
            ctx.fillStyle = 'rgba(255,255,255,0.2)'; ctx.font = '9px Inter'; ctx.textAlign = 'center';
            ctx.fillText('NOW', dx, h-4);
        }

        // Draw line
        const drawL = (arr, clr) => {
            if (arr.length < 2) return;
            const ps = arr.map((v,i) => ({ x: pad.left+i*stepX, y: pad.top+ch-(Math.min(v,100)/100)*ch }));
            ctx.beginPath(); ctx.moveTo(ps[0].x,ps[0].y);
            for (let i=1;i<ps.length;i++) ctx.lineTo(ps[i].x,ps[i].y);
            ctx.strokeStyle = clr; ctx.lineWidth = 1.5; ctx.lineCap = 'round'; ctx.stroke();
        };
        drawL(allCpu, '#00B4FF');
        drawL(allMem, '#8B5CF6');

        // Legend
        ctx.fillStyle = '#00B4FF'; ctx.fillRect(pad.left, 4, 10, 2);
        ctx.fillStyle = 'rgba(255,255,255,0.4)'; ctx.font = '9px Inter'; ctx.textAlign = 'left';
        ctx.fillText('CPU', pad.left+14, 8);
        ctx.fillStyle = '#8B5CF6'; ctx.fillRect(pad.left+44, 4, 10, 2);
        ctx.fillStyle = 'rgba(255,255,255,0.4)'; ctx.fillText('MEM', pad.left+58, 8);
    }

    static _a(hex, a) {
        const n = parseInt(hex.replace('#',''),16);
        return `rgba(${(n>>16)&0xff},${(n>>8)&0xff},${n&0xff},${a})`;
    }
}
