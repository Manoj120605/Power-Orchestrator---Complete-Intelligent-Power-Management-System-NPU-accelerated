/**
 * NPU Panel Controller — Desktop App Version
 */

class NPUPanel {
    constructor() { this._animInterval = null; }

    init() { this._animatePipeline(); }

    update(data) {
        if (!data) return;
        const npu = data.npu || {};
        const info = npu.npu || {};
        const model = npu.model || {};
        const pred = data.prediction || {};

        // Device badge
        const badge = document.getElementById('npu-device-badge');
        if (badge) {
            if (info.available) {
                badge.textContent = 'NPU ACTIVE';
                badge.style.background = 'rgba(34,197,94,0.1)'; badge.style.color = '#22C55E';
            } else if (info.openvino_installed) {
                badge.textContent = model.device || 'CPU';
                badge.style.background = 'rgba(0,180,255,0.1)'; badge.style.color = '#00B4FF';
            } else {
                badge.textContent = 'SIMULATION';
                badge.style.background = 'rgba(234,179,8,0.1)'; badge.style.color = '#EAB308';
            }
        }

        // Accuracy & confidence bars
        const acc = model.accuracy || {};
        const cpuAcc = Math.round((acc.cpu || 0) * 100);
        const conf = Math.round((pred.confidence || 0) * 100);
        this._bar('npu-accuracy-bar', cpuAcc);
        this._t('npu-accuracy', cpuAcc + '%');
        this._bar('npu-confidence-bar', conf);
        this._t('npu-confidence', conf + '%');

        // KV details
        this._t('npu-device-name', model.device || '--');
        this._t('npu-onnx-status', model.onnx_models ? (model.onnx_models.usage ? 'Exported' : 'Pending') : '--');
        this._t('npu-trained', model.trained ? 'Yes' : 'No');
        this._t('npu-ov-status', info.openvino_installed ? 'Installed' : 'Not installed');
        this._t('npu-devices-list', (info.devices || []).join(', ') || '--');

        // Latency
        const lat = model.inference_latency || {};
        const cpuMs = lat.cpu || 0, npuMs = lat.npu || 0;
        const max = Math.max(cpuMs, npuMs, 1);
        this._bar('latency-cpu', (cpuMs/max)*100);
        this._t('latency-cpu-val', cpuMs.toFixed(2) + 'ms');
        this._bar('latency-npu', (npuMs/max)*100);
        this._t('latency-npu-val', npuMs > 0 ? npuMs.toFixed(2) + 'ms' : 'N/A');
    }

    _animatePipeline() {
        const stages = document.querySelectorAll('#npu-pipeline .pipeline-stage');
        const conns = document.querySelectorAll('#npu-pipeline .pipeline-conn');
        let step = 0;
        this._animInterval = setInterval(() => {
            stages.forEach((s,i) => { s.classList.remove('active','done'); if(i<step) s.classList.add('done'); else if(i===step) s.classList.add('active'); });
            conns.forEach((c,i) => { c.classList.remove('active'); if(i<step) c.classList.add('active'); });
            step = (step+1) % (stages.length+1);
            if(step===0){ stages.forEach(s=>s.classList.add('done')); conns.forEach(c=>c.classList.add('active')); }
        }, 700);
    }

    _bar(id, pct) { const e = document.getElementById(id); if(e) e.style.width = Math.min(100,Math.max(0,pct))+'%'; }
    _t(id, txt) { const e = document.getElementById(id); if(e) e.textContent = txt; }
}
