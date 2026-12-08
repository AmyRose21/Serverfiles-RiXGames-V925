// S100 — Direct full download of RIS_Ver190715_ver1085.zip (2.11 GB) via megajs.
const { File } = require('/home/z/node_modules/megajs/dist/main.node-cjs.js');
const fs = require('fs');

const OUT = '/home/z/my-project/uploads-1085/RIS_Ver190715_ver1085.zip';
const URL = 'https://mega.nz/file/sQMFFRxD#4bLhcce8cq87cUqwNXLIcc33ryllAL1UnTN6dFX6LN0';

function log(...a) { console.log(new Date().toISOString().slice(11, 19), ...a); }

const file = File.fromURL(URL);
file.loadAttributes((err, f) => {
  if (err) { console.error('ATTR ERR', err); process.exit(1); }
  log('loaded:', f.name, f.size);
  file.download({ maxConnections: 5, forceHttps: true }, (err2, stream) => {
    if (err2) { console.error('DL ERR', err2); process.exit(1); }
    const out = fs.createWriteStream(OUT);
    let bytes = 0, mark = 0;
    stream.on('data', c => {
      bytes += c.length;
      if (bytes - mark >= 50e6) { mark = bytes; log((bytes/1e6).toFixed(0)+'MB', (bytes/f.size*100).toFixed(1)+'%'); }
    });
    stream.on('error', e => { console.error('STREAM ERR', e); process.exit(1); });
    stream.on('end', () => {
      out.end(() => {
        const st = fs.statSync(OUT);
        log('DONE', st.size, st.size === f.size ? '(OK)' : '(MISMATCH!)');
        const fd = fs.openSync(OUT, 'r');
        const m = Buffer.alloc(8); fs.readSync(fd, m, 0, 8, 0); fs.closeSync(fd);
        log('magic:', m.toString('hex'));
        process.exit(st.size === f.size ? 0 : 1);
      });
    });
    stream.pipe(out);
  });
});
