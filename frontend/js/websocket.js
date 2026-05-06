/**
 * WebSocket Connection Manager
 * Handles connection, reconnection, and data dispatching
 */

class WebSocketManager {
    constructor() {
        this.ws = null;
        this.url = `ws://${location.host}/ws`;
        this.connected = false;
        this.reconnectDelay = 2000;
        this.maxReconnectDelay = 30000;
        this.currentDelay = this.reconnectDelay;
        this.listeners = {};
        this.pingInterval = null;
    }

    connect() {
        try {
            this.ws = new WebSocket(this.url);

            this.ws.onopen = () => {
                this.connected = true;
                this.currentDelay = this.reconnectDelay;
                this._updateStatus('connected');
                this._emit('connected');
                // Start ping
                this.pingInterval = setInterval(() => {
                    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                        this.ws.send('ping');
                    }
                }, 15000);
            };

            this.ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    if (data.type === 'pong') return;
                    this._emit('data', data);
                } catch (e) {
                    console.warn('WS parse error:', e);
                }
            };

            this.ws.onclose = () => {
                this.connected = false;
                clearInterval(this.pingInterval);
                this._updateStatus('disconnected');
                this._emit('disconnected');
                this._reconnect();
            };

            this.ws.onerror = () => {
                this.connected = false;
                this._updateStatus('disconnected');
            };
        } catch (e) {
            console.error('WebSocket error:', e);
            this._reconnect();
        }
    }

    on(event, callback) {
        if (!this.listeners[event]) this.listeners[event] = [];
        this.listeners[event].push(callback);
    }

    _emit(event, data) {
        (this.listeners[event] || []).forEach(cb => cb(data));
    }

    _reconnect() {
        setTimeout(() => {
            this.currentDelay = Math.min(this.currentDelay * 1.5, this.maxReconnectDelay);
            this.connect();
        }, this.currentDelay);
    }

    _updateStatus(state) {
        const el = document.getElementById('connection-status');
        if (!el) return;
        el.className = 'connection-status ' + state;
        const label = el.querySelector('.connection-label');
        if (label) {
            label.textContent = state === 'connected' ? 'Live' :
                                state === 'disconnected' ? 'Offline' : 'Connecting…';
        }
    }
}
