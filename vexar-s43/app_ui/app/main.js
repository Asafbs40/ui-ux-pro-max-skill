// The offline demo file: everything is inside the page.
import { create } from './app.js'
const M = JSON.parse(document.getElementById('meta').textContent), s = new URLSearchParams(location.search).get('s')
create({ demo: true, lap: M, vis: window.VIS, img: window.IMG, load: async () => ({ meta: M, bytes: Uint8Array.from(atob(document.getElementById('geo').textContent), c => c.charCodeAt(0)) }) }).attach(document.body, { live: 'race', quali: 'rank' }[s] || s || 'home')
