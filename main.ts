// IBAN validator: fastest wins. Plain JS (Node 22+), byte-level processing.
const fs = require('fs');

const files = fs.readdirSync('/input');
const name = files[0];
const buf = fs.readFileSync('/input/' + name);

// Tables over cleaned (uppercased) byte codes.
// CLS: 1 = letter, 2 = digit, 0 = other. VAL: numeric value (A-Z -> 10..35).
// DIG: decimal digits VAL occupies (1 or 2) for chunked mod-97.
const CLS = new Uint8Array(256);
const VAL = new Uint8Array(256);
const DIG = new Uint8Array(256);
for (let c = 65; c <= 90; c++) { CLS[c] = 1; VAL[c] = c - 55; DIG[c] = 2; }
for (let c = 48; c <= 57; c++) { CLS[c] = 2; VAL[c] = c - 48; DIG[c] = 1; }
const POW10 = [1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000,
  1000000000, 10000000000, 100000000000, 1000000000000, 10000000000000];

const cleaned = new Uint8Array(40);
let out = Buffer.allocUnsafe(Math.max(1024, buf.length));
let pos = 0;

function emit(cc0, cc1, valid) {
  if (pos + 11 > out.length) {
    const bigger = Buffer.allocUnsafe(out.length * 2);
    out.copy(bigger, 0, 0, pos);
    out = bigger;
  }
  out[pos++] = cc0;
  out[pos++] = cc1;
  out[pos++] = 32;
  if (valid) {
    out[pos++] = 86; out[pos++] = 65; out[pos++] = 76;
    out[pos++] = 73; out[pos++] = 68; out[pos++] = 10;
  } else {
    out[pos++] = 73; out[pos++] = 78; out[pos++] = 86; out[pos++] = 65;
    out[pos++] = 76; out[pos++] = 73; out[pos++] = 68; out[pos++] = 10;
  }
}

// Single pass over the input bytes; per-line state resets at each '\n'.
// bad: 0 = ok so far, 1 = XX invalid, 2 = CC invalid (rest of line skipped).
let n = 0;
let bad = 0;
const len = buf.length;
for (let i = 0; i <= len; i++) {
  const c0 = i < len ? buf[i] : 10;
  if (c0 === 10) {
    if (i === len && (len === 0 || buf[len - 1] === 10)) break; // no extra final line
    if (bad === 1 || n < 2) {
      emit(88, 88, false);
    } else if (bad === 2 || n < 15) {
      emit(cleaned[0], cleaned[1], false);
    } else {
      // Chunked mod-97 over rearranged form: chars[4..] then chars[0..3].
      let rem = 0, acc = 0, digits = 0;
      for (let k = 0; k < n; k++) {
        const c = cleaned[k < n - 4 ? k + 4 : k - (n - 4)];
        const d = DIG[c];
        acc = acc * POW10[d] + VAL[c];
        digits += d;
        if (digits >= 12) {
          rem = (rem * POW10[digits] + acc) % 97;
          acc = 0; digits = 0;
        }
      }
      if (digits) rem = (rem * POW10[digits] + acc) % 97;
      emit(cleaned[0], cleaned[1], rem === 1);
    }
    n = 0; bad = 0;
    continue;
  }
  if (bad) continue;
  if (c0 === 32) continue; // strip U+0020 only
  if (c0 === 13 && (i + 1 === len || buf[i + 1] === 10)) continue; // CRLF ending
  const c = (c0 >= 97 && c0 <= 122) ? c0 - 32 : c0; // uppercase
  const req = n < 2 ? 1 : (n < 4 ? 2 : 3); // letters, then digits, then alnum
  if ((CLS[c] & req) === 0) { bad = n < 2 ? 1 : 2; continue; }
  cleaned[n++] = c;
  if (n > 34) bad = 2;
}

const outName = name.endsWith('.in') ? name.slice(0, -3) + '.out' : name + '.out';
fs.writeFileSync('/output/' + outName, out.subarray(0, pos));
