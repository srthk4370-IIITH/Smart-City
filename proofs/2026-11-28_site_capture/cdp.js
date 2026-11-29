// usage: node cdp.js <ws-url> "<js expression>"
const ws = new WebSocket(process.argv[2]);
ws.onopen = () => ws.send(JSON.stringify({ id: 1, method: 'Runtime.evaluate', params: { expression: process.argv[3], awaitPromise: true, returnByValue: true } }));
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id === 1) { console.log(JSON.stringify(d.result && d.result.result)); ws.close(); } };
ws.onerror = (e) => { console.log('err', e.message); process.exit(1); };
